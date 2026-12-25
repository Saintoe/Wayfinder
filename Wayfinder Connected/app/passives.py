"""Plan ordinary shared +5 travel nodes on copies of the saved PoB spec."""
import copy, json, math, os, re
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET

ATTR=('Str','Dex','Int')
FULL=dict(zip(ATTR,('Strength','Dexterity','Intelligence')))

def spec(doc):
    tree=doc.find('Tree')
    return tree.findall('Spec')[int(tree.get('activeSpec','1'))-1]

def ids(node,key='nodes'):
    return set(map(int,re.findall(r'\d+',node.get(key,'')))) if node is not None else set()

@lru_cache(maxsize=4)
def graph(version):
    if not re.fullmatch(r'\d+_\d+',version):return {},{},set(),{}
    root=Path(os.environ['POE2_POB'])
    data=json.loads((root/'TreeData'/version/'tree.json').read_text(encoding='utf-8-sig'))
    nodes={int(i):v for i,v in data['nodes'].items() if i.isdigit() and isinstance(v,dict)}
    edges=defaultdict(set)
    normal=set()
    for i,n in nodes.items():
        for e in n.get('connections',[]):
            j=e['id']
            if j in nodes:
                edges[i].add(j);edges[j].add(i)
        if not n.get('isAttribute') or n.get('ascendancyName'):continue
        opts={o.get('name'):o.get('stats') for o in n.get('options',[]) if not o.get('unlockedBy')}
        if all(opts.get(k)==['+5 to '+k] for k in FULL.values()):normal.add(i)
    return nodes,edges,normal,dict(groups=data.get('groups',[]),constants=data.get('constants',{}))

def diagram(nodes,edges,layout,allocated,assigned,paths):
    """Use the installed tree's coordinates and directed orbit arcs for the saved spec."""
    if not paths:return {}
    visible=set(allocated)|set(paths)
    for _ in range(3):
        visible.update({j for i in visible for j in edges[i]})
    groups=layout['groups']
    constants=layout['constants']
    radii=constants.get('orbitRadii',[])
    angles=constants.get('orbitAnglesByOrbit',[])
    attrs={i:FULL[k] for k,items in assigned.items() for i in items}
    coords={}
    for i in sorted(visible):
        n=nodes.get(i,{})
        if n.get('ascendancyName') or not n.get('group') or n.get('stringId','').startswith('QuestFlagReward'):continue
        try:
            group=groups[n['group']-1]
            if i not in group['nodes']:continue
            radius=radii[n['orbit']]
            angle=angles[n['orbit']][n['orbitIndex']]
            x=round(group['x']+radius*math.sin(angle),2)
            y=round(group['y']-radius*math.cos(angle),2)
        except (TypeError,KeyError,ValueError,IndexError):continue
        coords[i]=dict(id=i,x=x,y=y,name=attrs.get(i,n.get('name','Passive')),
            active=i in allocated,major=bool(n.get('isNotable') or n.get('isKeystone') or n.get('isJewelSocket')))
    links=[]
    for i,a in coords.items():
        n=nodes[i]
        for e in n.get('connections',[]):
            j=e['id']
            if j not in coords or j==i:continue
            orbit=e.get('orbit',0)
            arc=radii[abs(orbit)]*(-1 if orbit<0 else 1) if abs(orbit)<len(radii) else 0
            if not orbit and n['group']==nodes[j]['group'] and n['orbit']==nodes[j]['orbit']:
                group=groups[n['group']-1]
                b=coords[j]
                cross=(a['x']-group['x'])*(b['y']-group['y'])-(a['y']-group['y'])*(b['x']-group['x'])
                arc=radii[n['orbit']]*(1 if cross<0 else -1)
            links.append([i,j,arc])
    return dict(nodes=list(coords.values()),links=links,paths=paths)

def inspect(doc,with_map=False):
    empty=dict(nodes={k:[] for k in ATTR},free=[],locations={})
    try:
        s=spec(doc)
        nodes,edges,normal,layout=graph(s.get('treeVersion',''))
    except (OSError,AttributeError,IndexError,TypeError,ValueError,KeyError):
        return empty
    allocated=ids(s)
    shared=allocated.copy()
    for group in s:
        if re.fullmatch(r'WeaponSet\d+',group.tag):shared-=ids(group)
    shared-={int(x.get('nodeId')) for x in s.findall('Overrides/VariantOverride') if x.get('nodeId','').isdigit()}
    override=s.find('Overrides/AttributeOverride')
    assigned={k:sorted(ids(override,k.lower()+'Nodes') & normal & shared) for k in ATTR}
    adjacent={i for i in normal-allocated if edges[i]&shared}
    paths={}
    def location(i):
        queue=deque([(i,[i])]);seen={i}
        while queue:
            j,path=queue.popleft()
            n=nodes.get(j,{})
            if n.get('isNotable') or n.get('isKeystone'):
                paths[i]=path[::-1]
                return n['name']+' → '+' → '.join(
                    (nodes.get(v,{}).get('name','Node')+' #'+str(v)) for v in path[-2::-1])
            for v in sorted((edges[j]&shared)-seen):
                seen.add(v);queue.append((v,path+[v]))
        paths[i]=sorted(edges[i]&shared)[:1]+[i]
        return 'Attribute #'+str(i)
    locations={i:location(i) for i in adjacent.union(*assigned.values())}
    result=dict(nodes=assigned,free=sorted(adjacent),locations=locations)
    if with_map:result['map']=diagram(nodes,edges,layout,allocated,assigned,paths)
    return result

def capacity(tree,d):
    swaps=min(12,max(0,int(d.get('treeSwaps') or 0)))
    points=min(10,len(tree['free']),max(0,int(d.get('treePoints') or 0)))
    return swaps,points

def extra(tree,d,k):
    swaps,points=capacity(tree,d)
    return 5*(points+min(swaps,sum(len(tree['nodes'][a]) for a in ATTR if a!=k)))

def need(stats,items):
    return {k:max([stats.get('Req'+k,0)]+[x['req'].get(k.lower(),0) for x in items.values()]) for k in ATTR}

def plan(tree,d,stats,required):
    swaps,points=capacity(tree,d)
    amounts={k:math.ceil((required[k]-stats[k])/5) for k in ATTR}
    targets=[k for k in ATTR for _ in range(max(0,amounts[k]))]
    sources={k:list(tree['nodes'][k][:max(0,-amounts[k])]) for k in ATTR}
    if len(targets)>points+min(swaps,sum(map(len,sources.values()))):return None
    changes=[]
    for k in targets:
        if points:
            node=tree['free'][len(changes)];points-=1
            src=None
        else:
            src=max((a for a in ATTR if sources[a]),key=lambda a:(stats[a]-required[a]-5*sum(c['src']==a for c in changes),a))
            node=sources[src].pop(0)
        changes.append(dict(node=node,src=src,dst=k,route=tree['locations'][node]))
    return changes

def apply(doc,changes):
    if not changes:return doc
    result=copy.deepcopy(doc)
    s=spec(result)
    override=s.find('Overrides')
    if override is None:override=ET.SubElement(s,'Overrides')
    attr=override.find('AttributeOverride')
    if attr is None:attr=ET.SubElement(override,'AttributeOverride')
    def write(node,key,values):
        node.set(key,','.join(map(str,sorted(values))))
    for step in changes:
        i=step['node']
        if step['src']:
            key=step['src'].lower()+'Nodes'
            write(attr,key,ids(attr,key)-{i})
        else:
            write(s,'nodes',ids(s)|{i})
        key=step['dst'].lower()+'Nodes'
        write(attr,key,ids(attr,key)|{i})
    return result

def equip_order(doc,items,changes,reference):
    """Put attribute sources on first. Test demanding slots without their own bonuses."""
    import planner as p
    new={s:x for s,x in items.items() if not x['paid'] and s in p.CATS}
    if not changes and not any(x['req'].get(k.lower(),0)>reference[k] for x in new.values() for k in ATTR):
        return []
    base=apply(doc,changes)
    worn={s:x for s,x in items.items() if s not in new}
    order=[]
    for slot in list(new):
        if not any(new[slot]['req'].get(k.lower()) for k in ATTR):
            order.append(slot);worn[slot]=new.pop(slot)
    while new:
        for slot,x in new.items():
            stats=p.calc(p.put(base,{**worn,slot:None}))
            if all(stats[k]>=x['req'].get(k.lower(),0) for k in ATTR):
                order.append(slot);worn[slot]=new.pop(slot)
                break
        else:return None
    return order


def variations(tree,d,stats,required,changes):
    """One extra shared travel change. Equivalent +5 nodes need only one trial."""
    swaps,points=capacity(tree,d)
    used={c['node'] for c in changes}
    swaps-=sum(bool(c['src']) for c in changes)
    points-=sum(not c['src'] for c in changes)
    for src in (None,*ATTR):
        if src:
            if swaps<=0 or stats[src]-5<required[src]:continue
            pool=tree['nodes'][src]
        elif points>0:pool=tree['free']
        else:continue
        node=next((i for i in pool if i not in used),None)
        if node is None:continue
        for dst in ATTR:
            if dst!=src:
                yield dict(node=node,src=src,dst=dst,route=tree['locations'][node],optional=True)
