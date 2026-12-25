"""Local build picker and two clipboard messages. No marketplace client."""
from pathlib import Path
from collections import Counter
import copy,os,json,secrets,hashlib,base64,gzip,math
import planner as p, profiles, calibration
p.STATS.update(calibration.IDS)

def library():
 root=Path(os.environ.get('POE2_BUILDS',Path.home()/'Documents'/'Path of Building (PoE2)'/'Builds')).resolve()
 roots=[(root,'Documents')]
 if os.environ.get('POE2_POB'):
  own=Path(os.environ['POE2_POB'])/'Builds'
  if own!=root and not own.is_symlink():roots.append((own,'Portable'))
 result={}
 for folder,label in roots:
  if not folder.is_dir():continue
  for f in folder.rglob('*.xml'):
   try:
    if f.resolve()!=f or f.is_symlink() or not f.is_file() or f.stat().st_size>5000000:continue
    key=hashlib.sha256(str(f).encode()).hexdigest()
    result[key]=(f,dict(id=key,name=str(f.relative_to(folder)),origin=label,modified=f.stat().st_mtime_ns))
   except OSError:continue
 return result

def builds():
 return sorted((v for f,v in library().values()),key=lambda v:v['modified'],reverse=True)

def read(key):
 if key not in (files:=library()):raise ValueError('xml')
 xml=files[key][0].read_text('utf-8-sig')
 p.document(xml)
 return xml

def context(d):
 fields=['league','budget','locked','primary','damage','goal','ssf','scope','picked','metric','profile','broad','guideMode','guideTargets','weights','manaSkill','bridgeCoin','bridgeMode','bridgeCap','mixGaps','elements','chaos','minimums','treeSwaps','treePoints','manaMode']
 fields={k:d.get(k) for k in fields}
 fields['rules']={k:v for k,v in d['rules'].items() if any(v.values())}
 fields['owned']=[r['slot'] for r in d['rows'] if r['status']=='owned']
 return json.dumps(fields,sort_keys=True)

def ensure_current(b,d):
 if b.get('library'):
  data=read(b['library'])
  if hashlib.sha256(data.encode()).digest()!=b['stamp']:raise ValueError('changed')

def unpack_url(url):
 token=url.rsplit('/',1)[1]
 return json.loads(gzip.decompress(base64.urlsafe_b64decode(token+'===')))

def alternate_families(info,d):
 # Search other supported main hand types, subject to PoB's slot and skill audit.
 current=info.get('equipment',{}).get('Weapon 1',{}).get('kind')
 if not d.get('broad') or current not in profiles.FAMILIES:return []
 skills=info.get('skills',{})
 keys=list(d.get('damage') or [d.get('primary')])
 if d.get('manaSkill'):keys.append(d['manaSkill'])
 constraints=[set(skills[k]['weapons']) for k in keys if k in skills and skills[k].get('ws',1)==1 and skills[k].get('weapons')]
 if constraints:allowed=set.intersection(*constraints)
 elif current in ('Wand','Staff','Sceptre'):allowed={'Wand','Staff','Sceptre'}
 else:return []
 possible=[k for k in profiles.FAMILIES if k!=current and k in allowed and profiles.FAMILIES[k].startswith('weapon.')]
 return sorted(possible,key=lambda k:(k.startswith('Two Hand')!=current.startswith('Two Hand'),k))[:2]

def market_url(league,q):
 token=p.trade_link(league,q).rsplit('/',1)[1]
 return 'https://www.pathofexile.com/trade2/search/poe2/'+league+'/'+token+'='*(-len(token)%4)

def make_plan(b,d):
 ensure_current(b,d)
 league=d['league'].strip()
 if not league or any(x in league for x in '\r\n/?#\\'):raise ValueError('league')
 slots=p.searches(b,d)
 missing=[x['slot'] for x in slots if not x['links']]
 slots=[x for x in slots if x['links']]
 if not slots:raise ValueError('base' if missing else 'empty')
 coins=[v['coin'] for v in slots[0]['links']]
 mode=d.get('bridgeCoin','auto')
 if mode!='auto' and mode not in coins:raise ValueError('budget')
 premium=min(p.number(d['budget'].get('divine',0)),math.ceil(len(slots)/3))
 priority=sorted([x['slot'] for x in slots if x['slot'] in p.CATS],key=lambda s:0 if s=='Weapon 1' else 1 if d['rules'].get(s,{}).get('unique') else 2 if s=='Body Armour' else 3)
 normal=[k for k in coins if k!='divine'] or coins
 sockets=p.calc(b['doc'],b['info']['primary'])['treeSlots']
 measured=calibration.measure(b,d)
 def balance(k):
  value=p.number(d['budget'].get(k,0))
  if k=='exalted':value+=p.number(d['budget'].get('divine',0))*p.number(d['budget'].get('rate',0))
  return min(value,100000000)
 parts=len(slots)+sum(x['slot'] in ('Weapon 1','Body Armour') for x in slots)
 urls={};picked={};accepted={};extra={};i=0
 for item in slots:
  slot=item['slot'];row=sockets.get(slot,slot)
  if slot.startswith('Jewel ') and row==slot:missing.append(slot);continue
  if mode!='auto':coin=mode
  elif slot in priority[:premium]:coin='divine'
  else:coin=normal[i%len(normal)];i+=1
  if mode=='auto' and d.get('mixGaps',True):
   coin=profiles.currency(slot,coins,coin,d)
  links={v['coin']:v for v in item['links']}
  q=unpack_url(links[coin]['url'])
  tf=q['filters']['trade_filters']['filters']
  price=tf['price']
  capmode=d.get('bridgeCap','smart')
  if capmode!='split' or len(slots)==1:price['max']=balance(coin)
  if d['budget'].get('gold') not in ('',None):
   tf['fee']={'max':p.number(d['budget']['gold'])}
  weights={}
  if d.get('bridgeMode','rank')=='rank' and not q.get('name') and (slot in p.CATS or slot.startswith('Jewel ')):
   priorities=calibration.for_slot(b['info'],d,slot,measured)
   weights=dict(list(priorities.items())[:24])
   if weights:q['stats'].insert(0,dict(type='weight',filters=[dict(id=p.STATS[k],value=dict(weight=v)) for k,v in weights.items()]))
  urls[row]=market_url(league,q)
  picked[row]=dict(slot=slot,coin=coin,cap=price['max'],target=item['target'],weights=weights)
  labels={**calibration.GLOBAL,**calibration.LOCAL,**calibration.DEFENCE}
  picked[row]['priorities']=[f"{calibration.label(k)} × {v:g}" for k,v in weights.items() if k in labels][:6]
  accepted[row]={coin:price['max']}
  def enqueue(other,n):
   url=market_url(league,other)
   if url==urls[row] or any(r['url']==url for r in extra.get(row,())):return
   if len(extra.get(row,[]))<5:
    extra.setdefault(row,[]).append(dict(url=url,pages=n))
  if capmode=='smart' and len(slots)>1 and price['max']>1 and weights:
   cheap=copy.deepcopy(q)
   part=2 if slot in ('Weapon 1','Body Armour') else 1
   cheap['filters']['trade_filters']['filters']['price']['max']=max(1,price['max']*part//parts)
   enqueue(cheap,2)
  if mode=='auto' and len(coins)>1 and capmode!='split':
   others=[k for k in coins if k!=coin]
   alt=profiles.currency(slot,others,'exalted' if 'exalted' in others else others[0],d)
   other=copy.deepcopy(q)
   other['filters']['trade_filters']['filters']['price']=dict(option=alt,max=balance(alt))
   enqueue(other,3)
  if slot=='Weapon 1' and not q.get('type') and not q.get('name'):
   for kind in alternate_families(b['info'],d):
    alt=copy.deepcopy(q)
    alt['filters']['type_filters']['filters']['category']['option']=profiles.FAMILIES[kind]
    enqueue(alt,4)
  if weights and (len(slots)<=3 or slot=='Weapon 1' or len(priorities)>24):
   # Let lower-ranked affixes compete without the strongest group. Include
   # the tail first so truncating a weighted group never hides those stats.
   other=copy.deepcopy(q)
   tail=list(priorities.items())[24:]
   cutoff=max(weights.values())*.9
   tail.extend((k,v) for k,v in weights.items() if v<cutoff)
   if tail:
    other['stats'][0]['filters']=[dict(id=p.STATS[k],value=dict(weight=v)) for k,v in tail[:24]]
   else:other['stats'].pop(0)
   enqueue(other,5 if len(slots)<=3 else 2)
  if capmode=='smart' and weights and len(slots)>1:
   # A 1 Divine primary still needs inexpensive Exalted alternatives.
   if mode=='auto' and coin!='exalted' and 'exalted' in coins and balance('exalted')>1:
    cheap=copy.deepcopy(q)
    cheap['filters']['trade_filters']['filters']['price']=dict(option='exalted',max=max(1,balance('exalted')//len(slots)))
    enqueue(cheap,2)
   elif price['max']>=4 and len(slots)<=5:
    mid=copy.deepcopy(q)
    mid['filters']['trade_filters']['filters']['price']['max']=price['max']//2
    enqueue(mid,3)
 # Limit initial and follow-up requests to the size of the import buffer.
 # Round-robin across slots before assigning a second page to any extra
 # pass. Reserve enough room for affordable and alternate currency results.
 size=max(1,len(urls))
 target=10 if size<=5 else 8 if size<=10 else 6
 pages=max(1,min(target,(150-min(sum(map(len,extra.values())),75))//size))
 left=150-pages*len(urls)
 follow=[entries[i] for i in range(5) for entries in extra.values() if len(entries)>i]
 wanted=[entry['pages'] for entry in follow]
 for entry in follow:entry['pages']=0
 for page in range(max(wanted,default=0)):
  for entry,limit in zip(follow,wanted):
   if left and page<limit:entry['pages']+=1;left-=1
 for row,entries in extra.items():
  entries[:]=[entry for entry in entries if entry['pages']]
  for entry in entries:
   price=unpack_url(entry['url'])['filters']['trade_filters']['filters']['price']
   coin=price['option']
   accepted[row][coin]=max(accepted[row].get(coin,0),price['max'])
 key=secrets.token_hex(16)
 wire='WFSEARCH:'+json.dumps(dict(key=key,league=league,urls=urls,pages=pages,extra=extra),separators=(',',':'))
 if not urls or len(wire.encode())>100000:raise ValueError('size')
 b['pending']=dict(key=key,league=league,requested=picked,context=context(d),accepted=accepted)
 return dict(wire=wire,chosen=list(picked.values()),missing=missing,measured=bool(measured),
             passes=len(urls)+sum(map(len,extra.values())),maxOffers=10*(150-left))

def collect(b,d):
 ensure_current(b,d)
 sent=b.get('pending')
 if not sent or sent['context']!=context(d):raise ValueError('mismatch')
 text=d['packet'].strip()
 if len(text)>9000000:raise ValueError('size')
 if not text.startswith('WFPICKS:'):raise ValueError('packet')
 try:blob=json.loads(text[8:])
 except ValueError:raise ValueError('packet')
 if not isinstance(blob,dict) or blob.get('key')!=sent['key'] or blob.get('league')!=sent['league']:raise ValueError('mismatch')
 offers=blob.get('items')
 if not isinstance(offers,list) or not 1<=len(offers)<=1800:raise ValueError('packet')
 data=[];seen=set();skips=Counter()
 for v in offers:
  try:
   target=sent['requested'].get(v['slot'])
   if not target:raise ValueError('slot')
   slot=target['slot'];coin=p.ALIASES.get(v['coin'])
   price=p.number(v['price'])
   if not price or price>sent['accepted'][v['slot']].get(coin,0):raise ValueError('currency')
   if not isinstance(v['raw'],str):raise ValueError('item')
   gold=v.get('gold')
   if not str(gold).isdigit():gold=None
   x=p.offer(v['raw'],slot,price,coin,gold,b)
   seller=str(v.get('seller') or '').strip()[:120]
   uid=hashlib.sha256((seller+'\n'+x['raw']).encode()).hexdigest()
   if (uid,slot) in seen:continue
   seen.add((uid,slot))
   tf=dict(price=dict(option=coin,min=price,max=price))
   if seller:tf['account']=dict(input=seller)
   if x['gold'] is not None:tf['fee']=dict(min=x['gold'],max=x['gold'])
   q=dict(status=dict(option='securable'),type=x['base'],stats=[dict(type='and',filters=[])],filters=dict(trade_filters=dict(filters=tf)))
   data.append(dict(x,sourceKey=uid,seller=seller,league=sent['league'],status='active',link=p.trade_link(sent['league'],q)))
  except (KeyError,TypeError,ValueError,AttributeError) as e:
   skips[str(e) if str(e) in ('level','slot','mods','currency','amount') else 'item']+=1
 old=d['rows']
 refresh={(x['slot'],x['coin']) for x in data}
 keep=[v for v in old if not (d.get('replace',True) and v.get('sourceKey') and v['status']=='active' and v.get('league')==sent['league'] and (v['slot'],v['coin']) in refresh)]
 banned={v.get('sourceKey') for v in keep if v['status']!='active'}
 existing={(v.get('sourceKey'),v['slot']) for v in keep}
 fresh=[v for v in data if v['sourceKey'] not in banned and (v['sourceKey'],v['slot']) not in existing]
 if len(keep)+len(fresh)>1800:raise ValueError('size')
 return dict(rows=keep+fresh if fresh else old,added=len(fresh),skips=skips,
             missing=[x['slot'] for x in sent['requested'].values() if not any(v['slot']==x['slot'] for v in data)])
