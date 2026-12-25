"""Build-aware candidate selection. PoB, not the trade weights, decides the result."""
import math

FAMILIES = {
    'One Hand Mace':'weapon.onemace', 'Two Hand Mace':'weapon.twomace',
    'One Hand Sword':'weapon.onesword','Two Hand Sword':'weapon.twosword',
    'One Hand Axe':'weapon.oneaxe','Two Hand Axe':'weapon.twoaxe',
    'Wand':'weapon.wand','Staff':'weapon.staff','Quarterstaff':'weapon.warstaff',
    'Bow':'weapon.bow','Crossbow':'weapon.crossbow','Spear':'weapon.spear',
    'Quiver':'armour.quiver','Focus':'armour.focus','Shield':'armour.shield',
    'Buckler':'armour.buckler','Dagger':'weapon.dagger','Sceptre':'weapon.sceptre',
    'Talisman':'weapon.talisman','Flail':'weapon.flail',
}
# IDs from PoB Data/TradeSiteStats.lua. Use preferences, never mandatory affixes.
IDS = {k:'explicit.stat_'+str(v) for k,v in dict(
    meleeLevel=9187492,lightLevel=1147690586,attackLevel=3035140377,spellLevel=124131830,
    minionLevel=2162097452,allLevel=4283407333,projLevel=1202301673,ias=681332047,
    cast=2891184298,light=2231156303,spell=2974417149,minion=1589917703,
    ele=387439868,phys=3032590688,projectile=1839076647,regen=789117908).items()}
WEIGHTS = {
    'impact':dict(meleeLevel=60,lightLevel=60,attackLevel=50,ias=3,light=1,ele=1),
    'attack':dict(meleeLevel=28,attackLevel=30,ias=4,phys=2,ele=1),
    'projectile':dict(projLevel=34,attackLevel=24,ias=4,phys=2,ele=1,projectile=1),
    'spell':dict(spellLevel=55,cast=3,spell=1),
    'minion':dict(minionLevel=65,minion=1.5),
    'generic':{}
}
def detect(info,key):
    skill=info.get('skills',{}).get(key,{})
    tags=skill.get('tags') or []
    if skill.get('part')=='Thunderous Impact':return 'impact'
    if 'Minion' in tags:return 'minion'
    if 'Spell' in tags:return 'spell'
    if 'Attack' in tags:return 'projectile' if 'Projectile' in tags else 'attack'
    return 'generic'

def profile(info,d):
    name=d.get('profile','generic')
    if name=='auto':
        selected=d.get('damage') or []
        main=d.get('primary')
        key=main if main in selected or not selected else selected[0]
        name=detect(info,key)
    return name if name in WEIGHTS else 'generic'

def trade_weights(info,d,slot):
    name=profile(info,d)
    offense=slot.startswith(('Weapon','Ring','Jewel')) or slot in ('Gloves','Amulet')
    trade={}
    if offense and d.get('profile')=='auto' and d.get('damage'):
        for key,fraction in weights(d,d['damage']).items():
            skill=info['skills'].get(key,{})
            for stat,value in WEIGHTS[detect(info,key)].items():
                if stat=='phys' and 'NonWeaponAttack' in skill.get('tags',[]):continue
                trade[stat]=trade.get(stat,0)+fraction*value
        trade={k:round(v,3) for k,v in trade.items() if round(v,3)>0}
    elif offense and name!='generic':
        trade.update(WEIGHTS[name])
    if offense and trade:
        if slot=='Amulet':trade['allLevel']=48
        if slot.startswith('Weapon') and name=='impact' and slot=='Weapon 2':
            trade['lightLevel']=90
        if d.get('manaMode')!='off' and slot.startswith(('Ring','Amulet','Jewel')):
            trade['regen']=.6
    if not slot.startswith(('Weapon','Jewel')):
        trade.update(res=.85,chaos=1.2,life=.05 if d.get('goal')=='EnergyShield' else .7)
        if slot=='Boots':trade['speed']=2
        stats=info.get('stats',{})
        for k in ('str','dex','int'):
            if stats.get(k.title(),0)-stats.get('Req'+k.title(),0)<8:trade[k]=.8
        for el in ('Fire','Cold','Lightning'):
            if stats.get(el+'ResistTotal',75)<int(d.get('elements',75)):trade[el.lower()]=1.4
    return trade

def weights(d,selected):
    vals={}
    for k in selected:
        raw=(d.get('weights') or {}).get(k,1)
        try:n=float(1 if raw=='' else raw)
        except (TypeError,ValueError):raise ValueError('skills')
        if not math.isfinite(n) or not 0<n<=100:raise ValueError('skills')
        vals[k]=n
    return {k:n/sum(vals.values()) for k,n in vals.items()}

def delta(before,after,weights):
    return sum(weights[k]*(after.get(k,0)/old-1) for k,old in before.items())

def guide_matches(x,target):
    return bool(target and (target.get('unique') or target.get('base')) and
                (not target.get('unique') or x['name'].split(',')[0].casefold()==target['unique'].casefold()) and
                (not target.get('base') or x['base'].casefold()==target['base'].casefold()))

def currency(slot,coins,default,d):
    # Each PoB row supports only one currency. Explore gaps on the next batch.
    counts={k:0 for k in coins}
    for row in d.get('rows',[]):
        if row.get('slot')==slot and row.get('status')=='active' and row.get('coin') in counts:
            counts[row['coin']]+=1
    return min(coins,key=lambda k:(counts[k],k!=default))
