"""Wayfinder Connected. One private, loopback-only session per process."""
import atexit, json, os, secrets, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import planner as p
import panel,bridge,hashlib,re

VERSION='0.2.0-beta.8'
PORT=48958
ROOT=f'http://127.0.0.1:{PORT}'
HOME=Path(__file__).resolve().parent
LITE=(HOME/'lite.txt').is_file()
CFG=Path(os.environ['LOCALAPPDATA'])/'WayfinderConnected'/('pob-lite.txt' if LITE else 'pob.txt')
TOKEN=secrets.token_urlsafe(32)
EXE='Path of Building-PoE2.exe'
state={};job={};gate=threading.Lock()
last=time.monotonic()

picker_lock=threading.Lock()
picker=None

def installation(value):
 if not isinstance(value,(str,Path)):raise ValueError('path')
 raw=str(value).strip().strip('\u200e\u200f').strip()
 if raw[:1] in ('"',"'") and raw[-1:]==raw[:1]:raw=raw[1:-1]
 if not raw or len(raw)>32767 or any(ch in raw for ch in '\0\r\n'):raise ValueError('path')
 path=Path(raw)
 if not path.is_absolute() or len(path.drive)!=2:raise ValueError('path')
 if path.name.casefold()==EXE.casefold():path=path.parent
 elif path.suffix.lower() in ('.exe','.lnk','.xml','.zip'):raise ValueError('wrongfile')
 if not path.is_dir():raise ValueError('path')
 path=path.resolve()
 if not (path/EXE).is_file():raise ValueError('wrongfolder')
 if not all((path/k).is_file() for k in ('Launch.lua','lua51.dll','GameVersions.lua')):
  raise ValueError('incomplete')
 return path

def install(path):
 try:folder=installation(path)
 except (OSError,ValueError):return False
 os.environ['POE2_POB']=str(folder)
 return True

def bundled():
 if LITE:return None
 try:
  if panel.BUNDLE.is_symlink() or panel.BUNDLE.resolve()!=panel.BUNDLE:return None
  return installation(panel.BUNDLE)
 except (ValueError,OSError):return None

def selected():
 try:
  path=CFG.read_text(encoding='utf-8-sig').strip()
  return bundled() if path=='@bundle' else path
 except (OSError,UnicodeError):return None

def installed_folders():
 # Read installation paths only. Never run an uninstall command or auto-patch.
 try:
  import winreg
  for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
   for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
    try:
     with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',0,winreg.KEY_READ|view) as keys:
      for index in range(winreg.QueryInfoKey(keys)[0]):
       try:
        with winreg.OpenKey(keys,winreg.EnumKey(keys,index)) as key:
         name=winreg.QueryValueEx(key,'DisplayName')[0]
         if isinstance(name,str) and 'path of building' in name.lower() and 'poe2' in name.lower().replace(' ',''):
          yield winreg.QueryValueEx(key,'InstallLocation')[0]
       except OSError:continue
    except OSError:continue
 except ImportError:pass
 for key in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA','APPDATA'):
  if key in os.environ:
   for sub in ('','Programs'):
    yield Path(os.environ[key])/sub/'Path of Building Community (PoE2)'

def detect():
 explicit=os.environ.get('POE2_POB')
 if explicit and install(explicit):return True
 pref=selected()
 # Older versions may have saved an incompatible path. Favor a complete portable
 # copy over an unrecognized panel unless the user explicitly selected it.
 if pref and install(pref):
  if panel.status() in ('original','upgrade','installed','existing') or not bundled():return True
 if install(bundled()):return True
 if LITE:
  # Honor an explicit path from an earlier release. @bundle is relative to that old ZIP.
  try:previous=CFG.with_name('pob.txt').read_text('utf-8-sig').strip()
  except (OSError,UnicodeError):previous=''
  if previous and previous!='@bundle' and install(previous):return True
 fallback=None
 for folder in installed_folders():
  if install(folder):
   if panel.status() in ('original','upgrade','installed','existing'):return True
   fallback=fallback or folder
 if fallback and install(fallback):return True
 os.environ.pop('POE2_POB',None)
 return False

def connection():
 ready=detect()
 folder=os.environ.get('POE2_POB','')
 bundle=bundled()
 status,code=panel.inspect_panel() if ready else ('missing','')
 version=''
 if ready:
  try:
   with (Path(folder)/'manifest.xml').open('rb') as f:
    match=re.search(rb'<Version\b[^>]*\bnumber=["\x27]([0-9.]+)',f.read(4096))
   if match:version=match[1].decode('ascii')
  except OSError:pass
 return dict(lite=LITE,ready=ready,folder=folder,panel=status,panelCode=code,pobVersion=version,
             version=VERSION,hasBundle=bool(bundle),usingBundle=bool(bundle and ready and Path(folder)==bundle))

def launch_bundled():
 root=bundled()
 if not root or root!=Path(os.environ.get('POE2_POB','')):raise ValueError('bundle')
 exe=root/EXE
 try:
  if exe.resolve()!=exe or panel.sha(exe.read_bytes())!='ae3a82b69815c2dbe4517faca1cb7a3474b556a1b63546fb23a909dd302cd2ad':
   raise ValueError('bundle')
  subprocess.Popen([str(exe)],cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 except OSError:raise ValueError('bundle')
 return True

def cancel_picker():
 with picker_lock:
  if picker is not None and picker.poll() is None:picker.terminate()

def browse():
 global picker
 with picker_lock:
  if picker is not None:raise ValueError('picking')
  try:
   proc=subprocess.Popen([sys.executable,'-B','-X','utf8',str(HOME/'picker.py')],
      stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
      creationflags=subprocess.CREATE_NO_WINDOW)
  except OSError:raise ValueError('picker')
  picker=proc
 try:
  try:output,_=proc.communicate(timeout=120)
  except subprocess.TimeoutExpired:
   proc.kill();proc.communicate();raise ValueError('timeout')
  if proc.returncode:raise ValueError('picker')
  return dict(path=output.decode('utf8').strip())
 finally:
  with picker_lock:picker=None

def save_installation(value):
 try:folder=installation(value)
 except OSError:raise ValueError('path')
 try:
  CFG.parent.mkdir(parents=True,exist_ok=True)
  CFG.write_text('@bundle' if folder==bundled() else str(folder),encoding='utf8')
 except OSError:raise ValueError('config')
 cancel_picker()
 p.close();state.clear();job.clear();p.cache.clear();p.parse.cache_clear();p.passives.graph.cache_clear();p.sockets.options.cache_clear();p.sockets.rebuild.cache_clear()
 os.environ['POE2_POB']=str(folder)
 return True

def request(d):
 action=d['action']
 if action=='progress':return job.copy() if d.get('id')==job.get('id') else dict(error='expired')
 if action=='browse':return browse()
 # Listing save names is read-only and must not block a click on Connect.
 if action=='library':return bridge.builds()
 if not gate.acquire(False):raise ValueError('busy')
 try:
  if action=='status':return connection()
  if action=='launchBundled':return launch_bundled()
  if action=='location':return save_installation(bundled() if d.get('useBundle') else d.get('path'))
  if action=='read':return bridge.read(d['library'])
  if action=='panel':
   if not detect() or d.get('confirm')!='TradeQuery.lua':raise ValueError('panel')
   if d.get('folder')!=os.environ['POE2_POB'] or d.get('panelCode')!=panel.inspect_panel()[1]:raise ValueError('panelChanged')
   try:return panel.change(d['operation'])
   except OSError:raise ValueError('write')
  if action=='clear':
   state.clear();job.clear();p.close();p.cache.clear();p.parse.cache_clear()
   return True
  if action=='guide':return p.get_items(p.document(d['xml']))
  if action=='load':
   if not detect():raise ValueError('install')
   if d.get('library') and bridge.read(d['library'])!=d['xml']:raise ValueError('changed')
   b=p.load(d['xml'],d.get('itemset'))
   b['library']=d.get('library')
   b['stamp']=hashlib.sha256(d['xml'].encode()).digest()
   b['key']=secrets.token_hex(16);state.clear();state.update(b)
   return dict(b['info'],key=b['key'])
  if not state or d.get('key')!=state['key']:raise ValueError('expired')
  if action=='prepare':
   if panel.status() not in ('installed','existing'):raise ValueError('panel')
   return bridge.make_plan(state,d)
  if action=='collect':return bridge.collect(state,d)
  if action=='batch':
   if d['text'].strip().startswith('WFPICKS:'):raise ValueError('packet')
   return p.batch(state,d)
  if action=='search':return p.search(state,d)
  if action=='searches':return p.searches(state,d)
  if action=='baseline':
   stats=p.report(p.calc(state['doc'],d['primary']))
   key=d.get('manaSkill')
   if key and key!=d['primary']:
    if key not in state['info']['skills']:raise ValueError('skills')
    stats.update(manaSource=key,sustain=p.calc(state['doc'],key)['sustain'])
   return stats
  if action=='export':
   bridge.ensure_current(state,d)
   if d['result']!=state.get('result'):raise ValueError('expired')
   return p.export(state,state['plan'],p.number(d['index'],2))
  if action!='optimize':raise ValueError('invalid')
  bridge.ensure_current(state,d)
  code=secrets.token_hex(16)
  job.clear();job.update(id=code,phase='measure',current=0,total=0)
  def work():
   def progress(phase,i,n):job.update(phase=phase,current=i,total=n)
   try:
    result=p.solve(state,d,progress)
    state.update(plan=d,last=result,result=code)
    job.update(done=dict(result,result=code))
   except Exception as e:job.update(error=error(e))
   finally:gate.release()
  threading.Thread(target=work,daemon=True).start()
  return dict(id=code)
 finally:
  if action!='optimize' or 'code' not in locals():gate.release()

def error(e):
 reason=str(e)
 if isinstance(e,ValueError) and reason.isascii() and reason.isalpha() and len(reason)<24:return reason
 if 'PoB' in reason or 'lua' in reason:return 'pob'
 return 'invalid'

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def reply(self,data,kind='application/json',status=200):
  try:body=(json.dumps(data,allow_nan=False,ensure_ascii=False) if kind=='application/json' else data).encode()
  except (ValueError,TypeError):body=b'{"error":"invalid"}';status=400
  self.send_response(status)
  for k,v in [('Content-Type',kind+'; charset=utf-8'),('Content-Length',str(len(body))),('Cache-Control','no-store'),('Referrer-Policy','no-referrer'),('X-Content-Type-Options','nosniff'),('Content-Security-Policy',"default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")]:
   self.send_header(k,v)
  self.end_headers();self.wfile.write(body)
 def do_GET(self):
  if self.headers.get('Host')!=ROOT[7:]:return self.reply({},status=403)
  if self.path=='/alive':return self.reply({'app':'wayfinder-connected','version':VERSION,'lite':LITE})
  if self.path not in ('/','/graph.js','/graph.css','/connected.js','/guidance.js','/guide.html','/app.js','/style.css'):return self.reply({},status=404)
  f=HOME/(self.path[1:] or 'index.html')
  self.reply(f.read_text(encoding='utf8').replace('__TOKEN__',TOKEN),{'.html':'text/html','.js':'text/javascript','.css':'text/css'}[f.suffix])
 def do_POST(self):
  global last
  if self.path!='/api' or self.headers.get('Host')!=ROOT[7:] or self.headers.get('Origin')!=ROOT or self.headers.get('X-Wayfinder')!=TOKEN:
   return self.reply({},status=403)
  last=time.monotonic()
  try:
   n=int(self.headers.get('Content-Length',0))
   if not 1<=n<=24000000:raise ValueError('size')
   payload=json.loads(self.rfile.read(n))
   if payload['action']=='quit':
    self.reply(True);threading.Thread(target=self.server.shutdown).start();return
   result=request(payload)
  except Exception as e:return self.reply(dict(error=error(e)),status=400)
  self.reply(result)

class Server(ThreadingHTTPServer):
 allow_reuse_address=False

def main():
 try:server=Server(('127.0.0.1',PORT),Handler)
 except OSError:
  import urllib.request
  with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ROOT+'/alive',timeout=2) as f:
   current=json.load(f)
   if current.get('app')!='wayfinder-connected':raise
   if (current.get('version')!=VERSION or bool(current.get('lite'))!=LITE) and '--quiet' not in sys.argv:
    import ctypes
    ctypes.windll.user32.MessageBoxW(None,
     'A different Wayfinder Connected version is running. Click Quit Wayfinder at the bottom of the old page, then start the new version again.\n\n旧版仍在运行。请在旧页面底部点击“退出 Wayfinder”，然后重新运行新版。',
     'Wayfinder Connected',0x40040)
  if '--quiet' not in sys.argv:webbrowser.open(ROOT)
  return
 atexit.register(p.close)
 atexit.register(cancel_picker)
 def idle():
  while True:
   time.sleep(60)
   if time.monotonic()-last>14400 and not gate.locked():server.shutdown();return
 threading.Thread(target=idle,daemon=True).start()
 # Some configured browsers wait for the page before returning from open().
 with server:
  if '--quiet' not in sys.argv:threading.Thread(target=webbrowser.open,args=(ROOT,),daemon=True).start()
  server.serve_forever()
if __name__=='__main__':main()
