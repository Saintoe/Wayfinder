import base64, copy, gzip, json, math, os, re, subprocess, sys, threading, urllib.parse, hashlib
from pathlib import Path
from functools import lru_cache
from collections import Counter, OrderedDict
import xml.etree.ElementTree as ET
import passives, mana, profiles, sockets
HERE=Path(__file__).resolve().parent
CATS=('Weapon 1','Weapon 2','Helmet','Body Armour','Gloves','Boots','Ring 1','Ring 2','Belt','Amulet')
UTILITY=('Flask 1','Flask 2','Charm 1','Charm 2','Charm 3')
CUR=('exalted','chaos','vaal','divine','mirror','annul','regal','alch','aug','transmute')
ALIASES={**{k:k for k in CUR},'ex':'exalted','div':'divine','annulment':'annul','alchemy':'alch','augmentation':'aug','transmutation':'transmute'}
ELEM=('Fire','Cold','Lightning')
STATS={'life':'pseudo.pseudo_total_life','res':'pseudo.pseudo_total_elemental_resistance','chaos':'pseudo.pseudo_total_chaos_resistance','speed':'explicit.stat_2250533757','proj':'explicit.stat_1202301673','bow':'explicit.stat_1241625305','ias':'explicit.stat_681332047','add':'explicit.stat_1754445556','slots':'implicit.stat_1416292992',**{e.lower():'pseudo.pseudo_total_'+e.lower()+'_resistance' for e in ELEM}}
STATS.update(int='pseudo.pseudo_total_intelligence',str='pseudo.pseudo_total_strength',dex='pseudo.pseudo_total_dexterity',spirit='explicit.stat_3981240776')
STATS.update(profiles.IDS)
lock=threading.RLock()
worker=None
def call(op,value=''):
 global worker
 with lock:
  if not worker or worker.poll() is not None:
   worker=subprocess.Popen([sys.executable,'-B','-X','utf8',str(HERE/'pob.py')],cwd=HERE,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  w=worker
  timeout=threading.Timer(45,w.kill)
  timeout.start()
  try:
   w.stdin.write(json.dumps([op,value])+'\n');w.stdin.flush()
   for line in w.stdout:
    if line.startswith('WFRESULT '):
     ans=json.loads(line[9:])
     if 'error' in ans:raise ValueError(ans['error'])
     return ans['data']
   raise ValueError('pob')
  finally:timeout.cancel()
def close():
 global worker
 with lock:
  w,worker=worker,None
  if w is None:return
  if w.poll() is None:w.terminate()
  w.wait()
  for stream in (w.stdin,w.stdout):
   try:stream.close()
   except OSError:pass
def xml(doc):return ET.tostring(doc.getroot(),encoding='utf-8',xml_declaration=True).decode()
@lru_cache(maxsize=800)
def parse(raw):
 if not re.search(r'(?im)^Rarity:\s*(rare|unique|magic|normal)\s*$',raw) or len(raw)>20000 or '\0' in raw:
  raise ValueError('Paste the complete English item text, starting with Item Class or Rarity.')
 raw=re.sub(r'(?im)^(?:Note:|Price:|~(?:b/o|price)).*$','',raw).strip()
 raw=re.sub(r'(?im)^(?:dex|str|int|dexterity|strength|intelligence):[ \t]*\d+[^\n]*$','',raw).strip()
 item=call('parse',raw)
 if not item.get('name') or not item.get('base'):raise ValueError('PoB did not recognize the item base.')
 return item
def group_list(doc):
 tree=doc.find('Skills')
 if tree is None:return []
 group=next((n for n in tree.findall('SkillSet') if n.get('id')==tree.get('activeSkillSet','1')),tree)
 out=[]
 for i,g in enumerate(group.findall('Skill'),1):
  if g.get('enabled')=='false':continue
  names=[j.get('nameSpec') for j in g.findall('Gem') if j.get('enabled')!='false' and j.get('nameSpec')]
  if names:out.append([i,names])
 return out
def slot_nodes(doc):
 items=doc.find('Items')
 group=next(g for g in items.findall('ItemSet') if g.get('id')==items.get('activeItemSet'))
 return {s.get('name'):s for s in group.findall('Slot')}
def put(doc,swaps):
 doc=copy.deepcopy(doc)
 slots=slot_nodes(doc);items=doc.find('Items')
 new=max([int(n.get('id')) for n in items.findall('Item')]+[0])
 for name,x in swaps.items():
  if name.startswith('Jewel '):slot=jewel_slot(doc,name)
  elif name in UTILITY:
   if name not in slots:
    group=items.find("ItemSet[@id='%s']"%items.get('activeItemSet'))
    slots[name]=ET.SubElement(group,'Slot',name=name)
   slot=slots[name]
   slot.set('active','false')
  else:slot=slots[name]
  if x:
   new+=1
   el=ET.Element('Item',id=str(new));el.text='\n'+x['raw']+'\n'
   items.insert(0,el);slot.set('itemId',str(new))
  else:slot.set('itemId','0')
  if not name.startswith('Jewel '):slot.set('itemPbURL','')
 return doc
def trade_link(league,q):
 if not league.strip() or len(league)>100 or '/' in league:raise ValueError('Enter the league name.')
 return 'https://pathofexile2.com/trade/search/poe2/'+urllib.parse.quote(league.strip(),safe='')+'/'+base64.urlsafe_b64encode(gzip.compress(json.dumps(q,separators=(',',':')).encode(),mtime=0)).decode().rstrip('=')
def jewel_slot(doc,name):
 node=name.split()[1];s=passives.spec(doc)
 if int(node) not in passives.ids(s):raise ValueError('socket')
 sockets=s.find('Sockets')
 if sockets is None:sockets=ET.SubElement(s,'Sockets')
 tag=sockets.find("Socket[@nodeId='%s']"%node)
 return tag if tag is not None else ET.SubElement(sockets,'Socket',nodeId=node)

def number(n,limit=100000000):
 if not str(n).isdigit() or int(n)>limit:raise ValueError('amount')
 return int(n)

def document(source):
 if len(source)>5000000 or '\0' in source or re.search('<!(?:DOCTYPE|ENTITY)',source,re.I):
  raise ValueError('xml')
 try:doc=ET.ElementTree(ET.fromstring(source))
 except ET.ParseError:raise ValueError('xml')
 if doc.getroot().tag!='PathOfBuilding2' or any(doc.find(k) is None for k in ('Build','Items','Tree/Spec','Skills')):raise ValueError('xml')
 return doc

def skillset(doc):
 tree=doc.find('Skills')
 return next((x for x in tree.findall('SkillSet') if x.get('id')==tree.get('activeSkillSet','1')),tree)

cache=OrderedDict()
def calc(doc,key=None):
 if key:
  doc=copy.deepcopy(doc)
  i,j=map(int,key.split('.'))
  doc.find('Build').set('mainSocketGroup',str(i))
  if j:skillset(doc).findall('Skill')[i-1].set('mainActiveSkill',str(j))
 src=xml(doc)
 digest=hashlib.sha256(src.encode()).digest()
 if digest not in cache:
  a=call('calc',src)
  for k in ('treeSlots','utilities','items'):
   if not a.get(k):a[k]={}
  a['sustain']=mana.profile(a)
  a['skillLevel']=a['skill'].get('level')
  if len(cache)>450:cache.popitem(last=False)
  cache[digest]=a
 return cache[digest]

def report(s):
 keys=('TotalEHP','Life','EnergyShield','Armour','Evasion','SpiritUnreserved','PhysicalMaximumHitTaken',
       'DeflectChance','EvadeChance','Speed','skillLevel','weaponAPS','manaSource','HitChance','BlockChance','Mana','ManaRegen','ChaosResist','EffectiveMovementSpeedMod',
       'Str','Dex','Int','ReqStr','ReqDex','ReqInt','FireResistTotal','ColdResistTotal','LightningResistTotal','sustain')
 return {k:s[k] for k in keys if k in s}

def get_items(doc):
 names={}
 for slot,node in slot_nodes(doc).items():
  if slot not in CATS+UTILITY:continue
  it=doc.find("Items/Item[@id='%s']"%number(node.get('itemId','0')))
  if it is None:continue
  lines=it.text.strip().splitlines()
  if len(lines)<2:continue
  unique='UNIQUE' in lines[0].upper()
  names[slot]=dict(name=lines[1],base=lines[2] if len(lines)>2 and (unique or 'RARE' in lines[0].upper()) else '',unique=unique)
 return names

def load(source,itemset=None):
 doc=document(source)
 items=doc.find('Items')
 sets={x.get('id'):x.get('title') or x.get('id') for x in items.findall('ItemSet')}
 if itemset:
  if itemset not in sets:raise ValueError('xml')
  items.set('activeItemSet',itemset)
 for node in slot_nodes(doc).values():
  if node.get('name') in UTILITY:node.set('active','false')
 groups=group_list(doc)
 if not groups or len(groups)>60:raise ValueError('skills')
 build=doc.find('Build')
 choices={};audits={}
 for i,names in groups:
  key=f'{i}.0'
  a=calc(doc,key)
  audits[key]=a
  parts=a.get('parts') or []
  for j in range(1,min(len(parts),8)+1) if len(parts)>1 else [0]:
   k=f'{i}.{j}'
   z=calc(doc,k) if j else a
   s=z['skill']
   vals={m:z.get(m,0) for m in ('TotalDPS','CombinedDPS','AverageDamage','TotalDotDPS','MinionDPS')}
   if any(x>0 and math.isfinite(x) for x in vals.values()) and not s.get('block'):
    choices[k]=dict(name=names[0],part=s['name'],tags=s.get('tags',[]),weapons=s.get('weapons') or [],level=s.get('level'),ws=z['ws'],**vals)
 for key,entry in choices.items():entry['role']=profiles.detect({'skills':choices},key)
 main=str(build.get('mainSocketGroup'))
 primary=next((k for k in choices if k.split('.')[0]==main),next(iter(choices),next(iter(audits))))
 groups_xml=skillset(doc).findall('Skill')
 if main.isdigit() and 0<int(main)<=len(groups_xml):
  part=main+'.'+groups_xml[int(main)-1].get('mainActiveSkill','1')
  if part in choices:primary=part
 grant_ids={m[1] for g in groups_xml if g.get('enabled')!='false' and (m:=re.match(r'Item:(\d+):',g.get('source','')))}
 base=calc(doc,primary)
 tree=passives.inspect(doc,True)
 slots=[s for s in CATS if s in slot_nodes(doc)]+list(UTILITY[:2])+list(UTILITY[2:2+min(3,int(base.get('CharmLimit',0)))])+list(base['treeSlots'])
 equipment=get_items(doc)
 for k,v in base['items'].items():
  if k in slots and (not k.startswith('Weapon') or base['ws']==1):
   equipment[k]=dict(name=v[0],base=v[1],kind=v[2],unique=equipment.get(k,{}).get('unique',False))
 for k,v in base['utilities'].items():equipment[k]=dict(name=v['name'],base=v['base'])
 info=dict(level=int(build.get('level','1')),hero=build.get('ascendClassName') or build.get('className'),
    sets=sets,itemset=items.get('activeItemSet'),skills=choices,primary=primary,stats=report(base),slots=slots,
    equipment=equipment,grants=[k for k,v in slot_nodes(doc).items() if k in slots and v.get('itemId') in grant_ids],passiveMap=tree.pop('map',{}),groups=len(groups),warnings=blocking(base),notices=[x for x in base['warnings'] if x not in blocking(base)])
 return dict(info=info,doc=doc,tree=tree,audit=audits,groups=groups)

def search(build,d):
 slot=d['slot'];coin=d['coin'];price=number(d['price'])
 if coin not in CUR or slot not in build['info']['slots'] or not price:raise ValueError('amount')
 cats={'Helmet':'armour.helmet','Body Armour':'armour.chest','Boots':'armour.boots','Gloves':'armour.gloves',
       'Ring 1':'accessory.ring','Ring 2':'accessory.ring','Belt':'accessory.belt','Amulet':'accessory.amulet'}
 if d.get('broad') and slot.startswith('Weapon'):
  kind=build['info']['equipment'].get(slot,{}).get('kind')
  if kind in profiles.FAMILIES:cats[slot]=profiles.FAMILIES[kind]
 if slot.startswith('Jewel '):cats[slot]='jewel'
 req={'lvl':{'max':build['info']['level']}}
 filters={'trade_filters':{'filters':{'price':dict(option=coin,max=price)}},'req_filters':{'filters':req}}
 if slot in cats:filters['type_filters']={'filters':{'category':{'option':cats[slot]}}}
 mods=[]
 for k,v in d.get('filters',{}).items():
  if not v:continue
  if k in STATS:mods.append(dict(id=STATS[k],value={'min':number(v)}))
  elif k in ('ev','ar','es','dps','pdps','edps'):filters.setdefault('equipment_filters',{'filters':{}})['filters'][k]={'min':number(v)}
 q=dict(status=dict(option='securable'),stats=[dict(type='and',filters=mods)],filters=filters)
 if d.get('unique'):q['name']=d['unique'].strip()[:100]
 if d.get('base'):q['type']=d['base'].strip()[:100]
 if not any(k in q for k in ('type','name')) and slot not in cats:raise ValueError('base')
 return trade_link(d['league'],q)

def in_scope(slot,d):
 scope=d.get('scope','all')
 if scope=='custom':return slot in d.get('picked',[])
 if scope=='gear':return slot in CATS
 if scope=='extras':return slot not in CATS
 return scope in ('all',slot)

def searches(build,d):
 """Offer suggestions, never a promise that a whole set fits the wallet."""
 owned={x['slot'] for x in d['rows'] if x['status']=='owned'}
 slots=[slot for slot in build['info']['slots'] if slot not in owned and slot not in d['locked'] and in_scope(slot,d)]
 w=d['budget']
 available={k:number(w.get(k,0)) for k in CUR}
 available['exalted']+=available['divine']*number(w.get('rate',0))
 funded=[k for k,v in available.items() if v]
 if d.get('ssf') or not funded:raise ValueError('budget')
 if not slots:raise ValueError('empty')
 result=[]
 for slot in slots:
  rules=d['rules'].get(slot,{})
  base=rules.get('base','').strip()
  unique=rules.get('unique','').strip()
  if d.get('guideMode')=='exact':
   guide=d.get('guideTargets',{}).get(slot,{})
   base=base or guide.get('base','')
   unique=unique or guide.get('unique','')
  family=d.get('broad') and slot.startswith('Weapon') and build['info']['equipment'].get(slot,{}).get('kind') in profiles.FAMILIES
  if not family and not base and not unique and slot.startswith(('Weapon','Charm','Flask','Jewel')):
   base=build['info']['equipment'].get(slot,{}).get('base','')
  links=[]
  for coin in funded:
   share=2 if slot in ('Weapon 1','Body Armour') else 1
   total=len(slots)+sum(s in slots for s in ('Weapon 1','Body Armour'))
   price=min(100000000,available[coin]) if d.get('bridgeCap') in ('smart','full') else max(1,available[coin]*share//total)
   try:
    url=search(build,dict(slot=slot,price=price,league=d['league'],coin=coin,base=base,unique=unique,broad=d.get('broad'),filters=rules.get('filters',{})))
   except ValueError as e:
    if str(e)=='base':break
    raise
   links.append(dict(url=url,coin=coin,price=price))
  result.append(dict(slot=slot,target=unique or base,links=links))
 return result

def offer(raw,slot,price,coin,gold,build):
 if slot not in build['info']['slots']:raise ValueError('slot')
 if coin not in CUR:raise ValueError('currency')
 try:x=parse(raw.strip())
 except ValueError:raise ValueError('item')
 if x.get('ignored'):raise ValueError('mods')
 expected=slot.split()[0] if slot.startswith(('Ring ','Flask ','Charm ','Jewel ')) else slot
 if slot.startswith('Weapon'):
  if x['kind'] in ('Helmet','Boots','Body Armour','Gloves','Belt','Amulet','Ring','Charm','Flask','Jewel'):raise ValueError('slot')
 elif x['kind']!=expected:raise ValueError('slot')
 if x['req']['level']>build['info']['level']:raise ValueError('level')
 return dict(x,slot=slot,price=number(price),coin=coin,gold=None if gold in (None,'') else number(gold))

def batch(build,d):
 text=d['text'].strip().replace('\r','')
 if len(text)>2000000:raise ValueError('size')
 if text.startswith('WFPICKS:'):
  blob=json.loads(text[8:])
  if blob.get('league')!=d['league']:raise ValueError('league')
  inputs=blob['items']
 else:
  chunks=re.split(r'(?im)(?=^Rarity:\s*(?:rare|unique|magic|normal)\s*$)',text)[1:]
  inputs=[]
  for chunk in chunks:
   chunk=re.sub(r'(?im)^Item Class:.*$','',chunk).strip()
   m=re.search(r'(?im)(?:~(?:b/o|price)|^Price:)\s+(\d+)\s+([a-z-]+)\s*$',chunk)
   if not m and re.search(r'(?im)~(?:b/o|price)\b|^Price:',chunk):raise ValueError('currency')
   inputs.append(dict(raw=chunk,slot=d['slot'],price=m[1] if m else d['price'],coin=ALIASES.get(m[2].lower()) if m else d['coin'],gold=d['gold']))
 if not inputs or len(inputs)>440:raise ValueError('item')
 out=[];skips=Counter()
 for v in inputs:
  try:
   slot=v['slot']
   if slot.startswith('Socket #'):slot=next((k for k,t in next(iter(build['audit'].values()))['treeSlots'].items() if t==slot),slot)
   out.append(offer(v['raw'],slot,v['price'],v['coin'],v.get('gold'),build))
  except ValueError as e:skips[str(e)]+=1
 return dict(rows=out,skips=skips)

def bill(items,wallet,rune_cost=0):
 cost=Counter()
 if rune_cost:cost['exalted']=rune_cost
 for v in items.values():
  if v['status']=='owned':continue
  cost[v['coin']]+=v['price']
  if v['gold'] is None and v['price']:cost['unknown']+=1
  cost['gold']+=v['gold'] or 0
 debt=cost['exalted']-wallet['exalted']
 if debt>0:
  if not wallet['rate']:return
  cost['exchange']=(debt+wallet['rate']-1)//wallet['rate']
  if wallet['fee'] is None:cost['unknown']+=1
  cost['gold']+=cost['exchange']*(wallet['fee'] or 0)
 if wallet['gold'] is not None and (cost['unknown'] or cost['gold']>wallet['gold']):return
 if any(cost[k]+(cost['exchange'] if k=='divine' else 0)>wallet[k] for k in CUR if k!='exalted'):return
 return dict(cost)

def blocking(stats):
 # Unspent points are notifications. Keep every other warning blocking.
 return [v for v in stats.get('warnings',[]) if not re.fullmatch(
     r'You have \d+ Weapon set [123] passives? available\.?',str(v),re.I)]

def audit(doc,b):
 count=0
 for key,old in b['audit'].items():
  new=calc(doc,key)
  if new['skill']['name']!=old['skill']['name'] or new['skill'].get('block') or new['ws']!=old['ws']:return 'skill',0
  if new.get('invalid'):return 'slot',0
  if Counter(old['skill']['supports'])-Counter(new['skill']['supports']):return 'support',0
  if any(new[k]<new.get('Req'+k,0) for k in passives.ATTR):return 'attributes',0
  if new.get('SpiritUnreserved',0)<0 or blocking(new) or new.get('requiredLevel',0)>b['info']['level']:return 'warning',0
  count+=len(new['skill']['supports'])
 return '',count
GOALS={'weighted':(82,12),'balanced':(45,40),'damage':(82,12),'defence':(12,80),'Life':(15,28),'EnergyShield':(15,28),
       'Armour':(15,28),'Evasion':(15,28),'PhysicalMaximumHitTaken':(15,28),'Mana':(15,28),'BlockChance':(15,28)}
def gain(a,old,goal,mode,damage):
 if goal=='damage':return 100*damage
 w,h=GOALS[goal]
 def diff(k,minimum=100):
  return (a.get(k,0)-old.get(k,0))/max(minimum,old.get(k,0))
 return (w*damage+h*diff('TotalEHP')+55*diff(goal,30 if goal=='BlockChance' else 300)+
         5*diff('ChaosResist',75)+5*diff('PhysicalMaximumHitTaken')+mana.score(a,old,mode))

def solve(b,d,progress):
 info=b['info'];doc=b['doc']
 wallet={k:number(d['budget'].get(k,0)) for k in (*CUR,'rate')}
 for k in ('fee','gold'):wallet[k]=None if d['budget'].get(k) in (None,'') else number(d['budget'][k])
 limit=max(1,number(d['limit'],512))
 primary=d['primary'];selected=list(dict.fromkeys(d['damage']))
 metric=d['metric']
 if metric not in ('TotalDPS','CombinedDPS','AverageDamage','TotalDotDPS','MinionDPS') or any(k not in info['skills'] for k in selected) or primary not in (*info['skills'],info['primary']):raise ValueError('skills')
 if (d['strict'] or d['goal'] in ('damage','weighted')) and not selected:raise ValueError('skills')
 goal=d['goal'];mode=mana.mode(d)
 if goal not in GOALS:raise ValueError('goal')
 if len(d['rows'])>1800:raise ValueError('size')
 fixed={};pools={};skip=Counter();seen=set();candidates={}
 pin=d.get('pin')
 if pin is not None:pin=number(pin,1799)
 for i,r in enumerate(d['rows']):
  if r['status']=='sold':continue
  if r.get('league') and r['league']!=d.get('league'):
   if r['status']=='owned':raise ValueError('stale')
   skip['stale']+=1;continue
  slot=r['slot']
  if r['status']!='owned':
   if slot in d['locked']:skip['locked']+=1;continue
   if d.get('onlyScope') and not in_scope(slot,d):skip['outside']+=1;continue
  try:x=offer(r['raw'],slot,r['price'],r['coin'],r.get('gold'),b)
  except ValueError as err:
   if r['status']=='owned':raise
   skip[str(err) if str(err) in ('level','mods','slot','amount','currency') else 'item']+=1
   continue
  x.update(id=i,status=r['status'],paid=r['status']=='owned')
  if d.get('ssf') and not x['paid'] and (x['price'] or x['gold']):skip['budget']+=1;continue
  if x['paid']:
   if slot in fixed:raise ValueError('owned')
   fixed[slot]=x
  elif bill({slot:x},wallet) is None:
   issue='unknownFee' if wallet['gold'] is not None and x['gold'] is None and x['price'] else 'budget'
   skip[issue]+=1;continue
  else:
   target=d.get('rules',{}).get(slot,{})
   if any(target.get(k) and target[k].strip().casefold()!=value.casefold() for k,value in [('base',x['base']),('unique',x['name'].split(',')[0])]):
    skip['target']+=1;continue
   if target.get('mod','').strip().casefold() not in x['raw'].casefold():skip['target']+=1;continue
   guide=d.get('guideTargets',{}).get(slot,{})
   if d.get('guideMode')=='exact' and guide and (guide.get('unique') or guide.get('base')) and not profiles.guide_matches(x,guide):
    skip['target']+=1;continue
   ident=(slot,x['raw'],x['coin'],x['price'],x['gold'])
   if ident in seen:continue
   seen.add(ident);pools.setdefault(slot,[]).append(x)
 for s in fixed:pools.pop(s,None)
 pinned=next((slot for slot,pool in pools.items() if any(x['id']==pin for x in pool)),None)
 if pin is not None and not pinned:raise ValueError('pin')
 if not pools and not fixed:return dict(results=[],excluded=skip or {'empty':1},count=0,sampled=False,candidates={})
 weights=profiles.weights(d,selected)
 mana_key=d.get('manaSkill') or primary
 if mana_key not in (*info['skills'],info['primary']):raise ValueError('skills')
 def measured(test):
  a=calc(test,primary)
  if mana_key==primary:return a
  resource=calc(test,mana_key)
  return dict(a,sustain=resource['sustain'],manaSource=mana_key)
 def preference(c):
  if goal=='damage' or d.get('guideMode')!='prefer':return 0
  return sum(profiles.guide_matches(x,d.get('guideTargets',{}).get(slot)) for slot,x in c.items())
 base=measured(doc)
 before={k:calc(doc,k).get(metric,0) for k in selected}
 if not all(v>0 and math.isfinite(v) for v in before.values()):raise ValueError('skills')
 refdoc=put(doc,fixed)
 ref=measured(refdoc)
 fixed_damage=profiles.delta(before,{k:calc(refdoc,k).get(metric,0) for k in before},weights) if fixed else 0
 if ref['ws']!=1 and any(k.startswith('Weapon') for k in (*pools,*fixed)):raise ValueError('weapon')
 floors={k+'ResistTotal':int(d['elements']) for k in ELEM}
 floors['ChaosResist']=int(d['chaos'])
 floors.update({k:number(v) for k,v in d['minimums'].items() if v!='' and k in ('Life','EnergyShield','TotalEHP','Evasion','Armour','PhysicalMaximumHitTaken','HitChance','SpiritUnreserved','BlockChance','Mana')})
 stepwise=bool(d.get('flex'))
 def floor(k,v):
  return min(v,base.get(k,v)) if stepwise and k.endswith('ResistTotal') else v
 keys=list(floors)+list(passives.ATTR)
 goals=list(floors.values())+[ref.get('Req'+k,0) for k in passives.ATTR]
 def missing(values):
  return sum(max(0,v-x)/max(30,abs(v)) for v,x in zip(goals,values))
 def utility_score(k,x,a):
  explicit=any(d['rules'].get(k,{}).get(name,'').strip() for name in ('base','mod','unique'))
  old=base['utilities'].get(k,{})
  current=a['utilities'].get(k,{})
  def utility(u):
   # Relative preference only. Do not count temporary effects as permanent buffs.
   mods=u.get('mods','')
   worth=u.get('quality',0)
   for value in re.findall(r'([\d.]+)% (?:reduced Charges per use|increased Amount Recovered|increased Charges gained|increased Duration|increased Maximum Charges)',mods,re.I):
    worth+=float(value)
   return worth
  improvement=utility(current)-utility(old)
  if not explicit and (old.get('base')!=x['base'] or improvement<=0):return None
  return 1+max(0,min(1,improvement/100))
 # Measure swaps once, then retain high-score, low-cost and requirement-repair paths.
 beam=[({},0,tuple(ref.get(k,0) for k in keys),0)]
 sampled=False;singles=[];width=max(360,limit*6)
 count=sum(map(len,pools.values()));n=0
 # Keep contrasting repairs, high damage, low cost and compact sets.
 for slot,items in sorted(pools.items(),key=lambda t:(t[0]!=pinned,t[0].startswith('Ring '),len(t[1]))):
  features=[]
  for x in items:
   n+=1;progress('measure',n,count)
   try:
    single=put(refdoc,{slot:x})
    a=measured(single)
    values={k:calc(single,k).get(metric,0) for k in selected}
   except ValueError:skip['item']+=1;continue
   req=passives.need(a,{**fixed,slot:x})
   gaps={k:ceil for k,v in floors.items() if (ceil:=math.ceil(v-a.get(k,0)))>0}
   gaps.update({k:req[k]-a[k] for k in passives.ATTR if req[k]>a[k]})
   if a.get('SpiritUnreserved',0)<0:gaps['SpiritUnreserved']=max(gaps.get('SpiritUnreserved',0),-a['SpiritUnreserved'])
   risky=bool(a.get('invalid') or blocking(a) or a['skill'].get('block') or a['skill']['name']!=ref['skill']['name'])
   if slot not in UTILITY and a['items'].get(slot,[None,None])[1]!=x['base']:risky=True
   candidates[x['id']]=dict(ehp=a.get('TotalEHP',0),after=values,gaps=gaps,risky=risky,
        mana=a['sustain'],change=100*profiles.delta(before,values,weights) if selected else None)
   if slot==pinned and x['id']!=pin:continue
   g=gain(a,ref,goal,mode,profiles.delta(before,values,weights)-fixed_damage)
   g+=preference({slot:x})
   if slot in UTILITY:
    value=utility_score(slot,x,a)
    if value is None:skip['utility']+=1;continue
    if goal!='damage':g+=value
   features.append((x,g,tuple(a.get(k,0)-ref.get(k,0) for k in keys)))
  states=[] if slot==pinned else list(beam)
  for partial,score,values,spent in beam:
   for x,g,delta in features:
    if any(j['raw']==x['raw'] for j in partial.values()):continue
    c={**partial,slot:x}
    if bill(c,wallet) is None:continue
    v=(c,score+g,tuple(a+z for a,z in zip(values,delta)),spent+x['price']/max(1,wallet[x['coin']]+(wallet['divine']*wallet['rate'] if x['coin']=='exalted' else 0)))
    states.append(v)
    if not partial:singles.append(v)
  if len(states)>width:
   sampled=True
   gaps={id(x):missing(x[2]) for x in states}
   keep={id(states[0]):states[0]}
   for fn in (lambda x:x[1],lambda x:x[1]-80*gaps[id(x)],lambda x:x[1]-15*x[3]-20*gaps[id(x)],lambda x:(-gaps[id(x)],x[1]),lambda x:x[1]-10*len(x[0])):
    for x in sorted(states,key=fn,reverse=True)[:width//5]:keep[id(x)]=x
   # Keep competitive partial sets at different spend levels. Otherwise
   # expensive early slots can consume every path to a stronger later item.
   buckets={}
   for x in states:
    fraction=min(10,int(x[3]*10))
    currencies=tuple(sorted({item['coin'] for item in x[0].values()}))
    buckets.setdefault((fraction,currencies),[]).append(x)
   quota=max(1,width//(3*len(buckets)))
   for group in buckets.values():
    for x in sorted(group,key=lambda x:x[1]-70*gaps[id(x)],reverse=True)[:quota]:keep[id(x)]=x
   for j in range(3):
    for x in sorted(states,key=lambda x:(min(x[2][j],goals[j]+20),x[1]),reverse=True)[:width//24]:keep[id(x)]=x
   beam=list(keep.values())
  else:beam=states
 def rank(x):return x[1]-100*missing(x[2])
 ranked=sorted(beam,key=rank,reverse=True)
 trials={}
 def take(states,target):
  for x in states:
   if len(trials)>=target:break
   if x[0]:trials[tuple(t['id'] for t in x[0].values())]=x[0]
 # Preserve high-gain and value paths without treating price as a final score.
 take(sorted(beam,key=lambda x:x[1],reverse=True),limit//6)
 take(ranked,max(1,limit//2))
 take(sorted(beam,key=lambda x:(missing(x[2]),-x[1]),reverse=False),limit*3//5)
 take(sorted(beam,key=lambda x:rank(x)-12*x[3]-5*len(x[0]),reverse=True),limit*2//3)
 take((x for x in ranked if len(x[0])==2),limit*3//4)
 take(sorted(singles,key=rank,reverse=True),limit*5//6)
 take((x for x in ranked if not bill(x[0],wallet).get('exchange')),limit*9//10)
 take(ranked,limit)
 valid=[];result=[];tried=0
 def check(c,repair=False,extra=None):
  # A single imported listing cannot supply both rings or multiple sockets.
  if len({x['raw'] for x in c.values()})<len(c):return 'duplicate'
  test=put(doc,c)
  a=measured(test)
  steps=[]
  if repair:
   steps=sockets.repair(test,d,a,info['level'])
   if not steps:return 'socket'
   if any(v['price'] for v in steps) and (d.get('ssf') or wallet['gold'] is not None):return 'runeFee'
   if bill(c,wallet,sum(v['price'] for v in steps)) is None:return 'budget'
   test=sockets.replay(test,steps)
   a=measured(test)
  req=passives.need(a,c)
  changes=passives.plan(b['tree'],d,a,req)
  if changes is None:return 'attributes'
  prior={k:a[k] for k in passives.ATTR}
  if extra:changes=[*changes,extra]
  if changes:test=passives.apply(test,changes);a=measured(test)
  req=passives.need(a,c)
  if not extra and d.get('tune') and i<=8:
   for option in passives.variations(b['tree'],d,a,req,changes):variants.append((repair,option))
  if any(a[k]<req[k] for k in passives.ATTR):return 'attributes'
  if a.get('SpiritUnreserved',0)<0:return 'spirit'
  if a.get('requiredLevel',0)>info['level']:return 'level'
  if a.get('invalid') or blocking(a):return 'warning'
  for slot,x in c.items():
   if slot in UTILITY:
    if a['utilities'].get(slot,{}).get('base')!=x['base']:return 'slot'
   elif a['items'].get(slot,[None,None])[1]!=x['base']:return 'slot'
  if any(k.startswith('Charm') and int(k[-1])>a.get('CharmLimit',0) for k in set(c)|set(info['equipment'])):return 'slot'
  shortfalls={}
  for e in ELEM:
   k=e+'Resist';target=min(75,int(d['elements']))
   if a.get(k,-200)<(min(target,base.get(k,target)) if stepwise else target):return k+'Total'
   if a.get(k,-200)<target:shortfalls[k+'Total']=target-a[k]
  for k,v in floors.items():
   if a.get(k,-1000)<floor(k,v):return k
   if a.get(k,-1000)<v:shortfalls[k]=max(shortfalls.get(k,0),v-a[k])
  if mana_key!=primary:
   resource=calc(test,mana_key)
   if resource['skill'].get('block') or resource['skill']['name']!=info['skills'][mana_key]['part'] or resource['ws']!=info['skills'][mana_key]['ws']:return 'skill'
  if mana.issue(a,mode):return 'mana'
  if d['ehp'] and a.get('TotalEHP',0)<=base.get('TotalEHP',0):return 'ehp'
  after={}
  for k,old in before.items():
   stats=calc(test,k)
   if stats['ws']!=info['skills'][k]['ws'] or stats['skill']['name']!=info['skills'][k]['part'] or stats['skill'].get('block'):return 'skill'
   after[k]=stats.get(metric,0)
   if not after[k] or ((d['strict'] or goal=='damage') and after[k]<=old+1e-7):return 'dps'
  delta=profiles.delta(before,after,weights)
  if goal=='weighted' and delta<=0:return 'weightedDps'
  score=gain(a,base,goal,mode,delta)
  for k,x in c.items():
   if k in fixed:continue
   if k in UTILITY:
    value=utility_score(k,x,a)
    if value is None:return 'utility'
    if goal!='damage':score+=value
   elif goal!='damage' and any(str(d['rules'].get(k,{}).get(t,'')).strip() for t in ('base','mod','unique')):score+=.5
  if score<=0 and len(c)>len(fixed):return 'gain'
  cost=bill(c,wallet,sum(v['price'] for v in steps))
  valid.append((score+preference(c),c,a,prior,req,changes,cost,after,shortfalls,steps))
 if len(pools)==1:
  # Always check every single-slot candidate, including those beyond the set shortlist.
  take(singles,len(singles))
 if not pools and fixed:trials[()]=dict()
 if pinned and not trials:skip['pin']+=1
 for i,partial in enumerate(trials.values(),1):
  progress('compare',i,len(trials))
  combination={**fixed,**partial}
  try:
   variants=[];start=len(valid)
   reason=check(combination)
   if d.get('runes') and (reason in [e+'ResistTotal' for e in ELEM] or (len(valid)>start and valid[-1][8])):
    problem=check(combination,True)
    if not problem:reason=None
    elif problem in ('budget','runeFee'):skip[problem]+=1
   if reason in (None,'gain','ehp','mana','dps','weightedDps','Life','Mana','HitChance','TotalEHP','EnergyShield','Evasion','PhysicalMaximumHitTaken'):
    for repaired,extra in variants:
     if repaired!=any(flag for flag,_ in variants):continue
     try:
      tried+=1
      check(combination,repaired,extra)
     except ValueError:continue
    if len(valid)>start:reason=None
  except ValueError:reason='item'
  if reason:skip[reason]+=1
 delivered=set()
 valid.sort(key=lambda v:(goal!='damage' and bool(v[8]),-v[0],len(v[5]),v[6].get('exchange',0)+v[6].get('divine',0),sum(v[6].values())))
 for i,(score,c,a,prior,req,changes,cost,after,shortfalls,steps) in enumerate(valid,1):
  signature=tuple(sorted(x['id'] for x in c.values()))
  if signature in delivered:continue
  test=put(doc,c)
  if steps:test=sockets.replay(test,steps)
  test=passives.apply(test,changes)
  progress('audit',i,len(valid))
  reason,links=audit(test,b)
  if reason:skip[reason]+=1;continue
  order=passives.equip_order(doc,c,changes,base)
  if order is None:skip['attributes']+=1;continue
  delivered.add(signature)
  advice=dict(changes=changes,before=prior,required=req) if changes else None
  result.append(dict(shortfalls=shortfalls,runes=steps,weightedGain=100*profiles.delta(before,after,weights),ids=[x['id'] for x in c.values()],stats=dict(report(a),passives=advice,equipOrder=order),cost=cost,after=after,before=before,links=links))
  if len(result)==3:break
 return dict(results=result,excluded=skip,candidates=candidates,variations=tried,pin=pin,before=before,count=len(trials),sampled=len(pools)>1 and (sampled or len(beam)-1>limit),baseline=report(base))

def export(b,d,index):
 r=b['last']['results'][index]
 swaps={d['rows'][i]['slot']:parse(d['rows'][i]['raw']) for i in r['ids']}
 test=put(b['doc'],swaps)
 if r.get('runes'):test=sockets.replay(test,r['runes'])
 test=passives.apply(test,(r['stats'].get('passives') or {}).get('changes',[]))
 i,j=map(int,d['primary'].split('.'));test.find('Build').set('mainSocketGroup',str(i))
 if j:skillset(test).findall('Skill')[i-1].set('mainActiveSkill',str(j))
 with lock:
  call('calc',xml(test))
  return call('export')
