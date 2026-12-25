"""Run PoB in a separate Python process. Only accept XML from the local planner."""
import os, sys, json, ctypes as c, pathlib, traceback
home=pathlib.Path(__file__).resolve().parent
p=pathlib.Path(os.environ['POE2_POB'])
os.chdir(p)
directory=os.add_dll_directory(str(p))
lua=c.CDLL(str(p/'lua51.dll'))
def fn(name,t,*a):
 f=getattr(lua,name);f.argtypes=a;f.restype=t
 return f
P=c.c_void_p; I=c.c_int; S=c.c_char_p
L=fn('luaL_newstate',P)()
fn('luaL_openlibs',None,P)(L)
top=fn('lua_settop',None,P,I)
string=fn('lua_tolstring',S,P,I,P)
def run(src):
 err=fn('luaL_loadstring',I,P,S)(L,src.encode())
 if not err:err=fn('lua_pcall',I,P,I,I,I)(L,0,0,0)
 if err:raise ValueError(string(L,-1,None).decode(errors='replace')[:500])
run(r"""
arg={};package.path="lua/?.lua;lua/?/init.lua;./?.lua;"..package.path
package.cpath="./?.dll;"..package.cpath
print=function() end
local ro=io.open
io.open=function(path,mode)
 if path=="installed.cfg" or path=="first.run" or path:match("Settings.xml") then return nil end
 if mode and mode:find("[wa+]") then error('PoB write blocked') end
 return ro(path,mode)
end
os.execute=nil;os.remove=nil;os.rename=nil;io.popen=nil
work="./"
""")
run((home/'simple.lua').read_text(encoding='utf-8-sig'))
run((home/'wrapper.lua').read_text(encoding='utf-8-sig').split('\n',1)[1].replace('dofile("_SimpleGraphic.def.lua")','').replace('dofile("Launch.lua")','dofile("Launch.lua")\nlaunch.CheckForUpdate=function() end').replace('io.read("*l")','error(__mainObject__.promptMsg)'))
run(r"""
local function skill(sk)
 local su={}
 for j,v in ipairs(sk.effectList or {}) do if j>1 then table.insert(su,v.grantedEffect.name) end end
 local a=sk.activeEffect
 local tags={}
 for _,tag in ipairs({'Attack','Spell','Minion','Projectile','NonWeaponAttack','Triggered'}) do
  if (a.grantedEffect.skillTypes or {})[SkillType[tag]] then table.insert(tags,tag) end
 end
 local weapons={}
 for kind,enabled in pairs(a.grantedEffect.weaponTypes or {}) do
  if enabled and type(kind)=='string' then table.insert(weapons,kind) end
 end
 return {tags=tags,weapons=weapons,name=a.grantedEffect.name,level=a.level,block=sk.disableReason or (a.statSet and a.statSet.skillFlags.disable) or false,supports=su}
end
local function modifiers(it)
 local lines={}
 for _,list in ipairs({it.implicitModLines or {},it.explicitModLines or {},it.runeModLines or {}}) do
  for _,m in ipairs(list) do
   if m.line then
    local line=m.line
    if m.range then line=itemLib.applyRange(line,m.range,m.valueScalar,m.corruptedRange) end
    table.insert(lines,line)
   end
  end
 end
 local def=it.armourData or {}
 return {name=it.name,mods=table.concat(lines,"\n"),ev=def.Evasion or 0,es=def.EnergyShield or 0}
end
function readbuild(xml)
 loadBuildFromXML(xml,"Wayfinder")
 runCallback('OnFrame');runCallback('OnFrame')
 if launch.promptMsg then error(launch.promptMsg) end
 local e=build.calcsTab.mainEnv
 local o=build.calcsTab.mainOutput
 build:RefreshStatList()
 local r={ws=e.weaponSet,skill=skill(e.player.mainSkill),skills={},warnings=build.controls.warnings.lines,requiredLevel=0,items={},gearMods={}}
 for _,k in ipairs({'ReqStr','ReqDex','ReqInt','Str','Dex','Int','Spirit','SpiritUnreserved','CharmLimit','ManaCost','ManaRegen','ManaRegenRecovery','NetManaRegen','ManaUnreserved','ManaLeechGainRate','ManaLeechRateTotal','ManaOnHitRate','Speed','ManaPerSecondCost','ManaOnKill','Evasion','Armour','EnergyShield','Life','AverageDamage','TotalDPS','TotalDotDPS','CombinedDPS','TotalEHP','HitChance','BlockChance','Mana','PhysicalMaximumHitTaken','ColdMaximumHitTaken','FireMaximumHitTaken','LightningMaximumHitTaken','ChaosMaximumHitTaken','EffectiveMovementSpeedMod','MovementSpeedMod','EvadeChance','DeflectChance','FireResistTotal','ColdResistTotal','LightningResistTotal','ChaosResist','FireResist','ColdResist','LightningResist'}) do r[k]=o[k] end
 r.MinionDPS=(o.Minion or {}).CombinedDPS or 0
 for _,req in ipairs(e.requirementsTableGems or {}) do
  if req.source=="Support Gems" then r.supportCost={req.Str,req.Dex,req.Int} end
 end
 local main=e.player.mainSkill
 r.parts={}
 if main.socketGroup then
  for i,sk in ipairs(main.socketGroup.displaySkillList or {}) do
   if sk.activeEffect then table.insert(r.parts,sk.activeEffect.grantedEffect.name) end
  end
 end
 local seen={}
 for _,name in ipairs(r.skill.supports) do seen[name]=true end
 for _,sk in ipairs(e.player.activeSkillList) do
  local detail=skill(sk)
  table.insert(r.skills,detail)
  -- Some supports affect the secondary attack only, e.g. Ice Fragments.
  if main.socketGroup and sk.socketGroup==main.socketGroup and not detail.block then
   for _,name in ipairs(detail.supports) do
    if not seen[name] then table.insert(r.skill.supports,name);seen[name]=true end
   end
  end
 end
 for _,gr in ipairs(build.skillsTab.socketGroupList) do
  if gr.enabled then for _,g in ipairs(gr.gemList) do if g.enabled then r.requiredLevel=math.max(r.requiredLevel,g.reqLevel or 0) end end end
 end
 r.treeSlots={};r.utilities={};r.invalid={}
 for name,slot in pairs(build.itemsTab.slots) do
  local v=build.itemsTab.items[slot.selItemId]
  if v and not build.itemsTab:IsItemValidForSlot(v,name) then table.insert(r.invalid,name) end
 end
 for key,slot in pairs(build.itemsTab.slots) do
  if key:match('^Flask %d+$') or key:match('^Charm %d+$') then
   local v=build.itemsTab.items[slot.selItemId]
   if v and build.itemsTab:IsItemValidForSlot(v,key) then
    r.utilities[key]={name=v.name,base=v.baseName,mods=modifiers(v).mods,quality=v.quality or 0}
   end
  end
 end
 local socketIds={}
 for id,s in pairs(build.itemsTab.sockets) do
  if build.spec.allocNodes[id] then table.insert(socketIds,id) end
 end
 table.sort(socketIds)
 for i,id in ipairs(socketIds) do
  local s=build.itemsTab.sockets[id]
  if not s.inactive and build.spec.allocNodes[id] and not build.spec.nodes[id].containJewelSocket and not build.spec.nodes[id].charmSocket then
   local key="Jewel "..id
   local jewel=build.itemsTab.items[s.selItemId]
   if not jewel or build.itemsTab:IsItemValidForSlot(jewel,key) then r.treeSlots[key]="Socket #"..i end
  end
 end
 for k,v in pairs(e.player.itemList) do
  r.items[k]={v.name,v.baseName,v.type};r.gearMods[k]=modifiers(v)
  if k=='Weapon 1' then r.weaponDPS=((v.weaponData or {})[1] or {}).TotalDPS;r.weaponAPS=((v.weaponData or {})[1] or {}).AttackRate end
  r.requiredLevel=math.max(r.requiredLevel,(v.requirements or {}).level or 0)
 end
 return require('dkjson').encode(r)
end
function sockets(raw)
 local json=require('dkjson')
 local q=json.decode(raw)
 local it=new('Item'):Item(q.raw)
 it:BuildModList()
 local list=build.itemsTab:GetValidRunesForItem(it)
 local options={}
 for _,r in ipairs(list) do
  if r.name and r.name~='None' then
   options[r.name]={kind=r.type,limit=r.limit,level=r.req,lines=r.lines,bound=r.isSocketBound}
  end
 end
 local names={}
 for i=1,it.itemSocketCount or 0 do
  local old=it.runes[i] or 'None'
  names[i]=old
  if q.names and q.names[i]~=old then
   assert(options[q.names[i]] and not build.itemsTab:IsSocketBoundRune(it,old,list),'Invalid socket replacement')
   it.runes[i]=q.names[i]
  end
 end
 if q.names then
  assert(#q.names==#names)
  it:UpdateRunes()
  it:BuildModList()
  return json.encode({raw=it:BuildRaw()})
 end
 return json.encode({names=names,options=options})
end
function parseitem(raw)
 local it=new('Item'):Item(raw)
 if not it.base then error('Unknown base. Copy the English item text including Rarity, name and base type.') end
 it:BuildModList()
 local r=it.requirements or {}
 local ignored={}
 for _,m in ipairs(it.explicitModLines or {}) do
  if m.extra or not m.modList then table.insert(ignored,m.line or '?') end
 end
 return require('dkjson').encode({name=it.name,base=it.baseName,kind=it.type,rarity=it.rarity,quality=it.quality or 0,localMods=modifiers(it),req={level=r.level or 0,str=r.strMod or r.str or 0,dex=r.dexMod or r.dex or 0,int=r.intMod or r.int or 0},ignored=ignored,raw=it:BuildRaw()})
end
""")
def invoke(op,value):
 top(L,0)
 fn('lua_pushstring',S,P,S)(L,value.encode())
 fn('lua_setfield',None,P,I,S)(L,-10002,b'input')
 run('result='+{'sockets':'sockets(input)','calc':'readbuild(input)','parse':'parseitem(input)','export':'assert(build:SaveDB("Wayfinder"))'}[op])
 fn('lua_getfield',None,P,I,S)(L,-10002,b'result')
 s=string(L,-1,None).decode()
 return s if op=='export' else json.loads(s)
for line in sys.stdin:
 try:
  op,v=json.loads(line)
  ans={'data':invoke(op,v)}
 except Exception as ex:ans={'error':str(ex)}
 print('WFRESULT '+json.dumps(ans,ensure_ascii=True,allow_nan=False),flush=True)

