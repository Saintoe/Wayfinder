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
  with patch.object(p,'calc',return_value={'treeSlots':{}}):
   plan=bridge.make_plan(self.build,d)
  self.assertEqual(list(json.loads(plan['wire'][9:])['urls']),d['picked'])
  d['picked'].pop()
  with self.assertRaisesRegex(ValueError,'mismatch'):bridge.collect(self.build,d)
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
  def item(raw,slot,price,coin,gold,b):
   return dict(raw=raw,base=raw,name=raw,slot=slot,coin=coin,price=price,gold=gold,req={})
  def calc(doc,key):
   stats=dict(ColdResistTotal=27,FireResistTotal=60,LightningResistTotal=60,ColdResist=27,FireResist=60,LightningResist=60,ChaosResist=0)
   if 'Ring 1' in doc:stats.update(ColdResistTotal=60,ColdResist=60)
   return dict(stats,Str=50,Int=50,Dex=50,items={k:['name',k] for k in doc},skill=dict(name='Spell'),TotalEHP=100+len(doc),TotalDPS=100+len(doc),ws=1,sustain={})
  with patch.object(p,'offer',item),patch.object(p,'put',lambda doc,c:{**doc,**c}),patch.object(p,'calc',calc),patch.object(passives,'equip_order',return_value=[]):
   return p.solve(self.build,dict(self.d,rows=rows,**opts),lambda *args:None)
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
