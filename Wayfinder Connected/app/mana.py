"""Selected skill only. Do not assume any kills, flasks, or additional targets."""
import math


TARGETS={'15':15,'30':30,'steady':math.inf}

def mode(d):
    value=d.get('manaMode','off')
    if value not in ('off','prefer',*TARGETS):raise ValueError('Choose a mana sustain setting.')
    return value

def profile(a):
    cost=a.get('ManaCost',0)
    spend=a.get('ManaPerSecondCost')
    pool=a.get('ManaUnreserved',a.get('Mana',0))
    regen=a.get('NetManaRegen',a.get('ManaRegenRecovery',a.get('ManaRegen',0)))
    hit=a.get('ManaLeechGainRate',a.get('ManaLeechRateTotal',0)+a.get('ManaOnHitRate',0))
    known=spend is not None or (cost==0 and a.get('Speed',0)>0)
    drain=(spend or 0)-regen-hit
    usable=pool>=cost
    # Continuous estimate from full mana, ignoring startup/ramp and discrete attack timing.
    seconds=0 if not usable else pool/drain if drain>0 and known else None
    return dict(known=known,usable=usable,pool=pool,regen=regen,hit=hit,spend=spend or 0,
                net=-drain,seconds=seconds,kill=a.get('ManaOnKill',0))

def margin(a,setting):
    m=a['sustain']
    if not m['known'] or not m['usable']:return -1e4
    return m['net']+m['pool']/TARGETS[setting]

def issue(a,setting):
    if setting=='off':return ''
    m=a['sustain']
    if not m['usable']:return 'Insufficient mana for one use'
    if setting not in TARGETS:return ''
    if not m['known']:return 'Mana cost per second unavailable'
    if margin(a,setting)<-1e-8:
        return 'Mana drains while attacking' if setting=='steady' else 'Mana lasts under '+setting+' seconds'
    return ''

def score(a,ref,setting):
    if setting=='off':return 0
    def value(m):
        # Reward both recovery and time on target. Cap both once the skill is sustainable.
        if not m['known']:return 0
        if not m['usable']:return -1
        if m['net']>=0:return 1
        coverage=max(0,1+m['net']/max(1,m['spend']))
        return .55*coverage+.45*min(1,m['seconds']/30)
    return 45*(value(a['sustain'])-value(ref['sustain']))

