"""A Windows file dialog in its own process. Only a chosen path goes to stdout."""
import ctypes as c
from ctypes import wintypes as w

DialogProc=c.WINFUNCTYPE(c.c_size_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM)

class OpenFileName(c.Structure):
 _fields_=[
  ('size',w.DWORD),('owner',w.HWND),('instance',w.HINSTANCE),
  ('filters',w.LPCWSTR),('custom',w.LPWSTR),('customSize',w.DWORD),
  ('filterIndex',w.DWORD),('file',w.LPWSTR),('fileSize',w.DWORD),
  ('fileTitle',w.LPWSTR),('titleSize',w.DWORD),('folder',w.LPCWSTR),
  ('title',w.LPCWSTR),('flags',w.DWORD),('offset',w.WORD),
  ('extension',w.WORD),('defaultExt',w.LPCWSTR),('data',w.LPARAM),
  ('hook',DialogProc),('template',w.LPCWSTR),('reserved',c.c_void_p),
  ('reserved2',w.DWORD),('extraFlags',w.DWORD)
 ]

def choose():
 user=c.windll.user32
 user.GetParent.argtypes=[w.HWND]
 user.GetParent.restype=w.HWND
 user.SetWindowPos.argtypes=[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]
 user.SetForegroundWindow.argtypes=[w.HWND]
 @DialogProc
 def on_message(child,msg,wp,lp):
  if msg==0x110: # WM_INITDIALOG, the Explorer-style hook lives in a child
   window=user.GetParent(child)
   if window:
    user.SetWindowPos(window,-1,0,0,0,0,0x0003) # topmost, keep size and position
    user.SetForegroundWindow(window)
  return 0
 buf=c.create_unicode_buffer(32768)
 cfg=OpenFileName(size=c.sizeof(OpenFileName),hook=on_message,
  title='Wayfinder - Select Path of Building-PoE2.exe',
  filters='Path of Building 2 (Path of Building-PoE2.exe)\0Path of Building-PoE2.exe\0Programs (*.exe)\0*.exe\0\0',
  filterIndex=1,file=c.cast(buf,w.LPWSTR),fileSize=len(buf),
  # Explorer, enable hook, file/path must exist, keep current dir, hide read-only
  flags=0x80000|0x20|0x1000|0x800|0x8|0x4)
 api=c.windll.comdlg32
 if api.GetOpenFileNameW(c.byref(cfg)):return buf.value
 if api.CommDlgExtendedError():raise OSError('Windows picker unavailable')
 return ''

if __name__=='__main__':
 print(choose(),flush=True)
