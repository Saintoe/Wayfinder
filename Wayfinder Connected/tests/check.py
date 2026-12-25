"""Offline smoke tests for the portable distribution. No PoB installation required."""
import base64, gzip, json, unittest
from collections import Counter
from unittest.mock import patch
import planner as p
import server

class Community(unittest.TestCase):
 def setUp(self):
  self.b={'info':{'slots':['Weapon 1','Body Armour','Helmet','Boots','Charm 1'],
                  'level':75,'equipment':{'Weapon 1':{'base':'Withered Wand'}}}}
  self.d={'budget':{'exalted':20,'divine':1},'rows':[],'locked':['Boots'],'league':'Standard','rules':{}}

 def test_search(self):
  self.d['rules']={'Helmet':{'filters':{'life':'80'}}}
  plans={d['slot']:d for d in p.searches(self.b,self.d)}
  self.assertNotIn('Boots',plans)
  self.assertEqual(plans['Charm 1']['links'],[])
  self.assertEqual(plans['Weapon 1']['target'],'Withered Wand')
  for x in plans['Helmet']['links']:
   data=x['url'].split('/')[-1]
   q=json.loads(gzip.decompress(base64.urlsafe_b64decode(data+'===')))
   self.assertEqual(q['status']['option'],'securable')
   self.assertEqual(q['stats'][0]['filters'][0]['value']['min'],80)
   self.assertEqual(q['filters']['req_filters']['filters']['lvl']['max'],75)
   self.assertLessEqual(x['price'],self.d['budget'][x['coin']])
  self.d.update(ssf=True)
  with self.assertRaises(ValueError):p.searches(self.b,self.d)

 def test_budget(self):
  wallet=Counter(exalted=100,divine=2,rate=35,gold=500,fee=150)
  items={'Helmet':dict(price=135,coin='exalted',gold=350,status='active'),
         'Gloves':dict(price=2,coin='divine',gold=50,status='owned')}
  self.assertEqual(p.bill(items,wallet)['exchange'],1)
  self.assertEqual(p.bill(items,wallet)['gold'],500)
  items['Gloves']['status']='active'
  self.assertIsNone(p.bill(items,wallet))
  items['Gloves']['status']='owned'
  items['Helmet']['gold']=None
  self.assertIsNone(p.bill(items,wallet))
  wallet['gold']=None
  self.assertEqual(p.bill(items,wallet)['unknown'],1)

 def test_items(self):
  v=dict(raw='Rarity: Rare\nAny\nTest',kind='Helmet',base='Test',req={'level':40})
  with patch.object(p,'parse',return_value=v):
   d=dict(slot='Helmet',text=v['raw']+'\n~b/o 2 divine\n'+v['raw'],price=3,coin='chaos',gold='',league='Standard')
   result=p.batch(self.b,d)
   self.assertEqual([(x['coin'],x['price']) for x in result['rows']],[('divine',2),('chaos',3)])
   d.update(slot='Boots')
   self.assertEqual(p.batch(self.b,d)['skips']['slot'],2)
   d.update(text=v['raw']+'\n~price 0.3 divine')
   with self.assertRaises(ValueError):p.batch(self.b,d)

 def test_build_and_config(self):
  for src in ('<unknown/>','<!DOCTYPE foo><foo/>','<PathOfBuilding2/>',''):
   with self.assertRaises(ValueError):p.document(src)
  self.assertEqual(server.ROOT,'http://127.0.0.1:48958')
  self.assertFalse(server.install('.'))
  for name in ('index.html','app.js','graph.js','graph.css','style.css'):
   self.assertTrue((server.HOME/name).is_file())
  script=(server.HOME/'app.js').read_text(encoding='utf8')
  self.assertIn('简体中文',script)
  self.assertIn('Switch to Simplified Chinese',script)

 def test_mana(self):
  a={'Mana':500,'ManaCost':25,'ManaPerSecondCost':100,'ManaRegen':70}
  a['sustain']=p.mana.profile(a)
  self.assertFalse(p.mana.issue(a,'15'))
  self.assertTrue(p.mana.issue(a,'30'))

if __name__=='__main__':unittest.main()
