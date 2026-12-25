"""Wayfinder Community. One private, loopback-only session per process."""
import atexit, json, os, secrets, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import planner as p
import panel,bridge,hashlib

PORT=48958
ROOT=f'http://127.0.0.1:{PORT}'
HOME=Path(__file__).resolve().parent
CFG=Path(os.environ['LOCALAPPDATA'])/'WayfinderConnected'/'pob.txt'
TOKEN=secrets.token_urlsafe(32)
EXE='Path of Building-PoE2.exe'
state={};job={};gate=threading.Lock()
last=time.monotonic()

def install(path):
 if not path or not Path(path).is_absolute():return False
 folder=Path(path)
 if all((folder/k).is_file() for k in (EXE,'Launch.lua','lua51.dll','GameVersions.lua')):
  os.environ['POE2_POB']=str(folder)
  return True
 return False

def detect():
 candidates=[os.environ.get('POE2_POB')]
 if CFG.exists():candidates.append(CFG.read_text(encoding='utf8').strip())
 for key in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA','APPDATA'):
  if key in os.environ:
   for sub in ('','Programs'):
    candidates.append(Path(os.environ[key])/sub/'Path of Building Community (PoE2)')
 return any(install(path) for path in candidates)

def browse():
 ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
 script="""Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$d=New-Object System.Windows.Forms.OpenFileDialog
$d.Title='Select your installed Path of Building for PoE 2'
$d.Filter='Path of Building (PoE2)|Path of Building-PoE2.exe'
if ($d.ShowDialog() -eq 'OK'){[Console]::WriteLine($d.FileName)}"""
 result=subprocess.run([ps,'-NoProfile','-STA','-Command',script],capture_output=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
 path=Path(result.stdout.decode('utf8').strip())
 if path.name!=EXE or not install(path.parent):raise ValueError('install')
 CFG.parent.mkdir(parents=True,exist_ok=True);CFG.write_text(str(path.parent),encoding='utf8')
 p.close();state.clear();p.cache.clear();p.parse.cache_clear();p.passives.graph.cache_clear()
 return True

def request(d):
 action=d['action']
 if action=='status':return dict(ready=detect(),panel=panel.status(),version='0.2.0-beta.1')
 if action=='progress':return job.copy() if d.get('id')==job.get('id') else dict(error='expired')
 if not gate.acquire(False):raise ValueError('busy')
 try:
  if action=='browse':return browse()
  if action=='library':return bridge.builds()
  if action=='read':return bridge.read(d['library'])
  if action=='panel':
   if not detect() or d.get('confirm')!='TradeQuery.lua':raise ValueError('panel')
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
  if action=='baseline':return p.report(p.calc(state['doc'],d['primary']))
  if action=='export':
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
  if self.path=='/alive':return self.reply({'app':'wayfinder-connected','version':'0.2.0-beta.1'})
  if self.path not in ('/','/graph.js','/graph.css','/connected.js','/app.js','/style.css'):return self.reply({},status=404)
  f=HOME/(self.path[1:] or 'index.html')
  self.reply(f.read_text(encoding='utf8').replace('__TOKEN__',TOKEN),{'.html':'text/html','.js':'text/javascript','.css':'text/css'}[f.suffix])
 def do_POST(self):
  global last
  if self.path!='/api' or self.headers.get('Host')!=ROOT[7:] or self.headers.get('Origin')!=ROOT or self.headers.get('X-Wayfinder')!=TOKEN:
   return self.reply({},status=403)
  last=time.monotonic()
  try:
   n=int(self.headers.get('Content-Length',0))
   if not 1<=n<=8000000:raise ValueError('size')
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
   if json.load(f).get('app')!='wayfinder-connected':raise
  if '--quiet' not in sys.argv:webbrowser.open(ROOT)
  return
 atexit.register(p.close)
 def idle():
  while True:
   time.sleep(60)
   if time.monotonic()-last>14400 and not gate.locked():server.shutdown();return
 threading.Thread(target=idle,daemon=True).start()
 if '--quiet' not in sys.argv:webbrowser.open(ROOT)
 with server:server.serve_forever()
if __name__=='__main__':main()
