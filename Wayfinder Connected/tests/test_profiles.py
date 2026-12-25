"""Synthetic builds and prices only."""
import unittest,json
from unittest.mock import patch
from collections import Counter
import planner as p,profiles,bridge

class Profiles(unittest.TestCase):
 def test_unused_points_only(self):
  self.assertEqual(p.blocking({'warnings':['You have 1 Weapon set 2 passives available',
     'You have 1 Weapon set 3 passives available','Insufficient Spirit']}),['Insufficient Spirit'])
  self.assertTrue(p.blocking({'warnings':['You have -1 Weapon set 3 passives available']}))

 def test_distinct_skills(self):
  for tags,expected in [(['Minion','Spell'],'minion'),(['Attack','Projectile'],'projectile'),
                        (['Spell','Projectile'],'spell'),(['Attack'],'attack'),([], 'generic')]:
   info={'skills':{'1.0':{'tags':tags}}}
   d={'profile':'auto','damage':['1.0'],'primary':'1.0'}
   self.assertEqual(profiles.profile(info,d),expected)
   if expected=='spell':
    row=profiles.trade_weights(info,d,'Weapon 1')
    self.assertIn('spellLevel',row)
    self.assertNotIn('ias',row)

 def test_weighted(self):
  w=profiles.weights({'weights':{'a':3,'b':1}},['a','b'])
  self.assertAlmostEqual(profiles.delta({'a':100,'b':10},{'a':120,'b':9},w),.125)
  with self.assertRaises(ValueError):profiles.weights({'weights':{'a':-2}},['a'])

 def test_mace_and_currencies(self):
  info={'slots':['Weapon 1','Boots'],'level':55,'primary':'1.0','stats':{},
        'equipment':{'Weapon 1':{'kind':'One Hand Mace','base':'Wooden Club'}},
        'skills':{'1.0':{'part':'Thunderous Impact'}}}
  build={'doc':None,'info':info}
  d=dict(profile='auto',primary='1.0',broad=True,bridgeCap='smart',league='Standard',budget={'exalted':20,'divine':1},
         locked=['Boots'],rules={},goal='balanced',rows=[dict(status='active',slot='Weapon 1',coin='divine')])
  with patch.object(p,'calc',return_value={'treeSlots':{}}):
   plan=bridge.make_plan(build,d)
   urls=json.loads(plan['wire'][9:])['urls']
   self.assertEqual(list(urls),['Weapon 1'])
   q=bridge.unpack_url(urls['Weapon 1'])
   self.assertNotIn('type',q)
   self.assertEqual(q['filters']['type_filters']['filters']['category']['option'],'weapon.onemace')
   self.assertEqual(q['filters']['trade_filters']['filters']['price'],dict(max=20,option='exalted'))
   self.assertIn(profiles.IDS['meleeLevel'],[v['id'] for v in q['stats'][0]['filters']])
   d['rules']={'Weapon 1':{'base':'Smithing Hammer'}}
   self.assertEqual(p.searches(build,d)[0]['target'],'Smithing Hammer')

 def test_rune_budget(self):
  money=Counter(exalted=3,fee=None,rate=0,gold=None)
  self.assertIsNone(p.bill({},money,4))
  self.assertEqual(p.bill({},money,3)['exalted'],3)

if __name__=='__main__':unittest.main()
