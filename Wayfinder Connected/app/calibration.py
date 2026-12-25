"""Calibrate market weights on temporary copies of the actual saved build."""
import copy, math, re
import profiles

# IDs from PoB Data/TradeSiteStats.lua. Local weapon stats differ from global stats.
IDS={k:'explicit.stat_'+str(v) for k,v in dict(
    localSpeed=210067635,localPhys=1509134228,localCrit=518292764,
    localFlat=1940865751,localFire=709508406,localCold=1037193709,localLight=3336890334,
    globalFire=1573130764,globalCold=4067062424,globalLight=1754445556,
    coldHit=3291658075, fireHit=3962278098, chaosHit=736967255, elemental=3141070085,
    coldLevel=1078455967, fireLevel=599749213, chaosLevel=67169579,
    dot=967627487, critBonus=2694482655, flatShield=3489782002).items()}

GLOBAL={
 'meleeLevel':'+1 to Level of all Melee Skills','attackLevel':'+1 to Level of all Attack Skills',
 'projLevel':'+1 to Level of all Projectile Skills','spellLevel':'+1 to Level of all Spell Skills',
 'lightLevel':'+1 to Level of all Lightning Skills','fireLevel':'+1 to Level of all Fire Skills',
 'coldLevel':'+1 to Level of all Cold Skills','chaosLevel':'+1 to Level of all Chaos Skills',
 'allLevel':'+1 to Level of all Skills','minionLevel':'+1 to Level of all Minion Skills',
 'ias':'10% increased Attack Speed','cast':'10% increased Cast Speed',
 'minion':'Minions deal 20% increased Damage','spell':'20% increased Spell Damage',
 'ele':'20% increased Elemental Damage with Attacks','elemental':'20% increased Elemental Damage',
 'projectile':'20% increased Projectile Damage','dot':'20% increased Damage over Time',
 'light':'20% increased Lightning Damage','coldHit':'20% increased Cold Damage',
 'fireHit':'20% increased Fire Damage','chaosHit':'20% increased Chaos Damage',
 'critBonus':'+20% to Critical Damage Bonus','phys':'Adds 10 to 20 Physical Damage to Attacks',
 'globalFire':'Adds 10 to 20 Fire damage to Attacks','globalCold':'Adds 10 to 20 Cold damage to Attacks',
 'globalLight':'Adds 10 to 20 Lightning damage to Attacks',
 'life':'+50 to maximum Life','flatShield':'+50 to maximum Energy Shield',
 'str':'+10 to Strength','dex':'+10 to Dexterity','int':'+10 to Intelligence',
 'regen':'20% increased Mana Regeneration Rate','chaos':'+10% to Chaos Resistance',
 'res':'+10% to all Elemental Resistances'}
LOCAL={'localSpeed':'10% increased Attack Speed','localPhys':'20% increased Physical Damage',
       'localCrit':'+1% to Critical Hit Chance','localFlat':'Adds 10 to 20 Physical Damage',
       'localFire':'Adds 10 to 20 Fire Damage','localCold':'Adds 10 to 20 Cold Damage',
       'localLight':'Adds 10 to 20 Lightning Damage'}

# Even a defensive or resource stat can be offensive on a conversion or stacking build.
def register(group, **entries):
    for key,(stat,line) in entries.items():
        IDS[key]='explicit.stat_'+str(stat)
        group[key]=line

register(GLOBAL,
 accuracy=(803737631,'+100 to Accuracy Rating'), accuracyPct=(624954515,'20% increased Accuracy Rating'),
 attributes=(1379411836,'+10 to all Attributes'), mana=(1050105434,'+50 to maximum Mana'),
 manaPct=(2748665614,'10% increased maximum Mana'), evasion=(2144192055,'+100 to Evasion Rating'),
 armour=(809229260,'+100 to Armour'), lifePct=(983749596,'10% increased maximum Life'),
 esPct=(2482852589,'10% increased maximum Energy Shield'), evadePct=(2106365538,'10% increased Evasion Rating'),
 crit=(2375316951,'20% increased Critical Hit Chance'), spellCrit=(737908626,'20% increased Critical Hit Chance for Spells'),
 critPct=(3556824919,'20% increased Critical Damage Bonus'), damage=(2154246560,'20% increased Damage'),
 attack=(2843214518,'20% increased Attack Damage'), melee=(1002362373,'20% increased Melee Damage'),
 mace=(1181419800,'20% increased Damage with Maces'), globalPhys=(1310194496,'20% increased Global Physical Damage'),
 spellPhys=(2768835289,'20% increased Spell Physical Damage'), globalChaos=(674553446,'Adds 10 to 20 Chaos Damage to Attacks'),
 poison=(3954735777,'10% chance to Poison on Hit with Attacks'), rage=(1181501418,'+5 to Maximum Rage'),
 shock=(2527686725,'20% increased Magnitude of Shock you inflict'),
 pen=(2101383955,'Damage Penetrates 10% Elemental Resistances'),
 leechMana=(707457662,'Leech 2% of Physical Attack Damage as Mana'),
 manaHit=(820939409,'Gain 5 Mana per Enemy Hit with Attacks'),
 minionAccuracy=(1718147982,'20% increased Minion Accuracy Rating'),
 channel=(2733285506,'Channelling Skills deal 20% increased Damage'),
 empowered=(1569101201,'Empowered Attacks deal 20% increased Damage'),
 herald=(21071013,'Herald Skills deal 20% increased Damage'))
for element,level,extra,pen in [('Fire',591105508,3015669065,2653955271),
 ('Cold',2254480358,2505884597,3417711605),('Lightning',1545858329,3278136794,818778753),
 ('Chaos',4226189338,3398787959,None),('Physical',1600707273,4019237939,None)]:
    register(GLOBAL,**{'spell'+element+'Level':(level,f'+1 to Level of all {element} Spell Skills'),
                       'extra'+element:(extra,f'Gain 10% of Damage as Extra {element} Damage')})
    if pen:register(GLOBAL,**{'pen'+element:(pen,f'Damage Penetrates 10% {element} Resistance')})
GLOBAL.update(spirit='+20 to Spirit',bow='20% increased Damage with Bow Skills')
register(LOCAL,localAccuracy=(691932474,'+100 to Accuracy Rating'))

register(GLOBAL,
 strengthScale=(1791136590,'5% increased Weapon Damage per 10 Strength'),
 spiritScale=(2412053423,'5% increased Spell Damage per 10 Spirit'),
 block=(4147897060,'10% increased Block chance'), perMinion=(3399499561,'5% increased Damage per Minion'),
 unarmed=(2037855018,'20% increased Damage with Unarmed Attacks'),
 warcry=(1594812856,'20% increased Damage with Warcries'))
for kind,damage,speed in [('Bows',4188894176,3759735052),('Crossbows',427684353,1135928777),
 ('Spears',2696027455,1165163804),('Quarterstaves',4045894391,None),('Daggers',3586984690,None),
 ('Swords',83050999,None)]:
    register(GLOBAL,**{'damage'+kind:(damage,f'20% increased Damage with {kind}')})
    if speed:register(GLOBAL,**{'speed'+kind:(speed,f'10% increased Attack Speed with {kind}')})
register(LOCAL,localChaos=(2223678961,'Adds 10 to 20 Chaos damage'))
DEFENCE={}
register(DEFENCE,localArmour=(3484657501,'+100 to Armour'),localArmourPct=(1062208444,'20% increased Armour'),
 localEvasion=(53045048,'+100 to Evasion Rating'),localEvasionPct=(124859000,'20% increased Evasion Rating'),
 localShield=(4052037485,'+50 to maximum Energy Shield'),localBlock=(2481353198,'10% increased Block chance (Local)'))
ARMOUR=('Helmet','Body Armour','Gloves','Boots')

def label(k):
    line=GLOBAL.get(k,LOCAL.get(k,DEFENCE.get(k,'')))
    if line.startswith('Adds '):return line.replace('10 to 20 ','')
    return re.sub(r'\+?\d+%? ?', '',line).strip().removeprefix('to ')

def probe(doc,slot,line):
    import planner as p
    test=copy.deepcopy(doc)
    node=p.slot_nodes(test).get(slot)
    if node is None:return
    ident=node.get('itemId','0')
    if not ident.isdigit() or not int(ident):return
    item=test.find("Items/Item[@id='%s']"%ident)
    if item is None or not item.text:return
    item.text=item.text.rstrip()+'\n'+line+'\n'
    return test

def units(line):
    if line.startswith('Adds '):return 15
    return float(re.search(r'\d+(?:\.\d+)?',line)[0])

def measure(b,d):
    import planner as p
    if b.get('doc') is None or 'metric' not in d or d.get('bridgeMode','rank')!='rank':return {}
    info=b['info']
    primary=d['primary']
    selected=list(dict.fromkeys(d.get('damage',[])))
    metric=d['metric'];goal=d['goal'];mode=p.mana.mode(d)
    if goal not in p.GOALS or primary not in (*info['skills'],info['primary']):raise ValueError('skills')
    if any(k not in info['skills'] or not info['skills'][k].get(metric,0)>0 for k in selected):raise ValueError('skills')
    if not selected and goal in ('damage','weighted'):raise ValueError('skills')
    mana_key=d.get('manaSkill') or primary
    if mana_key not in (*info['skills'],info['primary']):raise ValueError('skills')
    factors=profiles.weights(d,selected)
    key=(primary,metric,goal,mode,mana_key,tuple(factors.items()),tuple(sorted(d.get('locked',[]))))
    if b.get('weightKey')==key:return b['weightData']
    doc=b['doc']
    def read(test):
        # Evaluate the actual selected skill parts and resource skill, without changing the save.
        out=p.calc(test,primary)
        if mode!='off' and mana_key!=primary and goal!='damage':
            out=dict(out,sustain=p.calc(test,mana_key)['sustain'])
        values={}
        for k in selected:
            a=p.calc(test,k)
            if a['skill']['name']!=info['skills'][k]['part'] or a['skill'].get('block'):raise ValueError('skills')
            values[k]=a.get(metric,0)
        return out,values
    base,before=read(doc)
    worn=info['equipment']
    anchor=next((s for s in ('Ring 1','Ring 2','Amulet','Belt','Helmet','Boots','Gloves','Body Armour','Weapon 1') if s in worn),None)
    probes=[(anchor,GLOBAL)]
    if 'Weapon 1' in worn:probes.append(('Weapon 1',LOCAL))
    for slot in (*ARMOUR,'Weapon 2'):
        if slot not in worn:continue
        if slot=='Weapon 2' and worn[slot].get('kind') not in ('Shield','Buckler','Focus'):continue
        probes.append((slot,DEFENCE))
    data={}
    for slot,group in probes:
        for stat,line in group.items():
            if group is DEFENCE and stat=='localBlock' and slot!='Weapon 2':continue
            test=probe(doc,slot,line.removesuffix(' (Local)'))
            if test is None:continue
            try:out,after=read(test)
            except ValueError:continue
            score=p.gain(out,base,goal,mode,profiles.delta(before,after,factors))
            if math.isfinite(score):data[(slot,stat) if group is DEFENCE else stat]=round(max(0,score)*100/units(line),3)
    b.update(weightKey=key,weightData=data)
    return data

def for_slot(info,d,slot,measured):
    prior=profiles.trade_weights(info,d,slot)
    if not measured:return prior
    weapon=slot=='Weapon 1' or (slot=='Weapon 2' and info['equipment'].get(slot,{}).get('kind') not in ('Quiver','Shield','Focus','Buckler'))
    offense=weapon or slot.startswith(('Ring','Jewel','Weapon')) or slot in ('Gloves','Amulet')
    stats={'str','dex','int','attributes','life','flatShield','regen','res','chaos','mana','spirit',
           'armour','evasion','accuracy','manaPct','evadePct','lifePct','esPct','rage','accuracyPct','block'}
    if offense:
        stats.update(GLOBAL)
        if weapon:
            stats.difference_update(('ias','phys','globalChaos','accuracy','globalLight','globalFire','globalCold'))
            stats.update(LOCAL)
    # Unusual scaling on niche armour and uniques can matter even when the
    # slot is normally defensive. Let the market match these if they exist.
    if not offense:
        stats.update(('meleeLevel','projLevel','minionLevel','attackLevel','spellLevel','crit','critBonus',
                      'damage','extraLightning','extraCold','extraFire','extraPhysical','extraChaos','pen',
                      'minion','cast','attack','spell','spiritScale','strengthScale','elemental','globalPhys'))
    if slot!='Amulet':stats.discard('allLevel')
    if slot in ('Boots','Helmet','Body Armour','Gloves'):stats.add('ias')
    if slot in ARMOUR or (slot=='Weapon 2' and not weapon):
        stats.update(DEFENCE)
        if slot in ARMOUR:stats.difference_update(('armour','evasion','flatShield','evadePct'))
    values={k:measured.get((slot,k),measured.get(k,0)) for k in sorted(stats)}
    values={k:v for k,v in values.items() if v>0}
    # Retain useful recovery stats for unmet requirements without turning them into hard filters.
    extra={k:v for k,v in prior.items() if k in ('fire','cold','lightning','str','dex','int','speed')}
    if not values:
        if offense and d.get('goal')=='damage':
            return extra
        return prior
    scale=max(values.values())
    values={k:round(100*v/scale,3) for k,v in values.items() if 100*v/scale>=.001}
    for k,v in extra.items():values[k]=max(values.get(k,0),v)
    return dict(sorted(values.items(),key=lambda kv:-kv[1]))
