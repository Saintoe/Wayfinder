'use strict';
const $=s=>document.getElementById(s),esc=x=>String(x??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const store=(k,v)=>{try{localStorage.setItem('community.'+k,JSON.stringify(v))}catch{notify(T('Browser storage unavailable','浏览器无法保存设置'))}};
const read=k=>{try{return JSON.parse(localStorage.getItem('community.'+k))}catch{return null}};
let zh=read('zh')??navigator.language.startsWith('zh'),dark=read('dark')??matchMedia('(prefers-color-scheme:dark)').matches;
const T=(en,cn)=>zh?cn:en,num=v=>v==null?'—':Math.round(v).toLocaleString(zh?'zh-CN':'en-US');
let b=null,ready=false,busy=false,noticeTimer,source='',ref=null,plan=null,page=1,resultIndex=0,slot='',id='',input='',query='',saved=false;
const coins=['exalted','divine','chaos','vaal','annul','regal','alch','aug','transmute','mirror'];
const minimums=['Life','EnergyShield','Evasion','Armour','BlockChance','PhysicalMaximumHitTaken','TotalEHP','SpiritUnreserved','HitChance','Mana'];
const names={
 'Weapon 1':['Main hand','主手'],'Weapon 2':['Off hand','副手'],Helmet:['Helmet','头盔'],'Body Armour':['Body armour','胸甲'],Gloves:['Gloves','手套'],Boots:['Boots','鞋子'],Belt:['Belt','腰带'],Amulet:['Amulet','项链'],'Ring 1':['Ring 1','戒指 1'],'Ring 2':['Ring 2','戒指 2'],
 'Flask 1':['Life flask','生命药剂'],'Flask 2':['Mana flask','魔力药剂'],
 EvadeChance:['Evade %','闪避率 %'],DeflectChance:['Deflect %','偏斜率 %'],Life:['Life','生命'],EnergyShield:['Energy shield','能量护盾'],Armour:['Armour','护甲'],Evasion:['Evasion','闪避值'],BlockChance:['Block %','格挡率 %'],TotalEHP:['Effective HP','有效生命池'],Mana:['Mana','魔力'],PhysicalMaximumHitTaken:['Max physical hit','可承受物理大伤'],SpiritUnreserved:['Free Spirit','剩余精魂'],HitChance:['Hit chance %','命中率 %'],ChaosResist:['Chaos resistance','混沌抗性'],FireResistTotal:['Fire','火焰'],ColdResistTotal:['Cold','冰霜'],LightningResistTotal:['Lightning','闪电'],
 exalted:['Exalted','崇高石'],divine:['Divine','神圣石'],chaos:['Chaos','混沌石'],vaal:['Vaal','瓦尔宝珠'],regal:['Regal','富豪石'],alch:['Alchemy','点金石'],annul:['Annulment','剥离石'],aug:['Augmentation','增幅石'],transmute:['Transmutation','蜕变石'],mirror:['Mirror','卡兰德的魔镜'],gold:['Gold','金币'],
 weighted:['Weighted damage','加权伤害'],balanced:['Balanced','均衡'],damage:['DPS only','仅输出'],defence:['Survival','生存'],Str:['Strength','力量'],Dex:['Dexterity','敏捷'],Int:['Intelligence','智慧'],
 life:['Life','生命'],res:['Total elemental res.','总元素抗性'],speed:['Move speed %','移动速度 %'],str:['Strength','力量'],dex:['Dexterity','敏捷'],int:['Intelligence','智慧'],ev:['Evasion','闪避'],ar:['Armour','护甲'],es:['Energy shield','能量护盾'],spirit:['Spirit','精魂'],dps:['Weapon DPS','武器 DPS'],fire:['Fire res.','火焰抗性'],cold:['Cold res.','冰霜抗性'],lightning:['Lightning res.','闪电抗性']
};
function label(k){
 if(k.startsWith('Jewel '))return T('Jewel #','珠宝 #')+k.slice(6);
 if(k.startsWith('Charm '))return T('Charm ','护符 ')+k.slice(6);
 return names[k]?T(...names[k]):k
}
const errors={
 pin:['This offer cannot be required with these settings. Check price, slot rules and locks.','当前设置无法指定此报价。请检查价格、部位条件和锁定。'],
 locked:['Slot locked or already owned','部位锁定或已购'],outside:['Outside chosen slots','不在所选部位中'],unknownFee:['Missing gold fee under a gold limit','限制金币时缺少手续费'],
 bundle:['Open PoB manually from the PoB folder in the extracted package. If files are missing, extract the entire ZIP again.','请从解压后的 PoB 文件夹手动运行程序。若缺少文件，请重新完整解压。'],
 panelChanged:['The selected installation or trade panel changed. Click Recheck before continuing.','安装目录或交易面板已变更，请先点击重新检查。'],
 panel:['This panel is unsupported or has changed. No patch applied.','不支持此版本或面板已更改。未应用补丁。'],
 write:['Cannot write the PoB folder or backup. Close PoB and use a writable installation.','无法写入 PoB 目录或备份。请关闭 PoB 并使用可写的安装目录。'],
 packet:['Use Copy results for Wayfinder in PoB. Paste the complete batch into step 3 with Ctrl+V.','在 PoB 点击 Copy results for Wayfinder，然后在第 3 步按 Ctrl+V 粘贴整批结果。'],
 changed:['The PoB save changed. Reload it and copy fresh searches.','PoB 存档已更新。请重新读取并复制新搜索。'],
 mismatch:['Copy searches again. This batch does not match the active plan, character or league.','报价与当前计划、角色或赛季不符。请重新复制搜索。'],
 stale:['From a different league','报价来自其他赛季'],
 weightedDps:['Weighted damage did not improve','加权伤害未提升'],runeFee:['Paid runes need a known budget without a gold cap','购买符文需预算且不能设置金币上限'],
 duplicate:['Same item in multiple slots','同一件物品占用多个部位'],
 install:['Choose the installed PoB 2 program.','请选择已安装的 PoB 2 程序。'],xml:['Select a saved PoB 2 XML file.','请选择已保存的 PoB 2 XML 文件。'],
 size:['Use a smaller file or batch.','请缩小文件或报价批次。'],item:['Use full English item text including Rarity.','请粘贴含 Rarity 的完整英文物品信息。'],slot:['Item or weapon setup incompatible','物品或武器组合不匹配'],mods:['PoB could not read all modifiers','PoB 无法解析部分词缀'],level:['Level requirement','等级不足'],currency:['Check the whole-orb price and currency.','请检查整数价格和通货。'],amount:['Check amounts and price. Use whole numbers.','请检查数量和价格，使用整数。'],league:['Check your league name.','请检查赛季名称。'],base:['Enter an English base type or unique name.','请输入英文物品基底或暗金名称。'],target:['Outside your slot rules','不符合部位条件'],budget:['Check available currency and fees, or use Stash only','请检查可用通货与手续费，或选择仅仓库模式'],empty:['Add an offer in an unlocked slot.','请为未锁定部位添加物品。'],owned:['Only one owned replacement per slot.','每个部位只能锁定一件已购物品。'],attributes:['Insufficient attributes','属性不足'],spirit:['Insufficient Spirit','精魂不足'],mana:['Mana target missed','魔力续航不足'],dps:['A selected skill lost or tied DPS','有技能的 DPS 未提升'],ehp:['Effective HP did not rise','有效生命池未提升'],warning:['PoB warning or unmet requirements','PoB 警告或需求未满足'],skill:['Active skill unavailable','主动技能不可用'],support:['Lost a linked support','辅助技能失效'],gain:['No net gain for your goal','目标收益不足'],utility:['Set a base or modifier target for flasks and charms.','请为药剂和护符指定基底或词缀。'],
 skills:['Choose a skill with measurable DPS or disable strict damage.','请选择可计算 DPS 的技能或关闭严格伤害要求。'],weapon:['Use a primary skill from weapon set 1 to compare weapons.','比较武器时请选择第一武器组的主技能。'],busy:['Another comparison is running.','另一项计算正在进行。'],expired:['Reopen the saved XML and compare again.','请重新打开 XML 并比较。'],pob:['PoB could not calculate this build. Check the installation and save.','PoB 无法计算此构筑，请检查安装和存档。'],invalid:['Check the build, offers and settings.','请检查构筑、报价与设置。'],offline:['Restart Wayfinder and reload this page.','请重启 Wayfinder 并刷新此页。']
};
const error=k=>Object.hasOwn(errors,k)?T(...errors[k]):Object.hasOwn(names,k)?label(k):T(...errors.invalid);
const reasons=obj=>Object.entries(obj).map(([k,v])=>esc(error(k))+' × '+v).join(' · ');
const button=(a,t,c='',data='')=>'<button type="button" class="'+c+'" data-action="'+a+'" data-value="'+esc(data)+'">'+esc(t)+'</button>';
const link=(url,name)=>'<a class="button" target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(name)+' ↗</a>';
const grid=content=>'<div class="grid">'+content+'</div>';
const field=(k,t,v,type='number',ph='',more='')=>'<label>'+esc(t)+'<input data-key="'+k+'" type="'+type+'" value="'+esc(v)+'" placeholder="'+esc(ph)+'" '+(type==='number'?'step="1" min="0" max="100000000"':'maxlength="120"')+' '+more+'></label>';
const check=(k,t,v)=>'<label class="check"><input type="checkbox" data-key="'+k+'" '+(v?'checked':'')+'>'+esc(t)+'</label>';
const select=(k,t,v,values)=>'<label>'+esc(t)+'<select data-key="'+k+'">'+values.map(entry=>{const [x,n]=Array.isArray(entry)?entry:[entry,label(entry)];return '<option value="'+esc(x)+'" '+(x===v?'selected':'')+'>'+esc(n)+'</option>'}).join('')+'</select></label>';
const fold=(t,html)=>'<details><summary>'+esc(t)+'</summary><div class="stack">'+html+'</div></details>';
function notify(message,stay=false){clearTimeout(noticeTimer);$('notice').textContent=message;$('notice').hidden=!message;if(!stay)noticeTimer=setTimeout(()=>$('notice').hidden=true,6500)}
async function api(action,params={}){
 let response;
 try{response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Wayfinder':document.querySelector('meta[name=key]').content},body:JSON.stringify({action,key:b?.key,...params})});response=await response.json()}catch{throw Error('offline')}
 if(response.error)throw Error(response.error);return response
}
async function task(msg,fn){
 if(busy)return;
 busy=true;$('app').inert=true;notify(msg,true);
 try{await fn();if($('notice').textContent===msg||$('notice').dataset.progress)notify('')}
 catch(e){showFailure(e.message)}
 finally{delete $('notice').dataset.progress;busy=false;$('app').inert=false}
}
function reset(){
 invalidateTransfer();
 searchList=null;
 candidateSlot='';candidateSort='damage';candidatePage=0;plan=null;resultIndex=0;page=1;slot=b.slots[0];input=query='';ref=null;
 const current=read('plan.'+id);
 saved=!!current;
 s=current||{goal:'balanced',league:'Standard',budget:{exalted:0,divine:0,chaos:0},minimums:{},metric:'TotalDPS',
  strict:false,ehp:false,primary:b.primary,damage:b.skills[b.primary]?[b.primary]:[],manaMode:'off',elements:75,chaos:0,limit:512,
  treeSwaps:12,treePoints:0,locked:[],rows:[],rules:{},coin:'exalted',price:1,gold:'',ssf:false};
}
let s={};
function bridgeDefaults(){
 s.weights??={};s.runes??={};s.profile??='auto';s.manaSkill??='';s.guideMode??='prefer';
 s.broad??=true;s.flex??=false;s.mixGaps??=true;
 if(!saved&&skillNamed('Thunderous Impact')&&skillNamed('Leap Slam'))applyImpact();

 if(!saved&&s.damage.length&&!b.skills[s.primary]?.[s.metric])s.metric=metricOptions().find(([k])=>b.skills[s.primary]?.[k]>0)?.[0]||s.metric;
 s.onlyScope??=false;s.picked??=[];s.scope??='all';s.bridgeCoin??='auto';s.bridgeMode??='rank';s.bridgeCap??='smart'
}
function save(){if(saved)store('plan.'+id,s)}
function rule(){return s.rules[slot]??={base:'',unique:'',mod:'',filters:{}}}
function theme(){
 document.documentElement.dataset.theme=dark?'dark':'light';
 document.documentElement.lang=zh?'zh-Hans':'en';
 $('lang').textContent=T('简体中文','English');
 $('lang').title=T('Switch to Simplified Chinese','切换到英文');
 $('theme').innerHTML='<svg viewBox="0 0 24 24">'+(dark?'<circle cx="12" cy="12" r="4"/><path d="M12 1v4m0 14v4M1 12h4m14 0h4M4 4l3 3m10 10 3 3M4 20l3-3M17 7l3-3"/>':'<path d="M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z"/>')+'</svg>';
 $('theme').title=T(dark?'Light mode':'Dark mode',dark?'浅色模式':'深色模式');
 $('theme').setAttribute('aria-label',$('theme').title);
 $('help').title=T('Quick start','使用说明');$('help').setAttribute('aria-label',$('help').title);
}
function start(){
 if(!ready||editingInstall)return locator();
 if(!usingBundle)return externalSetup();
 if(!panelOK())return connection()+libraryPicker()+button('file',T('Browse XML','选择 XML'));
 const has=savedBuilds.length>0;
 return '<section class="stack welcome"><div class="row"><span class="eyebrow">WAYFINDER　/　POE 2</span><span class="chip">PoB '+esc(pobVersion)+T(' · Price All ready',' · 已连接 Price All')+'</span></div>'+
 '<h1>'+T('Connect your character','连接角色存档')+'</h1>'+
 '<p>'+T('You’ll use the included Path of Building (PoB) to save your character and price gear.','使用内置 Path of Building（PoB）保存角色和批量询价。')+'</p>'+
 '<div class="step"><span class="pip">'+(has?'✓':'1')+'</span><div class="stack"><h3>'+T('Save your character in PoB','在 PoB 保存角色')+'</h3><p>'+T('Import your character, skills, tree and gear in Import/Export Build. Press Ctrl+S, then return here.','在 Import/Export Build 导入角色、技能、天赋及装备。按 Ctrl+S 保存后返回这里。')+'</p><div>'+button('openBundle',T('Open bundled PoB','打开内置 PoB'),has?'':'primary')+'</div></div></div>'+
 '<div class="step"><span class="pip">2</span><div class="stack"><h3>'+T('Choose your saved build','选择存档')+'</h3>'+ (has?libraryPicker():'<p>'+T('Waiting for your save. This list refreshes automatically.','等待存档，列表将自动刷新。')+'</p>')+
 '<div class="line">'+button('file',T('Browse XML','选择 XML'))+(!has?button('refreshList',T('Refresh saves','刷新存档')):'')+'</div></div></div>'+
 fold(T('PoB connection & installation','PoB 连接与安装'),'<small>'+esc(installedFolder)+'</small><div class="line">'+button('changeInstall',T('Change installation','更改安装位置'))+button('recheck',T('Recheck','重新检查'))+'</div>')+'</section>'
}
function skill(k){
 const x=b.skills[k];return x?(x.ws>1?T('Set ','武器组 ')+x.ws+' · ':'')+x.name+(x.part!==x.name?' · '+x.part:'')+' #'+k.split('.')[0]:T('Saved skill','存档技能')
}
function stat(title,v,old){
 return '<div class="stat"><small>'+esc(title)+'</small><b>'+num(v)+'</b>'+(old!=null?'<small class="'+(v>=old?'good':'bad')+'">'+(v>=old?'+':'')+num(v-old)+'</small>':'')+'</div>'
}
function manaTime(a){let m=a.sustain;return !m?.known?'—':m.seconds==null?T('Sustained','可持续'):m.seconds.toFixed(1)+' s'}
function metrics(a,old){
 const res=['FireResistTotal','ColdResistTotal','LightningResistTotal','ChaosResist'];
 return '<div class="stats">'+['TotalEHP','Life','EnergyShield','Evasion'].map(k=>stat(label(k),a[k],old?.[k])).join('')+'</div><div class="line">'+res.map(k=>'<span class="'+(a[k]<(k==='ChaosResist'?s.chaos:s.elements)?'bad':'good')+'">'+label(k)+' '+num(a[k])+'%</span>').join(' · ')+' · '+T('Mana','魔力续航')+' '+(old?manaTime(old)+' → ':'')+manaTime(a)+'</div>'+
 '<small>'+T('Elemental values before caps. Mana assumes continuous use without flasks or kills. ','元素抗性为上限前数值。魔力续航按连续使用计算，不含药剂与击杀。')+'</small>'+
 (a.manaSource?'<small>'+T('Mana skill','魔力技能')+' · '+esc(skill(a.manaSource))+'</small>':'')+
 (a.skillLevel?'<small>'+T('Primary skill level','主技能等级')+' '+(old?.skillLevel?old.skillLevel+' → ':'')+a.skillLevel+(a.weaponAPS?' · '+T('Main weapon APS','主手每秒攻击')+' '+a.weaponAPS.toFixed(2):'')+'</small>':'')+
 fold(T('Defenses & requirements','防御与属性需求'),'<div class="line">'+['Str','Dex','Int'].map(k=>label(k)+' '+num(a[k])+' / '+num(a['Req'+k])).join(' · ')+'</div>'+grid(['Armour','BlockChance','PhysicalMaximumHitTaken','HitChance','SpiritUnreserved','Mana','EvadeChance','DeflectChance'].map(k=>stat(label(k),a[k],old?.[k])).join('')))
}

function skillNamed(name){return Object.keys(b.skills).find(k=>b.skills[k].part===name)}
function impactLocks(){
 return b.slots.filter(k=>['Thunderstep','Surefooted Sigil','Mjölner'].includes(b.equipment[k]?.name.split(',')[0]))
}
function applyImpact(){
 const impact=skillNamed('Thunderous Impact'),jump=skillNamed('Leap Slam');
 if(!impact)return;
 s.profile='impact';s.primary=impact;s.damage=[impact];s.metric='TotalDPS';s.manaSkill=jump||'';
 s.locked=[...new Set([...s.locked,...impactLocks()])];s.broad=true
}
function gapText(){
 const gaps=['Fire','Cold','Lightning'].map(k=>[label(k+'ResistTotal'),s.elements-b.stats[k+'ResistTotal']]).filter(([k,v])=>v>0);
 return gaps.length?T('Current gaps before replacing gear','替换装备前的缺口')+' · '+gaps.map(([k,v])=>k+' +'+num(v)+'%').join(' · '):''
}
function buildSettings(){
 const names={auto:T('Detect from damage skill','按输出技能识别'),generic:T('General','通用'),attack:T('Melee attack','近战攻击'),projectile:T('Projectile attack','投射物攻击'),spell:T('Spell','法术'),minion:T('Minion','召唤物'),impact:T('Thunderous Impact','雷霆冲击')};
 const key=s.damage.includes(s.primary)?s.primary:s.damage[0]||s.primary;
 const role=s.profile==='auto'?b.skills[key]?.role||'generic':s.profile;
 const impact=skillNamed('Thunderous Impact');
 return '<div class="tile stack">'+grid(select('profile',T('Fallback trade priorities','备用交易词缀优先级'),s.profile,Object.entries(names).map(([k,n])=>[k,k==='auto'?n+' · '+([...new Set(s.damage.map(key=>names[b.skills[key]?.role]).filter(Boolean))].join(' + ')||names[role]):n]))+
 select('manaSkill',T('Skill that spends mana','消耗魔力的技能'),s.manaSkill,[['',T('Same as primary','与主技能相同')],...Object.keys(b.skills).map(k=>[k,skill(k)])]))+
 (impact?'<p>'+T('Thunderstep grants the damage skill. Use Leap Slam for mana when equipped. Look for melee levels and speed on a one-handed mace. The guide aims for 1.6 attacks/s on the rare mace.','雷鸣步伐提供输出技能，跃击消耗魔力。单手锤优先近战技能等级和攻速，攻略黄锤目标为每秒 1.6 次攻击。')+'</p><div class="line">'+button('impact',T('Apply Thunderstep setup','应用雷霆大跳设置'))+'<small>'+T('Selects Impact damage and protects equipped core items. Review locks below.','按雷霆冲击计算输出，锁定已穿戴的核心装备，可在下方解锁。')+'</small></div>':'')+
 check('broad',T('Include other bases and compatible weapon types','允许其他基底及兼容的武器类型'),s.broad)+
 (s.guideTargets?select('guideMode',T('Guide equipment','攻略装备'),s.guideMode,[['prefer',T('Prefer matches','优先匹配')],['exact',T('Require matches on replacements','替换时必须匹配')],['off',T('Ignore guide gear','忽略攻略装备')]]):'')+
  '</div>'
}
function adjustments(){
 return check('flex',T('Also show partial upgrades below elemental targets','同时显示元素抗性尚未达标的过渡方案'),s.flex)+
 '<small>'+T('A shortfall cannot grow. DPS only ranks every eligible plan by damage. Budget, equipment, chaos, mana and checked minimums still apply.','抗性缺口不得扩大。仅 DPS 按伤害排列合规方案。仍会检查预算、装备要求、混沌抗性、魔力与其他下限。')+'</small>'+
 fold(T('Repair resistance with empty sockets','用空插槽补足抗性'),'<p>'+T('Price each ordinary rune in Exalted. Blank skips it. Enter 0 only if you own enough. Empty unlocked armour sockets only. Paid runes need an empty gold limit.','填写普通符文单价（崇高石），留空跳过，已有足够库存填 0。仅使用未锁定防具的空槽。需购入时请留空金币上限。')+'</p>'+grid(['Fire','Cold','Lightning'].map((k,i)=>field('runes:'+k,['Desert','Glacial','Storm'][i]+' · '+label(k+'ResistTotal'),s.runes[k])).join('')))
}
function findings(r){
 let text='';
 if(Object.keys(r.shortfalls||{}).length)text+='<p class="bad">'+T('Partial upgrade · still short','过渡方案 · 仍缺')+' · '+Object.entries(r.shortfalls).map(([k,v])=>label(k)+' '+num(v)+'%').join(' · ')+'</p>';
 if(r.runes?.length)text+='<div class="tile"><b>'+T('Required rune steps · included in budget','需安装符文 · 费用已计入')+'</b>'+r.runes.map(x=>'<p>'+label(x.slot)+' #'+x.socket+' → '+esc(x.name)+' · '+x.price+' Ex</p>').join('')+'</div>';
 if(Object.keys(r.after).length>1)text+='<p>'+T('Weighted damage change','加权伤害变化')+' · '+r.weightedGain.toFixed(1)+'%</p>';
 return text
}
function suggestions(){
 if(!plan)return '';
 const x=plan.excluded;
 const hints=[];
 if(x.attributes)hints.push(T('Allow shared +5 swaps or search for attributes on other slots.','允许调整共用 +5 节点，或在其他装备上补属性。'));
 if(x.budget)hints.push(T('Check currencies and unknown gold fees. A gold cap excludes missing fees.','检查通货和未知手续费。设定金币上限时会排除未知手续费。'));
 if(x.dps||x.ehp||x.weightedDps)hints.push(T('Review strict increases. A movement skill can be used for mana alone.','检查强制提升条件。位移技能可以仅用于测算魔力。'));
 if(x.warning)hints.push(T('Check PoB warnings on your original character and both weapon sets.','检查原构筑和武器组的 PoB 警告。'));
 const res=['Fire','Cold','Lightning'].filter(k=>x[k+'ResistTotal']);
 if(res.length)hints.push(T('Search for resistance on a second slot or price empty sockets in Goals.','请在其他部位补抗性，或在目标页填入符文价格。'));
 return recover()+hints.map(h=>'<p>'+h+'</p>').join('')+(res.length&&!s.flex?button('partial',T('Retry with partial resistance upgrades','重新计算过渡抗性方案')):'')
}

function setup(){
 const skills=Object.keys(b.skills);
 const moneyBox='<section class="stack"><div class="row"><h2>'+T('Spending limits','预算上限')+'</h2>'+check('ssf',T('Stash only / SSF','仅仓库 / 独狼模式'),s.ssf)+'</div>'+
 (s.ssf?'<p>'+T('Only offers priced at zero and already owned gear are eligible.','仅比较零价物品和已购装备。')+'</p>':
 grid(field('league',T('League in English','赛季英文名'),s.league,'text')+['exalted','divine','chaos','gold'].map(k=>field('budget:'+k,label(k),s.budget[k],'number',k==='gold'?T('Optional','可选'):'0')).join(''))+
 fold(T('Other currencies & exchange','其他通货与兑换'),grid(coins.slice(3).map(k=>field('budget:'+k,label(k),s.budget[k])).join(''))+grid(field('budget:rate',T('Exalted per Divine','每神圣石可换崇高石'),s.budget.rate)+field('budget:fee',T('Gold per exchange','每次兑换金币'),s.budget.fee))+'<p>'+T('Optional. Enter a current rate for whole Divine exchanges. A gold cap excludes unknown fees.','可选。按当前汇率兑换整颗神圣石。设定金币上限后将排除手续费未知的报价。')+'</p>'))+'</section>';
 const advanced=fold(T('Build settings & guide XML','构筑设置与攻略 XML'),button('ref',T('Use a guide XML','导入攻略 XML'))+
 (s.guideTargets?'<p>'+T('Guide equipment loaded. Your own tree and skills stay active.','已载入攻略目标。请逐个部位确认。仍使用自己的技能和天赋树。')+'</p>':'')+
 buildSettings());
 return moneyBox+'<section class="stack"><h2>'+T('Build goals','构筑目标')+'</h2>'+
 '<p>'+T('Start with Balanced. Check the skills you use for damage. Lock items your build depends on.','先选均衡，勾选实际输出技能，锁定构筑必需装备。')+'</p>'+
 grid(select('goal',T('Priority','优先目标'),s.goal,['balanced','weighted','damage','defence','Life','EnergyShield','Evasion','Armour','PhysicalMaximumHitTaken','BlockChance','Mana'])+
 select('metric',T('Damage metric','伤害指标'),s.metric,metricOptions())+
 select('manaMode',T('Mana sustain','魔力续航'),s.manaMode,[['off',T('Display only','仅显示')],['prefer',T('Prefer longer','优先延长')],['15','15 s'],['30','30 s'],['steady',T('No drain','无净消耗')]]))+
 (skills.length?select('primary',T('Primary skill for defenses','防御测算主技能'),s.primary,skills.map(k=>[k,skill(k)]))+'<h3>'+T('Damage skills','输出技能')+'</h3><div class="line tags">'+skills.map(k=>check('damage:'+k,skill(k)+' · '+num(b.skills[k][s.metric]),s.damage.includes(k))).join('')+'</div>':'<p>'+T('No measurable skill DPS. You can still compare defenses.','未发现可计算的技能 DPS，仍可比较防御。')+'</p>')+
 (s.damage.length>1?fold(T('Damage weights','伤害权重'),'<p>'+T('Relative importance from 1 to 100. Equal values count equally.','相对重要性 1–100，数值相同表示同等重要。')+'</p>'+grid(s.damage.map(k=>field('weights:'+k,skill(k),s.weights[k]||1)).join(''))):'')+
 buildCheck()+
 fold(T('Lock equipment','锁定装备')+' · '+s.locked.length,'<div class="line tags">'+b.slots.map(k=>check('locked:'+k,label(k)+' · '+(b.equipment[k]?.name||'—'),s.locked.includes(k))).join('')+'</div>')+
 '<div class="row"><h3>'+T('Minimums','最低要求')+'</h3><small id="buildGaps">'+esc(gapText())+'</small></div>'+
 grid(field('elements',T('Min. each element %','每项元素抗性下限 %'),s.elements)+field('chaos',T('Min. chaos res. %','混沌抗性下限 %'),s.chaos)+select('limit',T('Sets to test','测试组合数'),String(s.limit),['64','192','512']))+
 check('strict',T('Require each checked skill to improve (automatic for DPS only)','每项勾选技能都必须提升（伤害模式强制开启）'),s.strict||s.goal==='damage')+
 check('ehp',T('Require higher effective HP','必须提高有效生命池'),s.ehp)+
 advanced+fold(T('Passive changes, runes & extra limits','天赋调整、符文与额外限制'),
 tuning()+adjustments()+fold(T('Minimum stats & passive changes','最低属性与天赋调整'),grid(minimums.map(k=>field('minimums:'+k,label(k),s.minimums[k])).join(''))+grid(field('treeSwaps',T('Max +5 node changes','最多更改的 +5 属性节点'),s.treeSwaps)+field('treePoints',T('Available regular points','可用普通天赋点'),s.treePoints))+'<p>'+T('Zero keeps your tree fixed. Only shared nodes and directly adjacent additions are supported. Refund fees are separate.','两项均为零则不改动天赋。仅支持共用节点及直接相邻的新节点。洗点费用另计。')+'</p>'))+
  check('save',T('Remember these settings and offers in this browser for this build','在此浏览器中记住该构筑的设置与报价'),saved)+
 '<div class="line">'+button('page',T('Choose gear →','选择装备 →'),'primary',2)+(s.rows.some(x=>x.status!=='sold')?button('compare',T('Compare current offers','比较现有报价')):'')+'</div></section>'
}
function money(c){
 return coins.filter(k=>c[k]).map(k=>num(c[k])+' '+label(k)).join(' + ')||T('Free','免费')
}
function itemTitle(x){return !x?'—':!x.base||x.name?.includes(x.base)?x.name:[x.name,x.base].filter(Boolean).join(' · ')}
function entry(i,final=false){
 const x=s.rows[i],o=x.status==='owned',sold=x.status==='sold';
 return '<div class="entry stack"><div class="row"><div><small>'+esc(label(x.slot))+' · '+T('Level ','等级 ')+num(x.req.level)+'</small><h3>'+esc(itemTitle(x))+'</h3></div><b>'+esc(o?T('Owned','已购'):sold?T('Sold','已售'):money({[x.coin]:x.price})+(x.price?' · '+(x.gold==null?'?':num(x.gold))+' '+label('gold'):''))+'</b></div>'+
 (x.league&&x.league!==s.league?'<strong class="bad">'+esc(error('stale')+' · '+x.league)+'</strong>':'')+
 (x.link&&/^https:\/\/pathofexile2\.com\/trade\/search\/poe2\//.test(x.link)&&!o&&!sold?'<div class="line">'+link(x.link,T('Find listing','查看报价'))+'<small>'+esc(x.seller)+'</small></div>':'')+
 fold(T('Item details','物品详情'),'<pre>'+esc(x.raw)+'</pre>')+
 (!final&&!sold&&!o&&!s.ssf?fold(T('Correct price or fee','修改价格或手续费'),grid(field('amount:'+i,T('Price','价格'),x.price)+select('currency:'+i,T('Currency','通货'),x.coin,coins)+field('fee:'+i,label('gold'),x.gold))+button('correct',T('Update','更新'),'',i)):'')+
 '<div class="line">'+(o||sold?button('active',T('Restore offer','恢复报价'),'',i):button('owned',T('Mark owned','标记已购'),'',i)+button('sold',T('Sold','已售'),'',i))+
 (panelOK()&&!o&&!s.ssf?button('refreshSlot',T('Refresh this slot','刷新此部位'),'',x.slot):'')+(final?'':button('remove',T('Remove','移除'),'',i))+'</div></div>'
}
let searchList=null;
function quickSearch(){
 if(s.ssf)return '';
 return '<section class="stack"><div class="row"><h2>'+T('Search by budget','按预算搜索')+' · '+esc(s.league)+'</h2>'+button('all',T('Create links for selected slots','为所选部位生成链接'),'primary')+'</div>'+
 '<p>'+T('Open a link, copy offers from trade, then select the same slot below to paste. You can also use your own search.','打开链接，从交易网站复制报价，然后在下方选择相同部位进行粘贴。也可自行搜索。')+'</p>'+
 (!searchList?'':'<small>'+T('Flexible caps let one slot use the entire wallet. Each currency is an alternative. Compare enforces the total budget.','灵活上限允许单件使用全部预算。每种通货都是备选，比较时才会核对总预算。')+'</small><div class="grid quick">'+searchList.map(x=>
 '<div class="tile stack"><div><b>'+esc(label(x.slot))+'</b><br><small>'+esc(x.target)+'</small></div><div class="line">'+(x.links.length?x.links.map(y=>link(y.url,money({[y.coin]:y.price}))).join(''):'<small>'+T('Choose a base first','请先指定基底')+'</small>')+'</div>'+button('choose',T('Select slot','选择部位'),'',x.slot)+'</div>').join('')+'</div>')+'</section>'
}
function market(){
 const now=b.equipment[slot],r=rule(),restricted=s.locked.includes(slot)||s.rows.some(x=>x.slot===slot&&x.status==='owned');
 const hint=!r.unique&&/^(Weapon|Jewel|Flask|Charm)/.test(slot)?now?.base||'':'';
 const listing=s.rows.map((x,i)=>[x,i]).sort((a,c)=>(c[0].slot===slot)-(a[0].slot===slot));
 return (panelOK()?'':quickSearch())+'<div class="columns"><section class="stack"><h2>'+T('Choose a slot','选择部位')+'</h2>'+
 select('slot',T('Equipment','装备'),slot,b.slots.map(k=>[k,label(k)+' · '+s.rows.filter(x=>x.slot===k&&x.status==='active').length]))+
 '<p>'+esc(T('Equipped','已装备')+' · '+itemTitle(now))+'</p>'+
 (restricted?'<p class="bad">'+T('This slot is locked. Unlock it in Goals or restore its owned offer.','该部位已锁定。请在目标中解锁或恢复已购报价。')+'</p>':'')+
 '<div class="row"><h3>'+T('Optional item requirements','可选物品要求')+'</h3>'+button('clearRule',T('Reset slot rules','清空部位条件'))+'</div>'+
 grid(field('rule:base',T('Base type','基底'),r.base,'text',hint)+field('rule:unique',T('Unique name','暗金名称'),r.unique,'text'))+
 field('rule:mod',T('Required text in imported item','导入物品必须包含的文字'),r.mod,'text','maximum Life')+
 '<small>'+T('English only. Rules filter new offers in this slot. Leave blank for any compatible item. A gray base is a search suggestion only.','请用英文填写。条件仅筛选本部位候选报价，留空则接受兼容物品。灰色基底仅用于搜索。')+'</small>'+
 (/^(Charm|Flask)/.test(slot)?'<p class="note">'+T('For the same base, compare utility rolls. Set a target to allow other bases. Temporary effects stay off.','同基底可比较实用属性。若要接受其他基底，请设置目标。计算不包含临时效果。')+'</p>':'')+
 (s.ssf?'':'<h3>'+T('Instant Buyout','即时购买')+' · '+esc(s.league)+'</h3>'+
 grid(select('coin',T('Currency','通货'),s.coin,coins)+field('price',T('Max search price','搜索价格上限'),s.price))+
 fold(T('Minimums for trade search only','仅用于交易搜索的下限'),grid(['life','res','chaos','fire','cold','lightning','str','dex','int','spirit','ar','ev','es','dps','speed'].map(k=>field('filter:'+k,k==='chaos'?label('ChaosResist'):label(k),r.filters[k])).join('')))+
 '<div class="line">'+button('search',T('Create search link','生成搜索链接'))+'<span id="trade">'+trade()+'</span></div>')+
 '<h3>'+T('Add items to compare','添加候选物品')+'</h3><p>'+T(s.ssf?'Paste English item text from your stash.':'Open trade and copy English item text. Paste one or more items for this slot. A ~b/o or ~price line overrides the fallback price.',s.ssf?'粘贴仓库物品的英文信息。':'打开交易网站，复制并粘贴本部位一件或多件物品的英文信息。~b/o 或 ~price 行优先于下方默认价格。')+'</p>'+
 '<textarea rows="6" maxlength="2000000" data-key="input" aria-label="'+T('Item text','物品信息')+'" placeholder="Rarity: Rare&#10;…">'+esc(input)+'</textarea>'+
 (s.ssf?'':grid(field('fallback',T('If unpriced','无标价时使用')+' · '+label(s.coin),s.fallback??s.price)+field('gold',T('Gold fee per item','每件金币手续费'),s.gold,'number',T('Unknown','未知'))))+
 button('add',T('Add to comparison','添加到比较'),'primary')+'</section>'+
 '<section class="stack"><div class="row"><h2>'+T('Offers','候选物品')+' · '+s.rows.length+'</h2>'+button('compare',T('Compare in PoB →','用 PoB 比较 →'),'primary')+'</div>'+
 '<p>'+T('Add several options per slot. You can leave any slot unchanged. Use your remaining budget after marking purchases owned.','每个部位可以添加多件备选，也可保留原装备。标记已购后请填写剩余预算。')+'</p>'+
 (s.ssf?'': '<small>'+T('Check prices and fees below before comparing. Zero means a stash item.','比较前请核对价格及手续费。零价代表仓库物品。')+'</small>')+
 (listing.length?listing.map(([,i])=>entry(i)).join(''):'<div class="tile">'+T('Your first offer will appear here.','添加后，报价将显示在这里。')+'</div>')+'</section></div>'
}
function trade(){return query?link(query,T('Open trade','打开交易网站')):''}
function results(){
 const list=plan?.results||[],r=list[resultIndex];
 const explain=plan?recap()+'<p>'+num(plan.count)+T(' combinations tested',' 套已测试')+' · '+(plan.sampled?T('Shortlist only. Increase the search depth to try more.','仅测试部分组合，可增加测试组合数。'):T('Within your offer pool','基于已添加报价'))+'</p>'+
 (Object.keys(plan.excluded).length?'<p>'+T('Exclusions across offers and sets','报价与组合的排除原因')+' · '+reasons(plan.excluded)+'</p>':''):'';
 if(!r)return '<section class="stack"><h2>'+(plan?T('No matching upgrades','暂无合适的提升方案'):T('Ready to compare?','准备好比较了吗？'))+'</h2>'+suggestions()+fold(T('Check exclusions','查看排除原因'),explain)+
 '<p>'+T('Scroll down to inspect candidates. Change one condition at a time, then compare again.','向下查看单件候选，每次调整一个条件再比较。')+'</p><div class="line">'+button('page',T('Review goals','检查目标'),'',1)+button('page',T('Review offers','检查报价'),'',2)+button('compare',T('Compare again','重新比较'),'primary')+'</div></section>';
 const c=r.cost;
 return '<section class="stack"><div class="row"><div class="line">'+list.map((_,i)=>button('result',T('Plan ','方案 ')+(i+1),resultIndex===i?'primary':'',i)).join('')+'</div>'+button('export',T('Save PoB copy','导出 PoB 副本'))+'</div>'+
 '<div class="row"><h2>'+T('Still to buy','待购')+' · '+money(c)+'</h2><b>'+label('gold')+' '+num(c.gold)+(c.unknown?T(' + unknown fees × ',' + 未知手续费 × ')+c.unknown:'')+'</b></div>'+
 (c.exchange?'<b>'+T('Exchange first','先兑换')+' · '+num(c.exchange)+' '+label('divine')+' → '+num(c.exchange*s.budget.rate)+' '+label('exalted')+'</b>':'')+
 findings(r)+Object.keys(r.after).map(k=>'<div class="row tile"><b>'+esc(skill(k))+' · '+esc(metricOptions().find(([k])=>k===s.metric)?.[1]||s.metric)+'</b><span>'+num(r.before[k])+' → '+num(r.after[k])+' <b class="'+(r.after[k]>=r.before[k]?'good':'bad')+'">'+(r.after[k]>=r.before[k]?'+':'')+((r.after[k]/r.before[k]-1)*100).toFixed(1)+'%</b></span></div>').join('')+
 metrics(r.stats,plan.baseline)+'<small>'+b.groups+T(' groups checked · ',' 组技能已检查 · ')+r.links+T(' support links retained. Confirm gem sockets and conditional buffs in game.',' 条辅助连接已保留。请在游戏中确认技能插槽及条件增益。')+'</small>'+treeAdvice(r.stats)+'</section>'+
 '<section class="stack"><h2>'+T('Shopping list','购物清单')+'</h2><p>'+T('Check the exact item, price and fee before buying. Sold removes the offer and tries alternatives. Owned locks it. Update the remaining budget in Goals.','购买前请核对物品、价格和手续费。标记已售会排除该报价并重新计算。标记已购将锁定物品，请在目标页更新剩余预算。')+'</p>'+r.ids.map(i=>entry(i,true)).join('')+fold(T('How the search went','搜索统计'),explain)+button('page',T('Edit offers','修改报价'),'',2)+'</section>'
}
function sectionName(x){return x.querySelector('summary')?.textContent.replace(/ · \d+$/,'')}
function render(top=false){
 const opened=[...$('app').querySelectorAll('details[open]')].map(sectionName);
 theme();
 document.title=T('Wayfinder · Connected','Wayfinder · 互联版')+(lite?' Lite':'');
 document.querySelector('footer').innerHTML='<div class="row"><span>0.2.0-beta.8 · '+T("This product isn’t affiliated with or endorsed by Grinding Gear Games in any way.","本产品与 Grinding Gear Games 无关联，亦未获其认可。")+'</span>'+button('quit',T('Quit Wayfinder','退出 Wayfinder'))+'</div>';
 $('app').innerHTML=editingInstall?locator():!b?start():'<section class="stack"><div class="row"><h2>'+esc(b.hero)+' · '+T('Level ','等级 ')+num(b.level)+'</h2><div class="line">'+
 (Object.keys(b.sets).length>1?select('itemset',T('Equipment set','装备组'),b.itemset,Object.entries(b.sets)):'')+
 button('changeInstall',T('Change installation','更改安装位置'))+(libraryId?button('reloadSave',T('Reload PoB save','重新读取 PoB 存档')):'')+button('close',T('Close build','关闭构筑'))+'</div></div>'+
 (page===1&&b.notices?.length?'<small>'+T('Unused passive points · shopping still works','有未分配天赋点，仍可配装')+' · '+esc(b.notices.join(' · '))+'</small>':'')+
 (b.warnings.length?'<div class="bad">'+esc(b.warnings.join(' · '))+'</div>':'')+
 (page===1?fold(T('Current stats','当前属性'),metrics(b.stats)):'')+
 workflowNav()+'</section>'+
 '<div id="problem"></div>'+(page===1?setup():page===2?(transfer?'':scopePicker())+shopping():trialControls()+results()+candidateList());
 document.querySelectorAll('nav [data-action=page],[data-action=result]').forEach(el=>el.setAttribute('aria-pressed',String(el.classList.contains('primary'))));
 if(top)scrollTo(0,0);else $('app').querySelectorAll('details').forEach(x=>x.open=opened.includes(sectionName(x)))
}
function help(){
 $('guide').innerHTML='<div class="stack"><div class="row"><h2>'+T('Quick start','使用说明')+'</h2>'+button('dismiss','×')+'</div>'+
 '<div class="line">'+link('guide.html'+(zh?'#zh':''),T('Full visual guide','完整图文指南'))+'</div>'+
 [(usingBundle?T('Open bundled PoB, import your character and press Ctrl+S. Return and connect to your save. Only open trusted files.','打开内置 PoB，导入角色后按 Ctrl+S。返回并连接角色存档。仅使用可信文件。'):T('Choose your trusted English PoB 2 folder. Close PoB, enable Price All once, then reopen it. Import your character and press Ctrl+S.','选择可信的英文 PoB 2 安装目录。先关闭 PoB，启用 Price All，再重新打开。导入角色并按 Ctrl+S 保存。')),
 T('Set goals and the currency you can spend. Optionally load a second build as a guide. Choose whether to prefer or require guide bases and uniques.','设定目标和可用通货。也可以载入第二份构筑作参考，可选择优先匹配或强制匹配攻略基底与暗金名称。'),
 T('Gear → Choose slots → Copy searches to PoB. In Items → Trade for these items, select Instant buyout. Fill from Wayfinder → Price All → Copy results for Wayfinder. Back here, click Paste & optimize.','装备 → 选择部位 → 复制搜索到 PoB。PoB 的 Items → Trade for these items 选择 Instant buyout。依次点击 Fill from Wayfinder → Price All → Copy results for Wayfinder。返回这里点击粘贴并优化。'),
 T('Results shows complete plans and individual previews. Choose Build around this to require one offer at its listed price. Check any passive or rune steps before buying.','方案页显示整套方案和单件预览。可按标价指定物品配装。购买前确认天赋和符文调整。'),
 T('Save a new PoB copy to inspect the plan. Buy manually. Mark unavailable listings Sold. After purchases, mark Owned and enter the remaining budget.','导出 PoB 副本检查方案。手动购买。无法购买时标记已售。购买后标记已购，并填写剩余预算。')].map((t,i)=>'<div class="step"><span class="pip">'+(i+1)+'</span><p>'+t+'</p></div>').join('')+
 '<small>'+T('English game data required. No automated trading. One build per app session. Browser storage is optional and separate for each saved XML.','需要英文游戏数据。交易须手动完成。一次只使用一个构筑。可选浏览器存储按 XML 存档分别记录。')+'</small></div>';
 $('guide').showModal()
}
async function openBuild(xml,itemset,library=''){
 const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(xml));
 const build=await api('load',{xml,itemset,library});
 id=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('')+'.'+build.itemset;
 source=xml;libraryId=library;b=build;reset();bridgeDefaults();
 if(s.primary!==b.primary||s.manaSkill)b.stats=await api('baseline',{primary:s.primary,manaSkill:s.manaSkill});
 render(true)
}
async function compare(pin=null){
 candidatePage=0;
 const job=await api('optimize',{...s,pin});
 for(;;){
  await new Promise(r=>setTimeout(r,350));
  const v=await api('progress',{id:job.id});
  if(v.done){plan=v.done;resultIndex=0;page=3;render(true);return}
  $('notice').dataset.progress='1';
  notify(({measure:T('Measuring offers','计算单件属性'),compare:T('Testing sets','比较组合'),audit:T('Checking skills','检查技能')})[v.phase]+' · '+v.current+' / '+v.total,true)
 }
}
function act(action,value){
 if(busy)return;
 const index=Number(value);
 switch(action){
 case 'showTransfer':page=2;render(true);break;
 case 'editSelection':invalidateTransfer();page=2;render(true);break;
 case 'clearProblem':$('problem').innerHTML='';break;
 case 'protect':s.locked=[...new Set([...s.locked,...b.grants])];plan=searchList=null;invalidateTransfer();save();render();break;
 case 'family':case 'pickSlots':return chooseFamily(value);
 case 'moreCandidates':candidatePage=index;focusCandidates();break;
 case 'inspect':slot=value;query='';page=2;render();if(document.querySelector('.manual'))document.querySelector('.manual').open=true;document.querySelector('.columns')?.scrollIntoView();break;
 case 'pin':return task('PoB…',()=>compare(index));
 case 'deeper':case 'tuneRetry':{
   const pin=plan.pin;
   if(action==='deeper')s.limit='512';else s.tune=true;
   save();return task('PoB…',()=>compare(pin))
 }
 case 'similar':return task('…',async()=>{
   const x=s.rows[index];
   const url=await api('search',{slot:x.slot,base:x.base,league:s.league,coin:x.coin,price:x.price||1});
   const el=[...document.querySelectorAll('[data-action=similar]')].find(el=>el.dataset.value===value);
   if(el)el.outerHTML=link(url,T('Open base search','查看同基底报价')+' · '+money({[x.coin]:x.price||1}))
 });

 case 'refreshList':case 'reloadSave':case 'loadSave':case 'panel':case 'sendPlan':case 'readResults':case 'refreshSlot':return connectedAct(action,value);
 case 'impact':applyImpact();plan=null;invalidateTransfer();save();return task('PoB…',async()=>{b.stats=await api('baseline',{primary:s.primary,manaSkill:s.manaSkill});render()});
 case 'partial':s.flex=true;save();return task('PoB…',()=>compare(plan.pin));
 case 'dismiss':$('guide').close();break;
 case 'file':case 'ref':$(action).click();break;
 case 'browse':return pickLocation();
 case 'savePath':return saveLocation();
 case 'useBundle':return saveLocation(true);
 case 'openBundle':return task('PoB…',async()=>{await api('launchBundled');notify(T('Starting the bundled PoB. Use this copy for Price All.','正在打开内置 PoB。请使用该版本进行批量询价。'))});
 case 'recheck':return task('PoB…',async()=>{await detectConnection();notify(T('Connection checked.','已重新检查连接。'))});
 case 'changeInstall':editingInstall=true;installDraft=installedFolder;installError='';render(true);$('installPath').select();break;
 case 'backInstall':editingInstall=false;pickerPending=false;pickerAttempt++;installDraft=installError='';render(true);break;
 case 'close':
  if(!saved&&s.rows.length&&!confirm(T('Discard unsaved offers?','放弃未保存的报价？')))return;
  return task('…',async()=>{await api('clear');invalidateTransfer();source=input=query=id=libraryId='';b=ref=plan=null;s={};render(true)});
 case 'quit':
  if(!confirm(T('Stop the local app? Unsaved offers will be lost.','退出本地应用？未保存的报价将丢失。')))return;
  return task('…',async()=>{await api('quit');document.body.textContent=T('Wayfinder stopped. You can close this tab.','Wayfinder 已退出，可以关闭此标签页。')});
 case 'page':
  if(index===2){
   if(!['custom','all','gear','extras'].includes(s.scope)&&!unlocked().includes(s.scope)){s.scope='custom';s.picked=[]}
   if(s.bridgeCoin!=='auto'&&!(s.budget[s.bridgeCoin]>0))s.bridgeCoin='auto'
  }
  if(index===2&&!s.ssf&&!coins.some(k=>+s.budget[k]>0)&&!s.rows.length){
   showFailure('budget');document.querySelector('[data-key="budget:exalted"]')?.focus();return
  }
  if(index===2&&transfer)invalidateTransfer();
  page=index;render(true);break;
 case 'result':resultIndex=index;render(true);break;
 case 'clearRule':invalidateTransfer();delete s.rules[slot];searchList=plan=null;query='';save();render();break;
 case 'all':return task('…',async()=>{searchList=await api('searches',s);render()});
 case 'choose':slot=value;query='';render();document.querySelector('.columns section').scrollIntoView();break;
 case 'search':return task('…',async()=>{
  const r=rule();
  query=await api('search',{league:s.league,slot,coin:s.coin,price:s.price,...r,base:r.base||(!r.unique&&/^(Weapon|Jewel|Charm|Flask)/.test(slot)?b.equipment[slot]?.base||'':'')});
  $('trade').innerHTML=trade()
 });
 case 'correct':{
  const getValue=k=>document.querySelector('[data-key="'+k+':'+index+'"]').value;
  const price=getValue('amount'),gold=getValue('fee');
  if(!/^\d+$/.test(price)||gold&&!/^\d+$/.test(gold)||+price>1e8||+gold>1e8)return notify(error('amount'));
  Object.assign(s.rows[index],{price:+price,gold:gold===''?null:+gold,coin:getValue('currency'),link:+price===s.rows[index].price&&getValue('currency')===s.rows[index].coin?s.rows[index].link:null});
  plan=null;save();render();notify(T('Offer updated','报价已更新'));break
 }
 case 'add':return task(T('Reading offers','读取报价'),async()=>{
  const res=await api('batch',{slot,price:s.ssf?0:s.fallback??s.price,gold:s.ssf?'':s.gold,coin:s.coin,text:input,league:s.league});
  const added=[];
  for(const x of res.rows){
   if(s.ssf&&x.price){res.skips.budget=(res.skips.budget||0)+1;continue}
   if([...s.rows,...added].some(y=>y.league===s.league&&y.slot===x.slot&&x.raw===y.raw&&x.price===y.price&&x.coin===y.coin&&x.gold===y.gold))continue;
   added.push({...x,status:'active',league:s.league})
  }
  if(s.rows.length+added.length>1800)throw Error('size');
  if(added.length){s.rows.push(...added);plan=null;if(!Object.keys(res.skips).length)input='';save();render()}
  notify([T('Added ','已添加 ')+added.length,reasons(res.skips),res.rows.length>added.length&&!s.ssf?T('Duplicates skipped','重复报价已跳过'):''].filter(Boolean).join(' · '))
 });
 case 'owned':case 'active':case 'remove':case 'sold':{
  const row=s.rows[index],rerun=page===3&&action==='sold';
  if(action==='owned'&&s.rows.some(y=>y.slot===row.slot&&y.status==='owned'))return notify(error('owned'));
  if(action==='owned'&&!confirm(T('Keep this item in every plan? Enter your remaining currency next.','将这件物品锁定在所有方案中？请在下一步填写剩余通货。')))return;
  if(action==='owned'||row.status==='owned'){invalidateTransfer();if(s.scope===row.slot){s.scope='custom';s.picked=[]}}
  if(action==='remove')s.rows.splice(index,1);else row.status=action;
  if(action==='sold'&&row.sourceKey)for(const y of s.rows)if(y.sourceKey===row.sourceKey&&y.status==='active')y.status='sold';
  plan=searchList=null;save();page=action==='owned'?1:2;render(action==='owned');
  if(action==='owned'){
   document.querySelector('[data-key="budget:exalted"]')?.focus();
   notify(T('Update your remaining budget, then compare again.','请更新剩余预算，再次比较。'))
  }
  if(rerun)return act('compare');
  break
 }
 case 'compare':return task(T('Starting PoB','启动 PoB 计算'),()=>compare());
 case 'export':return task('…',async()=>{
  const xml=await api('export',{result:plan.result,index:resultIndex});
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([xml],{type:'application/xml'}));
  a.download='Wayfinder-'+Date.now()+'.xml';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 })
 }
}
function update(el){
 const k=el.dataset.key;if(!k||busy)return;
 const [part,sub]=k.split(':');
 if(['amount','currency','fee'].includes(part))return;
 let v=el.type==='checkbox'?el.checked:el.value;
 if(part==='candidateSlot'||part==='candidateSort'){
  if(part==='candidateSlot')candidateSlot=v;else candidateSort=v;
  candidatePage=0;focusCandidates();return
 }
 if(part==='input'){input=v;return}
 if(part==='chooseBuild'){chosenBuild=v;manualBuild=v;return}
 if(part==='packet'){packet=v;return}
 if(part==='replaceBatch'){replaceBatch=v;return}
 if(['picked','metric','league','budget','goal','damage','primary','ssf','bridgeCoin','bridgeCap','bridgeMode','scope','profile','guideMode','manaSkill','broad','weights','mixGaps','locked','rule','filter','treePoints','treeSwaps','elements','chaos','minimums','manaMode'].includes(part)){
  if(transfer){invalidateTransfer();const box=$('packet');if(box)box.value='';if(page===2)notify(T('Filters changed. Copy new searches.','条件已更改，请重新复制搜索。'))}
 }
 if(part==='league')v=v.trim();
 if(part==='strict'&&s.goal==='damage'){el.checked=true;notify(T('DPS only requires higher damage for each checked skill.','伤害优先要求每项勾选技能的 DPS 都提高。'));return}
 if(part==='scope'&&v==='custom'&&!s.picked.length)s.picked=unlocked().filter(inScope);
 if(part==='slot'){slot=v;query='';render();return}
 if(part==='itemset'){
  if(!saved&&s.rows.length&&!confirm(T('Switch equipment sets and discard unsaved offers?','切换装备组并放弃未保存的报价？'))){el.value=b.itemset;return}
  return task('PoB…',()=>openBuild(source,v,libraryId))
 }
 if(part==='save'){
  saved=v;
  if(saved)save();else try{localStorage.removeItem('community.plan.'+id)}catch{}
  return
 }
 if(part==='primary'||part==='manaSkill')return task('PoB…',async()=>{
  const updated={primary:s.primary,manaSkill:s.manaSkill,[part]:v};
  b.stats=await api('baseline',updated);Object.assign(s,updated);plan=null;save();render()
 });
 if(el.type==='number'&&v===''){if((part==='budget'&&!['gold','fee'].includes(sub))||['elements','chaos','treeSwaps','treePoints'].includes(part))v=0}
 if(['picked','scope','filter','league','budget','rule','ssf','locked'].includes(part)){searchList=null;document.querySelector('.quick')?.remove()}
 if(['picked','locked','damage'].includes(part))s[part]=v?[...s[part],sub]:s[part].filter(t=>t!==sub);
 else if(part==='rule')rule()[sub]=v;
 else if(part==='filter')rule().filters[sub]=v;
 else if(sub)s[part][sub]=v;
 else s[part]=v;
 if(part==='price'||part==='coin'){delete s.fallback;const fallback=document.querySelector('[data-key=fallback]');if(fallback)fallback.value=s.price}
 if(!['price','coin','fallback','gold','filter'].includes(part))plan=null;
 if(['league','coin','price','filter','rule','ssf'].includes(part)){query='';if($('trade'))$('trade').innerHTML=''}
 if(part==='elements'&&$('buildGaps'))$('buildGaps').textContent=gapText();
 save();if(el.matches('select,[type=checkbox]'))render()
}
for(const key of ['file','ref'])$(key).onchange=e=>{
 const f=e.target.files[0];if(!f)return;e.target.value='';
 task(T('Reading PoB build…','读取 PoB 构筑…'),async()=>{
  if(f.size>5000000)throw Error('size');
  const xml=await f.text();
  if(key==='file')return openBuild(xml);
  const guide=await api('guide',{xml});
  s.guideTargets=guide;s.guideMode='prefer';
  invalidateTransfer();ref=guide;query='';searchList=plan=null;save();render()
 })
};
document.addEventListener('click',e=>{const x=e.target.closest('[data-action]');if(x)act(x.dataset.action,x.dataset.value)});
$('app').oninput=e=>{if(!e.target.matches('select,[type=checkbox]'))update(e.target)};
$('app').onchange=e=>{if(e.target.matches('select,[type=checkbox]'))update(e.target)};
$('lang').onclick=()=>{zh=!zh;store('zh',zh);if(!busy)notify('');render()};
$('theme').onclick=()=>{dark=!dark;store('dark',dark);theme()};
$('help').onclick=help;
render();
detectConnection().catch(e=>notify(error(e.message)));
