'use strict';
let candidateSlot='',candidateSort='damage',candidatePage=0;
const families=()=>[
 [T('Weapons','武器'),/^Weapon/],[T('Armour','防具'),/^(Helmet|Body Armour|Boots|Gloves)$/],
 [T('Jewellery & belt','饰品与腰带'),/^(Ring|Belt|Amulet)/],[T('Flasks','药剂'),/^Flask/],
 [T('Charms','护符'),/^Charm/],[T('Jewels','珠宝'),/^Jewel/]
];
function unlocked(){return b.slots.filter(k=>!s.locked.includes(k)&&!s.rows.some(x=>x.slot===k&&x.status==='owned'))}
function inScope(k){
 const gear=!/^(Flask|Charm|Jewel)/.test(k);
 return s.scope==='custom'?s.picked.includes(k):s.scope==='gear'?gear:s.scope==='extras'?!gear:s.scope==='all'||k===s.scope
}
function scopePicker(){
 const available=unlocked(),chosen=available.filter(inScope);
 const options=[['all',T('All unlocked','全部未锁定部位')],['custom',T('Choose individual slots','自选部位')],['gear',T('Main equipment','主要装备')],['extras',T('Flasks, charms & jewels','药剂、护符及珠宝')],...available];
 return '<section class="stack"><div class="row"><h2>'+T('What do you want to upgrade?','想升级哪些部位？')+'</h2><b>'+chosen.length+' / '+available.length+'</b></div>'+
 select('scope',T('Search slots','搜索范围'),s.scope,options)+
 '<div class="line">'+families().map(([n,re],i)=>available.some(k=>re.test(k))?button('family',n,'',i):'').join('')+
 button('pickSlots',T('Customize','自选组合'))+'</div>'+
 (s.scope==='custom'?'<div class="line tags">'+available.map(k=>check('picked:'+k,label(k),inScope(k))).join('')+'</div>':'')+
 (chosen.length?'<small>'+T('New searches split the budget across these slots. Locks and owned purchases stay in place.','新搜索仅在所选部位间分配预算，保留锁定和已购物品。')+'</small>':'<b class="bad">'+T('Select at least one unlocked slot. Check locks in Goals.','请至少选择一个未锁定部位。可在目标页检查锁定。')+'</b>')+
 check('onlyScope',T('Compare only these slots. Keep other offers for later.','仅比较所选部位，保留其他报价。'),s.onlyScope)+
 (!s.onlyScope?'<small>'+T('Compare can also use earlier offers from other slots.','比较时也会使用其他部位之前的报价。')+'</small>':'')+'</section>'
}
function chooseFamily(i){
 s.picked=unlocked().filter(i===''?inScope:k=>families()[Number(i)][1].test(k));s.scope='custom';
 invalidateTransfer();searchList=plan=null;save();render()
}
function metricOptions(){
 const all=[['TotalDPS',T('Hit DPS','击中 DPS')],['CombinedDPS',T('Combined DPS','综合 DPS')],['AverageDamage',T('Average hit','平均击中伤害')],['TotalDotDPS',T('Damage over time DPS','持续伤害 DPS')],['MinionDPS',T('Minion combined DPS','召唤物综合 DPS')]];
 return all.filter(([k])=>k===s.metric||Object.values(b.skills).some(v=>v[k]>0))
}
function buildCheck(){
 const rows=[],missing=s.damage.filter(k=>!(b.skills[k]?.[s.metric]>0));
 const grants=(b.grants||[]).filter(k=>unlocked().includes(k));
 if(grants.length)rows.push(T('Equipment grants enabled skills. Check before replacing','装备提供已启用的技能，请先检查')+' · '+esc(grants.map(label).join(', '))+' '+button('protect',T('Lock these slots','锁定这些部位')));
 if(b.skills[s.primary]?.ws>1)rows.push(T('Weapon swaps need a primary skill from weapon set 1. Otherwise lock both weapons.','更换武器需使用第 1 武器组的主技能，否则请锁定双手武器。'));
 if(missing.length)rows.push(T('No positive value for this metric','此指标没有正数值')+' · '+esc(missing.map(skill).join(', '))+'<br>'+T('Change the metric or uncheck these skills.','切换指标或取消勾选这些技能。'));
 if(!s.damage.length&&(s.strict||['damage','weighted'].includes(s.goal)))rows.push(T('Select a damage skill, or use Survival and clear the strict damage requirement.','请选择输出技能，或改用生存并关闭强制伤害提升。'));
 if(s.manaMode!=='off'&&(!b.stats.sustain?.known||!b.stats.sustain.spend))rows.push(T('No measurable mana spend. For a triggered skill choose the attack or spell that pays its cost.','未测到魔力消耗。触发技能请另选实际耗蓝的攻击或法术。'));
 return (rows.length?'<div class="tile stack">'+rows.map(v=>'<div>'+v+'</div>').join('')+'</div>':'')+
 fold(T('Which settings fit my build?','不同构筑怎么设置？'),
 '<p>'+T('Hits, spells and minions · Choose a metric with a positive value in PoB. For damage over time, check the DoT or combined value. Minion DPS uses PoB’s selected minion output without multiplying the army size.','击中、法术和召唤物 · 请选择 PoB 有正数的指标。持续伤害可选持续或综合 DPS。召唤物使用 PoB 所选召唤物的数值，不额外乘以数量。')+'</p>'+
 '<p>'+T('Several skills · Weighted damage compares relative gains. A weaker secondary skill is allowed unless you also require every skill to improve. Use the mana selector for a trigger or movement skill.','多个技能 · 加权伤害比较相对提升，允许副技能下降，除非要求每项均提升。触发与位移技能可单独用于测算魔力。')+'</p>'+
 '<p>'+T('Defenses · Choose your priority and minimum stats. Lock required uniques and set the correct league. PoB uses the conditions saved in your build. Check charges, buffs and enemy settings there.','防御 · 设置优先级和最低属性。锁定核心暗金并填写正确赛季。计算使用存档配置，请在 PoB 核实球、增益和敌人设置。')+'</p>')
}
function signedChange(v){
 return v==null?'—':(v>0?'+':'')+v.toFixed(1)+'%'
}
function previewCard(x,i){
 const m=plan?.candidates?.[i],amount=money({[x.coin]:x.price});
 const pin=plan?.pin===i;
 const gaps=m?Object.entries(m.gaps).map(([k,v])=>label(k)+' +'+num(v)+(k.includes('Resist')?'%':'')).join(' · '):'';
 const statline=m?'<div class="line">'+(m.change!=null?'<b>'+T('Damage','伤害')+' '+signedChange(m.change)+'</b>':'')+
 '<span>'+label('TotalEHP')+' '+num(plan.baseline.TotalEHP)+' → '+num(m.ehp)+'</span><span>'+T('Mana','魔力')+' '+manaTime({sustain:m.mana})+'</span></div>'+
 (gaps?'<small class="bad">'+T('Still needed','仍需')+' · '+esc(gaps)+'</small>':'')+
 (m.risky?'<small class="bad">'+T('PoB warning or mismatch. Treat these figures as provisional.','PoB 有警告或不匹配，数值仅供参考。')+'</small>':'')+
 (Object.keys(m.after).length?'<small>'+Object.keys(m.after).map(k=>esc(skill(k))+' '+num(plan.before[k])+' → '+num(m.after[k])).join(' · ')+'</small>':''):
 '<small>'+esc(candidateReason(x))+'</small>';
 return '<article class="tile stack"><div class="row"><b>'+esc(label(x.slot)+' · '+itemTitle(x))+'</b><span>'+esc(amount)+(x.price?' · '+num(x.gold)+' '+label('gold'):'')+'</span></div>'+
 statline+'<div class="line">'+(m&&!pin?button('pin',T('Build around this','围绕此物品配装'),'',i):'')+
 (pin?button('compare',T('Remove requirement','取消指定')):'')+
 (!s.ssf?button('similar',T('Search this base','搜索此基底'),'',i):'')+
 button('inspect',T('Review slot','查看部位'),'',x.slot)+'</div>'+
 fold(T('Details, trade & status','详情、交易与状态'),entry(i,true))+'</article>'
}
function candidateReason(x){
 if(x.league&&x.league!==s.league)return error('stale');
 if(!unlocked().includes(x.slot))return error('locked');
 if(s.onlyScope&&!inScope(x.slot))return error('outside');
 if(x.price&&x.gold==null&&s.budget.gold!=null&&s.budget.gold!=='')return error('unknownFee');
 return T('Unmeasured. Check budget, slot rules, duplicate offers and PoB warnings.','未测算，请检查预算、部位条件、重复报价与 PoB 警告。')
}
function candidateList(){
 const rows=s.rows.map((x,i)=>[x,i]).filter(([x])=>x.status==='active');
 if(!rows.length)return '';
 const slots=b.slots.filter(k=>rows.some(([x])=>x.slot===k));
 if(!slots.includes(candidateSlot))candidateSlot='';
 const filtered=rows.filter(([x])=>!candidateSlot||x.slot===candidateSlot);
 const score=i=>{const m=plan?.candidates?.[i];return !m?-Infinity:candidateSort==='gaps'?-Object.keys(m.gaps).length:candidateSort==='ehp'?m.ehp:m.change??m.ehp};
 filtered.sort((a,c)=>score(c[1])-score(a[1])||a[1]-c[1]);
 const max=Math.ceil(filtered.length/8)-1;
 candidatePage=Math.min(max,Math.max(0,candidatePage));
 const nav=max>0?'<div class="line">'+(candidatePage?button('moreCandidates','←','',candidatePage-1):'')+(candidatePage+1)+' / '+(max+1)+(candidatePage<max?button('moreCandidates','→','',candidatePage+1):'')+'</div>':'';
 return '<section class="stack" id="candidates"><div class="row"><h2>'+T('Gear candidates','单件候选')+' · '+filtered.length+'</h2>'+nav+'</div>'+
 '<p>'+T('Each preview adds one item plus purchases marked Owned to your save. Changes are relative to the save, before passive and rune repairs. Only recommended plans have been checked as a set.','以角色存档为基准，预览已购物品加一件候选，未调整天赋和符文。仅推荐方案经过整套检查。')+'</p>'+
 grid(select('candidateSlot',T('Slot','部位'),candidateSlot,[['',T('All imported','全部导入')],...slots])+select('candidateSort',T('Sort by','排序方式'),candidateSort,[['damage',T('Weighted damage','加权伤害')],['ehp',label('TotalEHP')],['gaps',T('Fewest missing stats','属性缺口项最少')]]))+
 filtered.slice(8*candidatePage,8*candidatePage+8).map(([x,i])=>previewCard(x,i)).join('')+nav+'</section>'
}

function trialControls(){
 if(!plan)return '';
 const msgs=[];
 if(plan.pin!=null)msgs.push('<b>'+T('Required at listed price','按标价指定')+' · '+esc(itemTitle(s.rows[plan.pin]))+'</b> '+button('compare',T('Remove requirement','取消指定')));
 if(plan.variations)msgs.push(num(plan.variations)+T(' extra passive variations tested',' 次额外天赋调整已测试'));
 if(!msgs.length)return '';
 return '<section class="stack">'+msgs.join('<br>')+'</section>'
}
function tuning(){
 return check('tune',T('Also test one extra +5 node for damage or survival','额外尝试一个 +5 属性节点提升伤害或生存'),s.tune)+
 '<small>'+T('Tests up to 8 shortlisted sets within your node limits. No keystones or weapon-specific nodes. Refund costs are separate.','在天赋调整上限内尝试最多 8 套候选，不动基石与武器组专属节点。洗点费用另计。')+'</small>'
}
function recover(){
 const x=plan.excluded,actions=[];
 if(x.unknownFee)actions.push(T('Open an offer under Gear and enter the missing gold fee.','在装备页打开对应报价并填写缺少的金币手续费。'));
 if(x.mana)actions.push(T('Check the spending skill and mana time on candidates. Search rings for mana recovery.','核实耗蓝技能和候选续航，可在戒指上补充魔力回复。'));
 if(x.skill||x.support||x.spirit)actions.push(T('Protect items granting skills or Spirit and inspect both weapon sets in PoB.','锁定提供技能或精魂的装备，并检查两组武器。'));
 if(x.target)actions.push(T('Review the exact guide setting and required text in slot filters.','检查攻略严格匹配和部位必含词缀。'));
 if(x.outside||x.locked)actions.push(T('Check the slot selection, locks and purchases under Gear and Goals.','检查装备范围、锁定部位和已购状态。'));
 if(plan.sampled&&+s.limit<512)actions.push(button('deeper',T('Retest up to 512 sets','重试最多 512 套组合')));
 if(!s.tune&&(+s.treeSwaps||+s.treePoints)&&(x.ehp||x.dps||x.gain||x.weightedDps))actions.push(button('tuneRetry',T('Enable extra +5 tests and retry','开启额外 +5 测试并重试')));
 if(!s.ssf&&panelOK()&&report?.missing?.length)actions.push(report.missing.filter(k=>unlocked().includes(k)).map(k=>button('refreshSlot',T('Retry ','重新搜索 ')+label(k),'',k)).join(' '));
 return actions.map(v=>'<div>'+v+'</div>').join('')
}
function focusCandidates(){
 render();$('candidates')?.scrollIntoView({block:'start'})
}
function showFailure(code){
 notify(error(code));
 if(!b||!$('problem'))return;
 $('problem').innerHTML='<section class="stack" role="alert"><b class="bad">'+esc(error(code))+'</b><div class="line">'+
 (code==='changed'&&libraryId?button('reloadSave',T('Reload PoB save','重新读取存档')):
 ['skills','budget','weapon','amount'].includes(code)?button('page',T('Review goals','检查目标'),'',1):
 ['mismatch','packet','empty','pin'].includes(code)?button('page',T('Review gear','检查装备'),'',2):'')+
 button('clearProblem',T('Dismiss','关闭'))+'</div></section>';
 $('problem').scrollIntoView({block:'nearest'})
}

function workflowNav(){
 const pricing=panelOK()&&!s.ssf;
 const steps=[[T('Goals','目标'),1,true],[T('Gear','装备'),2,true],...(pricing?[[T('Price in PoB','PoB 询价'),4,!!transfer]]:[]),[T('Results','方案'),3,!!plan]];
 const at=steps.findIndex(x=>x[1]===(page===2&&transfer?4:page));
 return '<nav class="workflow" aria-label="'+T('Upgrade steps','升级步骤')+'">'+steps.map(([name,k,ok],i)=>
  '<button '+(ok?'data-action="'+(k===4?'showTransfer':'page')+'" data-value="'+k+'"':'disabled')+
  (at===i?' aria-current="step"':'')+'><span>'+(i<at&&ok?'✓':i+1)+'</span>'+name+'</button>').join('')+'</nav>'
}
