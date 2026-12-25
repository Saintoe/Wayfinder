"""Optional PoB 2 panel. Never accept paths or Lua from a browser request."""
import os,tempfile,hashlib
from pathlib import Path

BASE='4cd874d276a0b606261827e120a16422df974101c0103d230267c0fac159cfb3'
PATCH='737f68a8de712151f134586c66140ef93ff384fcd6dd2603e5bab06cc752272f'
# Prior Wayfinder variant with original listing text and additional swap rows.
# It accepts the same clipboard format. Its own installer manages its backup.
EXISTING='884ef57330acfd15f4cbc0a6ea782d820952f17de1a27bc555a0ec92138d1467'
def sha(data):return hashlib.sha256(data).hexdigest()
def files():
 root=Path(os.environ['POE2_POB']).resolve(strict=True)
 target=root/'Classes'/'TradeQuery.lua'
 if not target.is_file() or target.resolve()!=target or target.is_symlink():raise ValueError('panel')
 backup=Path(os.environ['LOCALAPPDATA'])/'WayfinderConnected'/'Backups'/sha(str(root).casefold().encode())[:20]/'TradeQuery.original.lua.bak'
 return target,backup
def status():
 try:
  target,backup=files()
  h=sha(target.read_bytes())
  if h==BASE:return 'original'
  if h==EXISTING:return 'existing'
  if h==PATCH:
   return 'installed' if backup.is_file() and sha(backup.read_bytes())==BASE else 'existing'
 except (OSError,KeyError,ValueError):pass
 return 'unsupported'
def change(action):
 target,backup=files()
 old=target.read_bytes()
 if action=='enable' and sha(old)==BASE:
  marker=b'\t-- used in PopupDialog:Draw()'
  nl='\r\n' if b'\r\n' in old else '\n'
  patch=Path(__file__).with_name('trade_panel.lua').read_text('utf-8-sig').replace('\n',nl)
  new=old.replace(marker,(patch+nl).encode()+marker)
  if sha(new)!=PATCH:raise ValueError('panel')
  backup.parent.mkdir(parents=True,exist_ok=True)
  if not backup.exists():
   with backup.open('xb') as f:
    f.write(old);f.flush();os.fsync(f.fileno())
  if backup.is_symlink() or backup.read_bytes()!=old:raise ValueError('panel')
 elif action=='undo' and sha(old)==PATCH and status()=='installed':
  new=backup.read_bytes()
  if sha(new)!=BASE:raise ValueError('panel')
 else:raise ValueError('panel')
 with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
  tmp=Path(f.name)
  f.write(new);f.flush();os.fsync(f.fileno())
 try:
  if target.read_bytes()!=old or tmp.read_bytes()!=new:raise ValueError('panel')
  os.replace(tmp,target)
 finally:tmp.unlink(missing_ok=True)
 return status()
