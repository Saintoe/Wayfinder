"""Test the bidirectional clipboard protocol without a clipboard or network."""
import json,unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
import bridge,panel,planner as p

class Connected(unittest.TestCase):
 def setUp(self):
  self.slots=[*p.CATS,*p.UTILITY,'Jewel 44']
  self.b={'doc':None,'info':{'slots':self.slots,'primary':'1.0','level':80,'stats':{},'equipment':{
      k:{'base':'Sample Base'} for k in self.slots}}}
  self.d=dict(league='Example League',budget=dict(exalted=100,divine=2),goal='balanced',
              locked=[],rules={},rows=[])
  patcher=patch.object(p,'calc',return_value={'treeSlots':{'Jewel 44':'Socket #1'}})
  patcher.start();self.addCleanup(patcher.stop)
  self.wire=json.loads(bridge.make_plan(self.b,self.d)['wire'][9:])
  self.offer=dict(slot='Socket #1',price=1,coin='exalted',gold='',raw='Untrusted text',seller='Vendor')
  self.d['packet']='WFPICKS:'+json.dumps(dict(key=self.wire['key'],league=self.d['league'],items=[self.offer]*2))
 def test_sent(self):
  self.assertEqual(len(self.wire['urls']),16)
  for slot,url in self.wire['urls'].items():
   self.assertTrue(url.startswith('https://www.pathofexile.com/trade2/search/poe2/Example League/H4sI'))
   self.assertEqual(len(url.split('/')[-1])%4,0)
   q=bridge.unpack_url(url)
   self.assertEqual(q['status']['option'],'securable')
   self.assertEqual(q['filters']['req_filters']['filters']['lvl']['max'],80)
   if slot=='Weapon 1':self.assertEqual(q['filters']['trade_filters']['filters']['price']['option'],'divine')
 def test_empty_jewel_socket(self):
  self.b['info']['equipment'].pop('Jewel 44')
  self.d.update(scope='Jewel 44')
  request=json.loads(bridge.make_plan(self.b,self.d)['wire'][9:])
  query=bridge.unpack_url(request['urls']['Socket #1'])
  self.assertEqual(query['filters']['type_filters']['filters']['category']['option'],'jewel')
  self.assertNotIn('type',query)
 def test_locked_and_single(self):
  self.d.update(locked=['Boots'],rows=[dict(slot='Helmet',status='owned')])
  slots=json.loads(bridge.make_plan(self.b,self.d)['wire'][9:])['urls']
  self.assertNotIn('Boots',slots)
  self.assertNotIn('Helmet',slots)
  self.d.update(scope='Ring 1',bridgeCoin='exalted')
  chosen=bridge.make_plan(self.b,self.d)['chosen']
  self.assertEqual([(x['slot'],x['cap']) for x in chosen],[('Ring 1',100)])
 def test_stale(self):
  for v in [dict(league='Standard'),dict(budget={'chaos':7}),dict(packet=self.d['packet'].replace(self.wire['key'],'old'))]:
   with self.assertRaisesRegex(ValueError,'mismatch'):bridge.collect(self.b,{**self.d,**v})
 def test_import(self):
  with patch.object(p,'offer',return_value=dict(raw='Sample item',base='Sapphire',slot='Jewel 44',coin='exalted',price=1,gold=None)):
   result=bridge.collect(self.b,self.d)
   self.assertEqual(result['added'],1)
   item=result['rows'][0]
   self.assertEqual(bridge.unpack_url(item['link'])['filters']['trade_filters']['filters']['account']['input'],'Vendor')
   self.assertIsNone(item['gold'])
   self.d['rows']=[dict(item,status='sold')]
   self.assertEqual(bridge.collect(self.b,self.d)['added'],0)
 def test_modified_panel(self):
  with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'LOCALAPPDATA':t,'POE2_POB':t}):
   folder=Path(t)/'Classes';folder.mkdir()
   file=folder/'TradeQuery.lua';file.write_bytes(b'other version')
   for action in ('enable','undo'):
    with self.assertRaises(ValueError):panel.change(action)
   self.assertEqual(file.read_bytes(),b'other version')

if __name__=='__main__':unittest.main()
