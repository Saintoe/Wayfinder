"""Local build picker and two clipboard messages. No marketplace client."""
from pathlib import Path
from collections import Counter
import os,json,secrets,hashlib,base64,gzip,math
import planner as p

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
 fields=['league','budget','locked','primary','damage','goal','ssf','bridgeCoin','scope','bridgeMode','bridgeCap','elements','chaos','minimums','treeSwaps','treePoints','manaMode']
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

def make_plan(b,d):
 ensure_current(b,d)
 league=d['league'].strip()
 if not league or any(x in league for x in '\r\n/?#\\'):raise ValueError('league')
 scope=d.get('scope','all')
 slots=[x for x in p.searches(b,d) if scope in ('all',x['slot']) or (scope=='gear' and x['slot'] in p.CATS) or (scope=='extras' and x['slot'] not in p.CATS)]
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
 urls={};picked={};i=0
 for item in slots:
  slot=item['slot'];row=sockets.get(slot,slot)
  if slot.startswith('Jewel ') and row==slot:missing.append(slot);continue
  if mode!='auto':coin=mode
  elif slot in priority[:premium]:coin='divine'
  else:coin=normal[i%len(normal)];i+=1
  link=next(v for v in item['links'] if v['coin']==coin)
  q=unpack_url(link['url'])
  price=q['filters']['trade_filters']['filters']['price']
  if d.get('bridgeCap')=='full' or len(slots)==1:
   full=p.number(d['budget'].get(coin,0))
   if coin=='exalted':full+=p.number(d['budget'].get('divine',0))*p.number(d['budget'].get('rate',0))
   price['max']=min(full,100000000)
  if d['budget'].get('gold') not in ('',None):
   q['filters']['trade_filters']['filters']['fee']={'max':p.number(d['budget']['gold'])}
  # PoB sorts its first page by a weight group when present. Never require
  # attack-specific modifiers for spell, minion or other builds.
  if d.get('bridgeMode','rank')=='rank' and not q.get('name') and slot in p.CATS:
   if not slot.startswith('Weapon'):
    weights={'res':.85,'chaos':1.2,'life':.05 if d['goal']=='EnergyShield' else .7}
    if slot=='Boots':weights['speed']=2
    for k in ('str','dex','int'):
     stats=b['info']['stats']
     if stats.get(k.title(),0)-stats.get('Req'+k.title(),0)<8:weights[k]=.8
    q['stats'].insert(0,dict(type='weight',filters=[dict(id=p.STATS[k],value=dict(weight=v)) for k,v in weights.items()]))
   else:
    # For a weapon, avoid the cheapest low-level price band when possible.
    if price['max']>=4:price['min']=max(1,price['max']//3)
  token=p.trade_link(league,q).rsplit('/',1)[1]
  urls[row]='https://www.pathofexile.com/trade2/search/poe2/'+league+'/'+token+'='*(-len(token)%4)
  picked[row]=dict(slot=slot,coin=coin,cap=price['max'],target=item['target'])
 key=secrets.token_hex(16)
 wire='WFSEARCH:'+json.dumps(dict(key=key,league=league,urls=urls),separators=(',',':'))
 if not urls or len(wire.encode())>100000:raise ValueError('size')
 b['pending']=dict(key=key,league=league,requested=picked,context=context(d))
 return dict(wire=wire,chosen=list(picked.values()),missing=missing)

def collect(b,d):
 ensure_current(b,d)
 sent=b.get('pending')
 if not sent or sent['context']!=context(d):raise ValueError('mismatch')
 text=d['packet'].strip()
 if len(text)>3000000:raise ValueError('size')
 if not text.startswith('WFPICKS:'):raise ValueError('packet')
 try:blob=json.loads(text[8:])
 except ValueError:raise ValueError('packet')
 if not isinstance(blob,dict) or blob.get('key')!=sent['key'] or blob.get('league')!=sent['league']:raise ValueError('mismatch')
 offers=blob.get('items')
 if not isinstance(offers,list) or not 1<=len(offers)<=1000:raise ValueError('packet')
 data=[];seen=set();skips=Counter()
 for v in offers:
  try:
   target=sent['requested'].get(v['slot'])
   if not target:raise ValueError('slot')
   slot=target['slot'];coin=p.ALIASES.get(v['coin'])
   price=p.number(v['price'])
   if not price or coin!=target['coin'] or price>target['cap']:raise ValueError('currency')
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
 if len(keep)+len(fresh)>440:raise ValueError('size')
 return dict(rows=keep+fresh if fresh else old,added=len(fresh),skips=skips,
             missing=[x['slot'] for x in sent['requested'].values() if not any(v['slot']==x['slot'] for v in data)])
