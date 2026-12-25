"""First-run setup with temporary files only. No native window or installed PoB needed."""
import os, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import server as s

class Location(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name).resolve()
  self.folder=self.root/'安装目录 with spaces'
  self.folder.mkdir()
  for name in (s.EXE,'Launch.lua','lua51.dll','GameVersions.lua'):
   (self.folder/name).touch()
  for change in (patch.object(s.panel,'BUNDLE',self.root/'PoB'),patch.object(s,'CFG',self.root/'settings'/'pob.txt'),patch.dict(os.environ,{})):
   change.start();self.addCleanup(change.stop)
  os.environ.pop('POE2_POB',None)

 def test_quoted_path_and_folder(self):
  file=str(self.folder/s.EXE)
  for path in (str(self.folder),file,'"'+file+'"',file.upper(),str(self.folder)+'\\'):
   self.assertEqual(s.installation(path),self.folder)
  self.assertTrue(s.request(dict(action='location',path='"'+file+'"')))
  os.environ.pop('POE2_POB')
  self.assertTrue(s.detect())
  self.assertEqual(Path(os.environ['POE2_POB']),self.folder)

 def test_invalid_path_keeps_previous_config(self):
  s.save_installation(self.folder)
  for path in ('', 'relative', 'https://example.org',r'\\server\share',self.folder/'build.xml',
               self.folder/'Setup.exe',self.folder/'PoB.lnk',self.root):
   with self.assertRaises(ValueError):s.save_installation(path)
   self.assertEqual(s.CFG.read_text('utf8'),str(self.folder))
  (self.folder/'Launch.lua').unlink()
  with self.assertRaisesRegex(ValueError,'incomplete'):s.installation(self.folder)

 def test_portable_and_manual_switch(self):
  import shutil
  with patch.object(s,'LITE',False):self.check_full_install(shutil)

 def check_full_install(self,shutil):
  shutil.copytree(self.folder,s.panel.BUNDLE)
  self.assertTrue(s.connection()['usingBundle'])
  s.save_installation(self.folder)
  self.assertFalse(s.connection()['usingBundle'])
  self.assertEqual(s.connection()['panel'],'missing')
  s.request({'action':'location','useBundle':True})
  self.assertTrue(s.connection()['usingBundle'])
  self.assertEqual(s.CFG.read_text('utf8'),'@bundle')

 def test_lite_reuses_explicit_full_path_and_ignores_bundle(self):
  with patch.object(s,'LITE',True),patch.object(s,'CFG',self.root/'pob-lite.txt'),patch.object(s,'installed_folders',return_value=[]):
   self.assertIsNone(s.bundled())
   (self.root/'pob.txt').write_text('@bundle',encoding='utf8')
   self.assertFalse(s.detect())
   (self.root/'pob.txt').write_text(str(self.folder),encoding='utf8')
   self.assertTrue(s.detect())
   self.assertEqual(Path(os.environ['POE2_POB']),self.folder)
   self.assertTrue(s.connection()['lite'])
   self.assertFalse(s.CFG.exists())

 def test_confirmation_is_bound_to_selected_panel(self):
  with patch.object(s,'installed_folders',return_value=[self.folder]):
   self.assertTrue(s.detect())
   with patch.object(s.panel,'change') as change:
    for folder,code in [(str(self.root),''),(str(self.folder),'outdated')]:
     with self.assertRaisesRegex(ValueError,'panelChanged'):
      s.request(dict(action='panel',operation='enable',confirm='TradeQuery.lua',folder=folder,panelCode=code))
    change.assert_not_called()

 def test_picker_separate_from_planner(self):
  with patch.object(s.subprocess,'Popen') as mock:
   proc=mock.return_value
   proc.returncode=0
   proc.communicate.return_value=(str(self.folder/s.EXE).encode('utf8'),None)
   with s.gate:
    self.assertEqual(s.request({'action':'browse'})['path'],str(self.folder/s.EXE))
   self.assertFalse(s.CFG.exists())
   proc.communicate.return_value=(b'\n',None)
   self.assertEqual(s.browse()['path'],'')
   proc.communicate.side_effect=[subprocess.TimeoutExpired('picker',120),(b'',None)]
   with self.assertRaisesRegex(ValueError,'timeout'):s.browse()
   self.assertIsNone(s.picker)
   mock.side_effect=OSError('test')
   with self.assertRaisesRegex(ValueError,'picker'):s.browse()
  self.assertTrue(s.save_installation(self.folder))

if __name__=='__main__':unittest.main()
