"""Independent planner regressions with synthetic offers and stat outputs."""
import unittest,json
from unittest.mock import patch
import planner as p,bridge,profiles,passives

class Choices(unittest.TestCase):
 def setUp(self):
  self.info=dict(slots=['Helmet','Body Armour','Boots','Ring 1','Flask 1'],equipment={},primary='1.0',
    level=55,stats={},skills={'1.0':dict(ws=1,part='Spell',tags=['Spell']),'2.0':dict(ws=1,part='Attack',tags=['Attack'])})
  self.build=dict(info=self.info,doc={},tree=dict(nodes=dict(Str=[1],Int=[],Dex=[]),free=[2],locations={1:'swap',2:'new'}),audit={})
  self.d=dict(league='Standard',profile='auto',budget=dict(exalted=30),locked=[],rules={},scope='custom',
    treeSwaps=1,picked=['Helmet','Body Armour'],goal='balanced',rows=[],metric='TotalDPS',damage=['1.0'],primary='1.0',strict=False,ehp=False,minimums={},limit=64,elements=50,chaos=0)
 def test_selected_split(self):
  d=self.d
  result=p.searches(self.build,d)
  self.assertEqual([(r['slot'],r['links'][0]['price']) for r in result],[('Helmet',10),('Body Armour',20)])
  d['locked']=['Helmet']
  self.assertEqual(p.searches(self.build,d)[0]['links'][0]['price'],30)
  d.update(picked=[])
  with self.assertRaisesRegex(ValueError,'empty'):p.searches(self.build,d)
 def test_context(self):
  d=self.d
  self.build['doc']=None
  with patch.object(p,'calc',return_value={'treeSlots':{}}):
   plan=bridge.make_plan(self.build,d)
  self.assertEqual(list(json.loads(plan['wire'][9:])['urls']),d['picked'])
  d['picked'].pop()
  with self.assertRaisesRegex(ValueError,'mismatch'):bridge.collect(self.build,d)
 def test_budget_passes(self):
  d=dict(self.d,bridgeCap='smart',budget=dict(exalted=10,divine=1))
  with patch.object(p,'calc',return_value={'treeSlots':{}}),patch.object(bridge.calibration,'measure',return_value={'life':1,'mana':7}):
   plan=bridge.make_plan(self.build,d)
  wire=json.loads(plan['wire'][9:])
  self.assertEqual(wire['pages'],10)
  for slot in d['picked']:
   urls=[wire['urls'][slot]]+[x['url'] for x in wire['extra'][slot]]
   prices=[bridge.unpack_url(u)['filters']['trade_filters']['filters']['price'] for u in urls]
   self.assertIn(dict(option='exalted',max=10),prices)
   self.assertIn(dict(option='divine',max=1),prices)
  self.assertTrue(any(x['weights']['mana']==100 for x in plan['chosen']))
  self.assertGreater(plan['passes'],4)
 def test_all_passes_keep_filters(self):
  self.build['doc']=None
  d=dict(self.d,bridgeCap='smart',budget=dict(exalted=100,divine=2,gold=5000),
         rules={'Helmet':dict(base='Leatherbound Hood',filters=dict(life=73,ev=94))})
  with patch.object(p,'calc',return_value={'treeSlots':{}}):
   plan=bridge.make_plan(self.build,d)
  wire=json.loads(plan['wire'][9:])
  for url in [wire['urls']['Helmet']]+[x['url'] for x in wire['extra']['Helmet']]:
   q=bridge.unpack_url(url)
   self.assertEqual(q['type'],'Leatherbound Hood')
   self.assertEqual(q['status']['option'],'securable')
   self.assertEqual(q['filters']['trade_filters']['filters']['fee']['max'],5000)
   self.assertEqual(q['filters']['equipment_filters']['filters']['ev']['min'],94)
   self.assertEqual(q['stats'][-1]['filters'][0]['value']['min'],73)
 def test_long_list_round_robin(self):
  slots=list(p.CATS+p.UTILITY)+['Jewel '+str(i) for i in range(8)]
  self.info.update(slots=slots,equipment={k:dict(base='Sample') for k in slots})
  self.build['doc']=None
  d=dict(self.d,scope='all',bridgeCap='smart',budget=dict(exalted=100,divine=2))
  with patch.object(p,'calc',return_value={'treeSlots':{k:k+' socket' for k in slots if k.startswith('Jewel')}}):
   plan=bridge.make_plan(self.build,d)
  wire=json.loads(plan['wire'][9:])
  self.assertEqual(len(wire['urls']),len(slots))
  self.assertTrue(all(wire['extra'].get(k) for k in wire['urls']))
  self.assertLessEqual(plan['maxOffers'],1500)
  self.assertGreaterEqual(wire['pages'],3)
 def test_pure_damage(self):
  self.assertEqual(p.gain(dict(TotalEHP=900000),dict(TotalEHP=5),'damage','off',.05),5)
  self.assertGreater(p.gain({}, {},'damage','off',.06),5)
 def test_mixed_roles(self):
  trade=profiles.trade_weights(self.info,dict(self.d,damage=['1.0','2.0'],weights={'1.0':3}),'Weapon 1')
  self.assertEqual(trade['spellLevel'],55*.75)
  self.assertEqual(trade['ias'],1)
 def test_variations(self):
  tree=self.build['tree']
  stats=dict(Str=44,Dex=50,Int=50)
  req=dict(Str=40,Dex=40,Int=40)
  self.assertFalse(list(passives.variations(tree,self.d,stats,req,[])))
  stats['Str']=45
  self.assertEqual(len(list(passives.variations(tree,self.d,stats,req,[]))),2)
  self.assertFalse(list(passives.variations(tree,dict(treeSwaps=0),stats,req,[])))
  self.assertEqual(len(list(passives.variations(tree,dict(treeSwaps=0,treePoints=1),stats,req,[]))),3)
 def solve(self,**opts):
  slots=['Helmet','Body Armour','Ring 1']
  rows=[dict(raw=k,slot=k,coin='exalted',price=10,gold=1,status='active') for k in slots]
  rows=opts.pop('offers',rows)
  def item(raw,slot,price,coin,gold,b):
   return dict(raw=raw,base=raw,name=raw,slot=slot,coin=coin,price=price,gold=gold,req={})
  def calc(doc,key):
   stats=dict(ColdResistTotal=27,FireResistTotal=60,LightningResistTotal=60,ColdResist=27,FireResist=60,LightningResist=60,ChaosResist=0)
   if 'Ring 1' in doc:stats.update(ColdResistTotal=60,ColdResist=60)
   return dict(stats,Str=50,Int=50,Dex=50,items={k:['name',v['base']] for k,v in doc.items()},skill=dict(name='Spell'),TotalEHP=100+(100 if any(v['raw']=='def' for v in doc.values()) else len(doc)),TotalDPS=100+len(doc)+(.01 if any(v['raw']=='dps' for v in doc.values()) else 0),ws=1,sustain={})
  with patch.object(p,'offer',item),patch.object(p,'put',lambda doc,c:{**doc,**c}),patch.object(p,'calc',calc),patch.object(passives,'equip_order',return_value=[]):
   return p.solve(self.build,dict(self.d,rows=rows,**opts),lambda *args:None)
 def test_deep_single(self):
  rows=[dict(raw=k,slot='Helmet',coin='exalted',price=10,gold=1,status='active') for k in ['def']+[str(i) for i in range(98)]+['dps']]
  result=self.solve(offers=rows,goal='damage',elements=27,onlyScope=True,budget={'exalted':10})
  self.assertEqual(result['count'],100)
  self.assertEqual(result['results'][0]['ids'],[99])
 def test_uneven_prices(self):
  rows=[dict(raw=k,slot=k,coin='exalted',price=v,gold=1,status='active') for k,v in [('Helmet',9),('Ring 1',1)]]
  self.assertEqual(self.solve(offers=rows,goal='damage',budget={'exalted':10})['results'][0]['cost']['exalted'],10)
  self.assertEqual(self.solve(offers=rows,goal='damage',budget={'exalted':9})['results'][0]['ids'],[1])
 def test_no_match_keeps_individual_results(self):
  r=self.solve(onlyScope=True)
  self.assertFalse(r['results'])
  self.assertEqual(set(r['candidates']),{0,1})
  self.assertEqual(r['candidates'][0]['gaps'],{'ColdResistTotal':23})
 def test_pinned_charged_and_required(self):
  r=self.solve(pin=0,budget=dict(exalted=20))
  self.assertEqual(len(r['results']),1)
  self.assertEqual(set(r['results'][0]['ids']),{0,2})
  self.assertEqual(r['results'][0]['cost']['exalted'],20)
  self.assertFalse(self.solve(pin=0,budget=dict(exalted=10))['results'])
  with self.assertRaisesRegex(ValueError,'pin'):self.solve(pin=2,onlyScope=True)

if __name__=='__main__':unittest.main()
