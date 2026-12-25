"""Offline panel integration. Executes only the verified bundled release in a disposable test process."""
from pathlib import Path
import os,tempfile,unittest,json,ctypes as c
from unittest.mock import patch
import panel,bridge,planner as p

@unittest.skipUnless((panel.BUNDLE/'Classes/TradeQuery.lua').is_file(),'Requires the Windows package')
class Portable(unittest.TestCase):
 def test_portable_panel(self):
  root=panel.BUNDLE
  before=(root/'Classes/TradeQuery.lua').read_bytes()
  stock='590a899f33332891446895dd733a34add90c2f13a181ffab806cf38237ebaa16'
  self.assertEqual(panel.sha(before),panel.PAIRS[stock])
  addon=Path(panel.__file__).with_name('trade_panel.lua').read_text('utf-8-sig')
  original=before.replace((addon.replace('\n','\r\n')+'\r\n').encode(),b'',1)
  self.assertEqual(panel.sha(original),stock)
  with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{'POE2_POB':temp,'LOCALAPPDATA':temp}):
   path=Path(temp)/'Classes/TradeQuery.lua'
   path.parent.mkdir()
   path.write_bytes(original)
   self.assertEqual(panel.status(),'original')
   self.assertEqual(panel.change('enable'),'installed')
   self.assertEqual(path.read_bytes(),before)
   self.assertEqual(panel.change('undo'),'original')
   self.assertEqual(path.read_bytes(),original)

 def test_transfer_buttons(self):
  folder=panel.BUNDLE
  slots=p.CATS+p.UTILITY
  b={'doc':None,'info':{'slots':slots,'level':75,'primary':'1.0','stats':{},
     'equipment':{k:{'base':'Sample Base'} for k in slots}}}
  d=dict(league='Example League',bridgeCap='full',budget={'exalted':80},goal='balanced',locked=[],rules={},rows=[])
  with patch.object(p,'calc',return_value={'treeSlots':{}}):
   wire=bridge.make_plan(b,d)['wire']
  plan=json.loads(wire[9:])
  self.assertEqual(plan['pages'],6)
  plan['extra']={'Ring 1':[dict(url=plan['urls']['Ring 2'],pages=2)]}
  wire='WFSEARCH:'+json.dumps(plan)
  addon=Path(panel.__file__).with_name('trade_panel.lua').read_text('utf-8-sig')
  lua_test=r"""
package.path="lua/?.lua;lua/?/init.lua;./?.lua;"..package.path
local dkjson=require("dkjson")
local self={tradeQueryRequests={maxFetchPerSearch=30},controls={close={},pbNotice={}},slotTables={},resultTbl={},pbLeague="Example League"}
function self:SetNotice(c,t)c.label=t end
function self:ResetResultRow(i)self.resultTbl[i]=nil end
local row_height,pane_margins_vertical=20,16
local function new()
 return {ButtonControl=function(_,a,b,name,callback)return {click=callback,Draw=function()end,label=name}end}
end
local output,current
function Paste() return [==["""+wire+r"""]==] end
function Copy(t)output=t end
for i,name in ipairs({"""+','.join(json.dumps(k) for k in slots)+r"""}) do
 self.slotTables[i]={slotName=name}
 self.controls['uri'..i]={SetText=function(box,v) box.buf=v end}
 local button={label='Price Item',IsEnabled=function()return true end}
 self.controls['priceButton'..i]=button
 button.onClick=function()assert(not current);current=i;button.label="Searching..."end
end
"""+addon+r"""
local c=self.controls
assert(c.wayfinderFill.label=='Fill from Wayfinder' and c.wayfinderPrice.label=='Price All' and c.wayfinderCopy.label=='Copy results for Wayfinder')
c.wayfinderFill.click()
assert(c.uri15.buf,c.pbNotice.label)
self.tradeTypeIndex=2
c.wayfinderPrice.click()
assert(not current)
self.tradeTypeIndex=1
c.wayfinderPrice.click()
for i=1,15 do
 assert(current==i)
 c.wayfinderPrice:Draw()
 assert(self.tradeQueryRequests.maxFetchPerSearch==60)
 if i==7 then self.resultTbl[7]={{item_string="Rarity: RARE\nGlacier Band\nSapphire Ring\nImplicits: 1\n+25% to Cold Resistance\n+70 to maximum Life",amount=1,currency='exalted',trader='Sample',whisper='PRIVATE'}} end
 if i==4 then c.wayfinderPrice.click()end
 c['priceButton'..i].label="Price Item"
 current=nil
 self.backoffFinish=12
 c.wayfinderPrice:Draw()
 assert(not current)
 self.backoffFinish=nil
 c.wayfinderPrice:Draw()
 if i==4 then assert(not current);c.wayfinderPrice.click()end
end
assert(current==7 and self.tradeQueryRequests.maxFetchPerSearch==20)
self.resultTbl[7]={{item_string="Rarity: RARE\nGlacier Band\nSapphire Ring\nImplicits: 1\n+25% to Cold Resistance\n+71 to maximum Life",amount=1,currency='exalted',trader='Sample',whisper='PRIVATE'}}
c.priceButton7.label='Price Item'
current=nil
c.wayfinderPrice:Draw()
assert(not current and c.wayfinderPrice.label=='Price All' and self.tradeQueryRequests.maxFetchPerSearch==30)
c.wayfinderCopy.click()
assert(output and not output:find('PRIVATE'))
return output
"""
  cwd=Path.cwd()
  with os.add_dll_directory(str(folder)),patch.dict(os.environ,{'POE2_POB':str(folder)}):
   os.chdir(folder)
   lua=c.CDLL(str(folder/'lua51.dll'))
   lua.luaL_newstate.restype=c.c_void_p
   vm=c.c_void_p(lua.luaL_newstate())
   lua.lua_tolstring.restype=c.c_char_p
   try:
    lua.luaL_openlibs(vm)
    for raw in ((folder/'Classes/TradeQuery.lua').read_bytes(),lua_test.encode()):
     lua.lua_settop(vm,0)
     if lua.luaL_loadstring(vm,raw):self.fail(lua.lua_tolstring(vm,-1,None))
    if lua.lua_pcall(vm,0,1,0):self.fail(lua.lua_tolstring(vm,-1,None))
    packet=lua.lua_tolstring(vm,-1,None).decode('utf8')
    result=bridge.collect(b,dict(d,packet=packet))
    self.assertEqual(result['added'],2)
    self.assertEqual(result['rows'][0]['slot'],'Ring 1')
   finally:
    lua.lua_close(vm);p.close();os.chdir(cwd)
if __name__=='__main__':unittest.main()
