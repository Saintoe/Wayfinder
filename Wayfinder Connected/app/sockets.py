"""Budgeted resistance repairs using PoB's rune editor, on empty armour sockets only."""
import copy,json,re
from functools import lru_cache
import xml.etree.ElementTree as ET

RUNES={'Fire':'Desert Rune','Cold':'Glacial Rune','Lightning':'Storm Rune'}
ARMOUR=('Body Armour','Helmet','Gloves','Boots')

@lru_cache(maxsize=256)
def options(raw):
    import planner as p
    if re.search(r'(?im)^(Mirrored|Corrupted|Sanctified|Unmodifiable|Unidentified)\s*$',raw):return
    if not re.search(r'(?m)^Sockets: S(?: S)*\s*$',raw):return
    if '{rune}' in raw and 'Rune: ' not in raw:return
    info=p.call('sockets',json.dumps(dict(raw=raw)))
    if not info['names'] or all(x!='None' for x in info['names']):return
    return info

@lru_cache(maxsize=512)
def rebuild(raw,names):
    import planner as p
    return p.call('sockets',json.dumps(dict(raw=raw,names=names)))['raw']

def replay(doc,steps):
    import planner as p
    result=copy.deepcopy(doc)
    items=result.find('Items')
    new=max(int(n.get('id')) for n in items.findall('Item'))
    for slot in dict.fromkeys(x['slot'] for x in steps):
        node=p.slot_nodes(result)[slot]
        raw=items.find("Item[@id='%s']"%node.get('itemId')).text.strip()
        names=list(options(raw)['names'])
        for x in steps:
            if x['slot']!=slot:continue
            n=x['socket']-1
            if names[n]!='None':raise ValueError('socket')
            names[n]=x['name']
        new+=1
        entry=ET.Element('Item',id=str(new))
        entry.text='\n'+rebuild(raw,tuple(names))+'\n'
        items.insert(0,entry)
        node.set('itemId',str(new))
    return result

def repair(doc,d,stats,level):
    import planner as p
    prices=d.get('runes',{})
    gaps={k:int(d['elements'])-stats.get(k+'ResistTotal',0) for k in RUNES}
    steps=[]
    if not prices or max(gaps.values())<=0:return steps
    slots=p.slot_nodes(doc)
    for slot in ARMOUR:
        if slot in d['locked'] or slot not in slots:continue
        it=doc.find("Items/Item[@id='%s']"%slots[slot].get('itemId'))
        if it is None:continue
        info=options(it.text.strip())
        if not info:continue
        for i,name in enumerate(info['names'],1):
            if name!='None':continue
            choices=[]
            for el,k in RUNES.items():
                if gaps[el]<=0 or prices.get(el) in (None,''):continue
                price=p.number(prices[el])
                opt=info['options'].get(k)
                if not opt or opt.get('bound') or opt.get('limit') or (opt.get('level') or 0)>level:continue
                value=re.search(r'\+(\d+)% to '+el+' Resistance',opt['lines'][0])
                if value:choices.append((gaps[el],-price,el,int(value[1])))
            if not choices:continue
            _,negative,el,amount=max(choices)
            gaps[el]-=amount
            steps.append(dict(slot=slot,socket=i,name=RUNES[el],price=-negative))
    return steps
