"""Recognize exact stock and modified files. Only known revisions can be edited."""
import os,tempfile,hashlib
from pathlib import Path

BASE='4cd874d276a0b606261827e120a16422df974101c0103d230267c0fac159cfb3'
PATCH='737f68a8de712151f134586c66140ef93ff384fcd6dd2603e5bab06cc752272f'
EXISTING='884ef57330acfd15f4cbc0a6ea782d820952f17de1a27bc555a0ec92138d1467'
# Each official TradeQuery.lua with CRLF or LF, paired with the exact output.
LEGACY={
 BASE:PATCH,
 '85d230075cc6d7f9342086c71d29504bec3a863beab4f641b04c2a3a0ce5d44d':'9578bf7be54b06e6af40478f33dbb856bf90d9d6db48059f17df94c666990e7b',
 '590a899f33332891446895dd733a34add90c2f13a181ffab806cf38237ebaa16':'0e35ecc991e609fc4e9476ca5fa36039d93c68a71405478d09791bf8be470932',
 'b75b610e6a615a831e35d2a8628d2496455927d770e9b81345c6084584696443':'9096116f09e5912a36af47aa22522fcd993736ea67092574421c6e8392d80543'
}
PRIOR={v:k for k,v in LEGACY.items()}
PAIRS={'85d230075cc6d7f9342086c71d29504bec3a863beab4f641b04c2a3a0ce5d44d': '242d85f22bc6927af89b39b055917870fd705cdcc1d4cbcd8d03a28199633d60', '4cd874d276a0b606261827e120a16422df974101c0103d230267c0fac159cfb3': '2a5ca34685cfb2b0a2b9cfb08c36f286873cd216a3216e5e45ca61ce07903359', 'b75b610e6a615a831e35d2a8628d2496455927d770e9b81345c6084584696443': '9489571cd4fc92eb3f2db05dd3deeacc36299b1514d654faa0f46ef9a21c6caa', '590a899f33332891446895dd733a34add90c2f13a181ffab806cf38237ebaa16': 'bb87d31a31c024870a8d94175a3a35bc4b99729787b36b331cb4b5c30d2f8cf4'}
REVERSE={v:k for k,v in PAIRS.items()}
BUNDLE=Path(__file__).resolve().parent.parent/'PoB'
def sha(data):return hashlib.sha256(data).hexdigest()

def patched(old):
 if sha(old) not in PAIRS:raise ValueError('panel')
 marker=b'\t-- used in PopupDialog:Draw()'
 nl='\r\n' if b'\r\n' in old else '\n'
 patch=Path(__file__).with_name('trade_panel.lua').read_text('utf-8-sig').replace('\n',nl)
 new=old.replace(marker,(patch+nl).encode()+marker)
 if sha(new)!=PAIRS[sha(old)]:raise ValueError('panel')
 return new

def target_file():
 root=Path(os.environ['POE2_POB']).resolve(strict=True)
 target=root/'Classes'/'TradeQuery.lua'
 if target.resolve()!=target or target.is_symlink():raise ValueError('panel')
 return target

def backup_for(target,stock):
 root=target.parent.parent
 # Preserve the old backup location for 0.27.0. Never restore across versions.
 name='TradeQuery.original.lua.bak' if stock==BASE else 'TradeQuery.'+stock+'.bak'
 return Path(os.environ['LOCALAPPDATA'])/'WayfinderConnected'/'Backups'/sha(str(root).casefold().encode())[:20]/name

def inspect_panel():
 try:
  target=target_file()
  if not target.is_file():return 'missing',''
  h=sha(target.read_bytes())
  if h in PRIOR:return 'upgrade',h[:12]
  if h in PAIRS:return 'original',h[:12]
  if h==EXISTING:return 'existing',h[:12]
  if h in REVERSE:
   stock=REVERSE[h]
   backup=backup_for(target,stock)
   if backup.is_file() and not backup.is_symlink() and sha(backup.read_bytes())==stock:
    return 'installed',h[:12]
   return 'existing',h[:12]
  return 'unsupported',h[:12]
 except (OSError,KeyError,ValueError):return 'unreadable',''

def status():return inspect_panel()[0]

def change(action):
 target=target_file()
 old=target.read_bytes()
 digest=sha(old)
 if action=='enable' and digest in (*PAIRS,*PRIOR):
  stock=old
  if digest in PRIOR:
   start=old.index(b'\t-- Wayfinder clipboard and sequential native trade searches.')
   end=old.index(b'\t-- used in PopupDialog:Draw()',start)
   stock=old[:start]+old[end:]
   if sha(stock)!=PRIOR[digest]:raise ValueError('panel')
  new=patched(stock)
  backup=backup_for(target,sha(stock))
  backup.parent.mkdir(parents=True,exist_ok=True)
  if not backup.exists():
   with backup.open('xb') as f:
    f.write(stock);f.flush();os.fsync(f.fileno())
  if backup.is_symlink() or backup.read_bytes()!=stock:raise ValueError('panel')
 elif action=='undo' and digest in REVERSE and status()=='installed':
  new=backup_for(target,REVERSE[digest]).read_bytes()
  if sha(new)!=REVERSE[digest]:raise ValueError('panel')
 else:raise ValueError('panel')
 with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
  tmp=Path(f.name)
  f.write(new);f.flush();os.fsync(f.fileno())
 try:
  if target.read_bytes()!=old or tmp.read_bytes()!=new:raise ValueError('panel')
  os.replace(tmp,target)
 finally:tmp.unlink(missing_ok=True)
 return status()
