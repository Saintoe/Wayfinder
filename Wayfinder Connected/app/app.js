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
 Life:['Life','生命'],EnergyShield:['Energy shield','能量护盾'],Armour:['Armour','护甲'],Evasion:['Evasion','闪避值'],BlockChance:['Block %','格挡率 %'],TotalEHP:['Effective HP','有效生命池'],Mana:['Mana','魔力'],PhysicalMaximumHitTaken:['Max physical hit','可承受物理大伤'],SpiritUnreserved:['Free Spirit','剩余精魂'],HitChance:['Hit chance %','命中率 %'],ChaosResist:['Chaos resistance','混沌抗性'],FireResistTotal:['Fire','火焰'],ColdResistTotal:['Cold','冰霜'],LightningResistTotal:['Lightning','闪电'],
 exalted:['Exalted','崇高石'],divine:['Divine','神圣石'],chaos:['Chaos','混沌石'],vaal:['Vaal','瓦尔宝珠'],regal:['Regal','富豪石'],alch:['Alchemy','点金石'],annul:['Annulment','剥离石'],aug:['Augmentation','增幅石'],transmute:['Transmutation','蜕变石'],mirror:['Mirror','卡兰德的魔镜'],gold:['Gold','金币'],
 balanced:['Balanced','均衡'],damage:['Damage','伤害'],defence:['Survival','生存'],Str:['Strength','力量'],Dex:['Dexterity','敏捷'],Int:['Intelligence','智慧'],
 life:['Life','生命'],res:['Total elemental res.','总元素抗性'],speed:['Move speed %','移动速度 %'],str:['Strength','力量'],dex:['Dexterity','敏捷'],int:['Intelligence','智慧'],ev:['Evasion','闪避'],ar:['Armour','护甲'],es:['Energy shield','能量护盾'],spirit:['Spirit','精魂'],dps:['Weapon DPS','武器 DPS'],fire:['Fire res.','火焰抗性'],cold:['Cold res.','冰霜抗性'],lightning:['Lightning res.','闪电抗性']
};
function label(k){
 if(k.startsWith('Jewel '))return T('Jewel #','珠宝 #')+k.slice(6);
 if(k.startsWith('Charm '))return T('Charm ','护符 ')+k.slice(6);
 return names[k]?T(...names[k]):k
}
const errors={
 bundle:['Open PoB manually from the PoB folder in the extracted package. If files are missing, extract the entire ZIP again.','请从解压后的 PoB 文件夹手动运行程序。若缺少文件，请重新完整解压。'],
 panel:['This panel is unsupported or has changed. No patch applied.','不支持此版本或面板已更改。未应用补丁。'],
 write:['Cannot write the PoB folder or backup. Close PoB and use a writable installation.','无法写入 PoB 目录或备份。请关闭 PoB 并使用可写的安装目录。'],
 packet:['Use Copy results for Wayfinder in PoB. Paste the complete batch into step 3 with Ctrl+V.','在 PoB 点击 Copy results for Wayfinder，然后在第 3 步按 Ctrl+V 粘贴整批结果。'],
 changed:['The PoB save changed. Reload it and copy fresh searches.','PoB 存档已更新。请重新读取并复制新搜索。'],
 mismatch:['Copy searches again. This batch does not match the active plan, character or league.','报价与当前计划、角色或赛季不符。请重新复制搜索。'],
 stale:['From a different league','报价来自其他赛季'],
 duplicate:['Same item in multiple slots','同一件物品占用多个部位'],
 install:['Choose the installed PoB 2 program.','请选择已安装的 PoB 2 程序。'],xml:['Select a saved PoB 2 XML file.','请选择已保存的 PoB 2 XML 文件。'],
 size:['Use a smaller file or batch.','请缩小文件或报价批次。'],item:['Use full English item text including Rarity.','请粘贴含 Rarity 的完整英文物品信息。'],slot:['Item or weapon setup incompatible','物品或武器组合不匹配'],mods:['PoB could not read all modifiers','PoB 无法解析部分词缀'],level:['Level requirement','等级不足'],currency:['Check the whole-orb price and currency.','请检查整数价格和通货。'],amount:['Check amounts and price. Use whole numbers.','请检查数量和价格，使用整数。'],league:['Check your league name.','请检查赛季名称。'],base:['Enter an English base type or unique name.','请输入英文物品基底或暗金名称。'],target:['Outside your slot rules','不符合部位条件'],budget:['Over budget or missing fee','超出预算或缺少手续费'],empty:['Add an offer in an unlocked slot.','请为未锁定部位添加物品。'],owned:['Only one owned replacement per slot.','每个部位只能锁定一件已购物品。'],attributes:['Insufficient attributes','属性不足'],spirit:['Insufficient Spirit','精魂不足'],mana:['Mana target missed','魔力续航不足'],dps:['A selected skill lost or tied DPS','有技能的 DPS 未提升'],ehp:['Effective HP did not rise','有效生命池未提升'],warning:['PoB warning or unmet requirements','PoB 警告或需求未满足'],skill:['Active skill unavailable','主动技能不可用'],support:['Lost a linked support','辅助技能失效'],gain:['No net gain for your goal','目标收益不足'],utility:['Set a base or modifier target for flasks and charms.','请为药剂和护符指定基底或词缀。'],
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
 catch(e){notify(error(e.message))}
 finally{delete $('notice').dataset.progress;busy=false;$('app').inert=false}
}
function reset(){
 invalidateTransfer();
 searchList=null;
 plan=null;resultIndex=0;page=1;slot=b.slots[0];input=query='';ref=null;
 const current=read('plan.'+id);
 saved=!!current;
 s=current||{goal:'balanced',league:'Standard',budget:{exalted:0,divine:0,chaos:0},minimums:{},metric:'TotalDPS',
  strict:false,ehp:false,primary:b.primary,damage:b.skills[b.primary]?[b.primary]:[],manaMode:'off',elements:75,chaos:0,limit:192,
  treeSwaps:0,treePoints:0,locked:[],rows:[],rules:{},coin:'exalted',price:1,gold:'',ssf:false};
}
let s={};
function bridgeDefaults(){
 s.scope??='all';s.bridgeCoin??='auto';s.bridgeMode??='rank';s.bridgeCap??='split'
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
 const steps=[[T('Open your character','打开角色'),T('Import your character in PoB, save, then connect here.','在 PoB 导入并保存角色，返回后点击连接。')],[T('Choose your priorities','确定提升目标'),T('Set spending limits, protect essential items and pick damage skills.','设置预算、锁定核心装备并选择输出技能。')],[T('Compare complete setups','比较整套方案'),T('Price unlocked slots in PoB and compare the whole batch in Wayfinder.','PoB 批量询价，Wayfinder 比较整套方案。')]];
 return connection()+'<section class="hero"><div class="stack"><span class="eyebrow">'+T('POE 2  /  CONNECTED','流放之路 2  /  互联版')+'</span><h1>'+T('Which upgrades are worth buying?','哪些装备值得换？')+'</h1><p>'+T('Compare gear on your own build before spending a single orb.','先在你的构筑上比较装备，再决定如何花费通货。')+'</p>'+libraryPicker()+'<div class="line">'+button('file',T('Browse XML','选择 XML'),'primary')+(!savedBuilds.length?button('refreshList',T('Refresh saves','刷新存档')):'')+'</div><small>'+T('Import your character in PoB and press Ctrl+S. Return here and click Connect to saved build. New saves appear automatically. Use Browse XML for a custom folder.','在 PoB 导入角色并按 Ctrl+S。返回后存档会自动出现，点击“连接角色存档”。自定义目录请点击“选择 XML”。')+'</small></div><div class="steps">'+steps.map(([h,t],i)=>'<div class="step"><span class="pip">'+(i+1)+'</span><div><h3>'+h+'</h3><p>'+t+'</p></div></div>').join('')+'</div></section>'
}
function skill(k){
 const x=b.skills[k];return x?x.name+(x.part!==x.name?' · '+x.part:'')+' #'+k.split('.')[0]:T('Saved skill','存档技能')
}
function stat(title,v,old){
 return '<div class="stat"><small>'+esc(title)+'</small><b>'+num(v)+'</b>'+(old!=null?'<small class="'+(v>=old?'good':'bad')+'">'+(v>=old?'+':'')+num(v-old)+'</small>':'')+'</div>'
}
function manaTime(a){let m=a.sustain;return !m?.known?'—':m.seconds==null?T('Sustained','可持续'):m.seconds.toFixed(1)+' s'}
function metrics(a,old){
 const res=['FireResistTotal','ColdResistTotal','LightningResistTotal','ChaosResist'];
 return '<div class="stats">'+['TotalEHP','Life','EnergyShield','Evasion'].map(k=>stat(label(k),a[k],old?.[k])).join('')+'</div><div class="line">'+res.map(k=>'<span class="'+(a[k]<(k==='ChaosResist'?s.chaos:s.elements)?'bad':'good')+'">'+label(k)+' '+num(a[k])+'%</span>').join(' · ')+' · '+T('Mana','魔力续航')+' '+manaTime(a)+'</div>'+
 '<small>'+T('Elemental values before caps. Mana assumes continuous primary skill use without flasks or kills.','元素抗性为上限前数值。魔力续航按连续使用主技能计算，不含药剂与击杀。')+'</small>'+
 fold(T('Defenses & requirements','防御与属性需求'),'<div class="line">'+['Str','Dex','Int'].map(k=>label(k)+' '+num(a[k])+' / '+num(a['Req'+k])).join(' · ')+'</div>'+grid(['Armour','BlockChance','PhysicalMaximumHitTaken','HitChance','SpiritUnreserved','Mana'].map(k=>stat(label(k),a[k],old?.[k])).join('')))
}
function setup(){
 const skills=Object.keys(b.skills);
 return '<section class="stack"><div class="row"><h2>'+T('Build goals','构筑目标')+'</h2>'+button('ref',T('Use a guide XML','导入攻略 XML'))+'</div>'+
 (ref?'<p>'+T('Guide targets loaded. Review them per slot. Your own skills and tree stay active.','已载入攻略目标。请逐个部位确认。仍使用自己的技能和天赋树。')+'</p>':'')+
 grid(select('goal',T('Priority','优先目标'),s.goal,['balanced','damage','defence','Life','EnergyShield','Evasion','Armour','PhysicalMaximumHitTaken','BlockChance','Mana'])+
 select('metric',T('Damage metric','伤害指标'),s.metric,[['TotalDPS',T('Hit DPS','击中 DPS')],['CombinedDPS',T('Combined DPS','综合 DPS')]])+
 select('manaMode',T('Mana sustain','魔力续航'),s.manaMode,[['off',T('Display only','仅显示')],['prefer',T('Prefer longer','优先延长')],['15','15 s'],['30','30 s'],['steady',T('No drain','无净消耗')]]))+
 (skills.length?select('primary',T('Primary skill for mana and defenses','计算续航与防御的主技能'),s.primary,skills.map(k=>[k,skill(k)]))+'<h3>'+T('Damage skills','输出技能')+'</h3><div class="line tags">'+skills.map(k=>check('damage:'+k,skill(k)+' · '+num(b.skills[k][s.metric]),s.damage.includes(k))).join('')+'</div>':'<p>'+T('No measurable skill DPS. You can still compare defenses.','未发现可计算的技能 DPS，仍可比较防御。')+'</p>')+
 check('strict',T('Require higher DPS on every checked skill. Damage priority always applies this rule.','勾选的每项技能都要提高 DPS。伤害优先时强制生效。'),s.strict||s.goal==='damage')+
 check('ehp',T('Require higher effective HP','必须提高有效生命池'),s.ehp)+
 grid(field('elements',T('Min. each element %','每项元素抗性下限 %'),s.elements)+field('chaos',T('Min. chaos res. %','混沌抗性下限 %'),s.chaos)+select('limit',T('Sets to test','测试组合数'),String(s.limit),['64','192','512']))+
 fold(T('Minimum stats & passive changes','最低属性与天赋调整'),grid(minimums.map(k=>field('minimums:'+k,label(k),s.minimums[k])).join(''))+grid(field('treeSwaps',T('Max +5 node changes','最多更改的 +5 属性节点'),s.treeSwaps)+field('treePoints',T('Available regular points','可用普通天赋点'),s.treePoints))+'<p>'+T('Zero keeps your tree fixed. Only shared nodes and directly adjacent additions are supported. Refund fees are separate.','两项均为零则不改动天赋。仅支持共用节点及直接相邻的新节点。洗点费用另计。')+'</p>')+
 fold(T('Lock equipment','锁定装备')+' · '+s.locked.length,'<div class="line tags">'+b.slots.map(k=>check('locked:'+k,label(k)+' · '+(b.equipment[k]?.name||'—'),s.locked.includes(k))).join('')+'</div>')+'</section>'+
 '<section class="stack"><div class="row"><h2>'+T('Spending limits','预算上限')+'</h2>'+check('ssf',T('Stash only / SSF','仅仓库 / 独狼模式'),s.ssf)+'</div>'+
 (s.ssf?'<p>'+T('Only offers priced at zero and already owned gear are eligible.','仅比较零价物品和已购装备。')+'</p>':
 grid(field('league',T('League in English','赛季英文名'),s.league,'text')+['exalted','divine','chaos','gold'].map(k=>field('budget:'+k,label(k),s.budget[k],'number',k==='gold'?T('Optional','可选'):'0')).join(''))+
 fold(T('Other currencies & exchange','其他通货与兑换'),grid(coins.slice(3).map(k=>field('budget:'+k,label(k),s.budget[k])).join(''))+grid(field('budget:rate',T('Exalted per Divine','每神圣石可换崇高石'),s.budget.rate)+field('budget:fee',T('Gold per exchange','每次兑换金币'),s.budget.fee))+'<p>'+T('Optional. Enter a current rate for whole Divine exchanges. A gold cap excludes unknown fees.','可选。按当前汇率兑换整颗神圣石。设定金币上限后将排除手续费未知的报价。')+'</p>'))+
 check('save',T('Remember these settings and offers in this browser for this build','在此浏览器中记住该构筑的设置与报价'),saved)+button('page',T('Find gear →','寻找装备 →'),'primary',2)+'</section>'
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
 return '<section class="stack"><div class="row"><h2>'+T('Search by budget','按预算搜索')+' · '+esc(s.league)+'</h2>'+button('all',T('Create links for unlocked slots','为未锁定部位生成链接'),'primary')+'</div>'+
 '<p>'+T('Open a link, copy offers from trade, then select the same slot below to paste. You can also use your own search.','打开链接，从交易网站复制报价，然后在下方选择相同部位进行粘贴。也可自行搜索。')+'</p>'+
 (!searchList?'':'<small>'+T('Starting price caps give the main hand and body armour twice the weight of other slots. Each currency is an alternative. Only Compare enforces the total budget.','初始价格上限中主手与胸甲各占双倍权重。每种通货都是备选，比较时才会核对总预算。')+'</small><div class="grid quick">'+searchList.map(x=>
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
 if(!r)return '<section class="stack"><h2>'+(plan?T('No matching upgrades','暂无合适的提升方案'):T('Ready to compare?','准备好比较了吗？'))+'</h2>'+explain+
 '<p>'+T('Check your budget, active offers, slot rules and minimums. Resolve warnings in the original build first.','请检查预算、有效报价、部位条件及属性下限。请先处理原构筑的警告。')+'</p><div class="line">'+button('page',T('Review goals','检查目标'),'',1)+button('page',T('Review offers','检查报价'),'',2)+button('compare',T('Compare again','重新比较'),'primary')+'</div></section>';
 const c=r.cost;
 return '<section class="stack"><div class="row"><div class="line">'+list.map((_,i)=>button('result',T('Plan ','方案 ')+(i+1),resultIndex===i?'primary':'',i)).join('')+'</div>'+button('export',T('Save PoB copy','导出 PoB 副本'))+'</div>'+
 '<div class="row"><h2>'+T('Still to buy','待购')+' · '+money(c)+'</h2><b>'+label('gold')+' '+num(c.gold)+(c.unknown?T(' + unknown fees × ',' + 未知手续费 × ')+c.unknown:'')+'</b></div>'+
 (c.exchange?'<b>'+T('Exchange first','先兑换')+' · '+num(c.exchange)+' '+label('divine')+' → '+num(c.exchange*s.budget.rate)+' '+label('exalted')+'</b>':'')+
 Object.keys(r.after).map(k=>'<div class="row tile"><b>'+esc(skill(k))+' · DPS</b><span>'+num(r.before[k])+' → '+num(r.after[k])+' <b class="'+(r.after[k]>=r.before[k]?'good':'bad')+'">'+(r.after[k]>=r.before[k]?'+':'')+((r.after[k]/r.before[k]-1)*100).toFixed(1)+'%</b></span></div>').join('')+
 metrics(r.stats,plan.baseline)+'<small>'+b.groups+T(' groups checked · ',' 组技能已检查 · ')+r.links+T(' support links retained. Confirm gem sockets and conditional buffs in game.',' 条辅助连接已保留。请在游戏中确认技能插槽及条件增益。')+'</small>'+treeAdvice(r.stats)+'</section>'+
 '<section class="stack"><h2>'+T('Shopping list','购物清单')+'</h2><p>'+T('Check the exact item, price and fee before buying. Sold removes the offer and tries alternatives. Owned locks it. Update the remaining budget in Goals.','购买前请核对物品、价格和手续费。标记已售会排除该报价并重新计算。标记已购将锁定物品，请在目标页更新剩余预算。')+'</p>'+r.ids.map(i=>entry(i,true)).join('')+explain+button('page',T('Edit offers','修改报价'),'',2)+'</section>'
}
function render(top=false){
 const opened=[...$('app').querySelectorAll('details')].map(x=>x.open);
 theme();
 document.title=T('Wayfinder · Connected','Wayfinder · 互联版');
 document.querySelector('footer').innerHTML='<div class="row"><span>0.2.0-beta.4 · '+T("This product isn’t affiliated with or endorsed by Grinding Gear Games in any way.","本产品与 Grinding Gear Games 无关联，亦未获其认可。")+'</span>'+button('quit',T('Quit Wayfinder','退出 Wayfinder'))+'</div>';
 $('app').innerHTML=editingInstall?locator():!b?start():'<section class="stack"><div class="row"><h2>'+esc(b.hero)+' · '+T('Level ','等级 ')+num(b.level)+'</h2><div class="line">'+
 (Object.keys(b.sets).length>1?select('itemset',T('Equipment set','装备组'),b.itemset,Object.entries(b.sets)):'')+
 button('changeInstall',T('Change installation','更改安装位置'))+(libraryId?button('reloadSave',T('Reload PoB save','重新读取 PoB 存档')):'')+button('close',T('Close build','关闭构筑'))+'</div></div>'+
 (b.warnings.length?'<div class="bad">'+esc(b.warnings.join(' · '))+'</div>':'')+
 (page===1?metrics(b.stats):'')+
 '<nav class="line tabbar">'+[T('Goals','目标'),T('Gear','装备'),T('Results','方案')].map((t,i)=>button('page',(i+1)+'  '+t,page===i+1?'primary':'',i+1)).join('')+'</nav></section>'+
 (page===1?setup():page===2?shopping():results());
 document.querySelectorAll('nav [data-action=page],[data-action=result]').forEach(el=>el.setAttribute('aria-pressed',String(el.classList.contains('primary'))));
 if(top)scrollTo(0,0);else $('app').querySelectorAll('details').forEach((x,i)=>x.open=!!opened[i])
}
function help(){
 $('guide').innerHTML='<div class="stack"><div class="row"><h2>'+T('Quick start','使用说明')+'</h2>'+button('dismiss','×')+'</div>'+
 [T('Open bundled PoB, import your character and press Ctrl+S. Return and connect to your save. Only open trusted files.','打开内置 PoB，导入角色后按 Ctrl+S。返回并连接角色存档。仅使用可信文件。'),
 T('Set goals and the currency you can spend. Optionally load a second build as a guide. This copies its item bases and unique names as filters.','设定目标和可用通货。也可以载入第二份构筑作参考，将其中的装备基底和暗金名称用作筛选条件。'),
 T('Gear → Copy searches to PoB. In Items → Trade for these items, select Instant buyout. Fill from Wayfinder → Price All → Copy results for Wayfinder. Back here, click Paste & optimize.','装备 → 复制搜索到 PoB。PoB 的 Items → Trade for these items 选择 Instant buyout。依次点击 Fill from Wayfinder → Price All → Copy results for Wayfinder。返回这里点击粘贴并优化。'),
 T('Compare in PoB. Plans use your original skills, tree and configuration. Damage gains are averaged by percentage. Mana and defenses use the primary skill.','用 PoB 比较方案。计算保留原有技能、天赋和配置，按各技能伤害增幅的平均值评分。续航与防御采用主技能数据。'),
 T('Save a new PoB copy to inspect the plan. Buy manually. Mark unavailable listings Sold. After purchases, mark Owned and enter the remaining budget.','导出 PoB 副本检查方案。手动购买。无法购买时标记已售。购买后标记已购，并填写剩余预算。')].map((t,i)=>'<div class="step"><span class="pip">'+(i+1)+'</span><p>'+t+'</p></div>').join('')+
 '<small>'+T('English game data required. No automated trading. One build per app session. Browser storage is optional and separate for each saved XML.','需要英文游戏数据。交易须手动完成。一次只使用一个构筑。可选浏览器存储按 XML 存档分别记录。')+'</small></div>';
 $('guide').showModal()
}
async function openBuild(xml,itemset,library=''){
 const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(xml));
 const build=await api('load',{xml,itemset,library});
 id=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('')+'.'+build.itemset;
 source=xml;libraryId=library;b=build;reset();bridgeDefaults();
 if(s.primary!==b.primary)b.stats=await api('baseline',{primary:s.primary});
 render(true)
}
async function compare(){
 const job=await api('optimize',s);
 plan=null;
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
 case 'refreshList':case 'reloadSave':case 'loadSave':case 'panel':case 'sendPlan':case 'readResults':case 'refreshSlot':return connectedAct(action,value);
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
   if(s.scope!=='all'&&s.scope!=='gear'&&s.scope!=='extras'&&(s.locked.includes(s.scope)||s.rows.some(x=>x.slot===s.scope&&x.status==='owned')))s.scope='all';
   if(s.bridgeCoin!=='auto'&&!(s.budget[s.bridgeCoin]>0))s.bridgeCoin='auto'
  }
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
  if(s.rows.length+added.length>440)throw Error('size');
  if(added.length){s.rows.push(...added);plan=null;if(!Object.keys(res.skips).length)input='';save();render()}
  notify([T('Added ','已添加 ')+added.length,reasons(res.skips),res.rows.length>added.length&&!s.ssf?T('Duplicates skipped','重复报价已跳过'):''].filter(Boolean).join(' · '))
 });
 case 'owned':case 'active':case 'remove':case 'sold':{
  const row=s.rows[index],rerun=page===3&&action==='sold';
  if(action==='owned'&&s.rows.some(y=>y.slot===row.slot&&y.status==='owned'))return notify(error('owned'));
  if(action==='owned'&&!confirm(T('Keep this item in every plan? Enter your remaining currency next.','将这件物品锁定在所有方案中？请在下一步填写剩余通货。')))return;
  if(action==='owned'||row.status==='owned'){invalidateTransfer();s.scope='all'}
  if(action==='remove')s.rows.splice(index,1);else row.status=action;
  if(action==='sold'&&row.sourceKey)for(const y of s.rows)if(y.sourceKey===row.sourceKey&&y.status==='active')y.status='sold';
  plan=searchList=null;save();page=action==='owned'?1:2;render(action==='owned');
  if(action==='owned'){
   $('app').lastElementChild.scrollIntoView({block:'start'});
   notify(T('Update your remaining budget, then compare again.','请更新剩余预算，再次比较。'))
  }
  if(rerun)return act('compare');
  break
 }
 case 'compare':return task(T('Starting PoB','启动 PoB 计算'),compare);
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
 if(part==='input'){input=v;return}
 if(part==='chooseBuild'){chosenBuild=v;manualBuild=v;return}
 if(part==='packet'){packet=v;return}
 if(part==='replaceBatch'){replaceBatch=v;return}
 if(['league','budget','goal','damage','primary','ssf','bridgeCoin','bridgeCap','bridgeMode','scope','locked','rule','filter','treePoints','treeSwaps','elements','chaos','minimums','manaMode'].includes(part)){
  if(transfer){invalidateTransfer();const box=$('packet');if(box)box.value='';if(page===2)notify(T('Filters changed. Copy new searches.','条件已更改，请重新复制搜索。'))}
 }
 if(part==='league')v=v.trim();
 if(part==='strict'&&s.goal==='damage'){el.checked=true;notify(T('Damage priority requires higher DPS for each checked skill.','伤害优先要求每项勾选技能的 DPS 都提高。'));return}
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
 if(part==='primary')return task('PoB…',async()=>{b.stats=await api('baseline',{primary:v});s.primary=v;plan=null;save();render()});
 if(el.type==='number'&&v===''){if((part==='budget'&&!['gold','fee'].includes(sub))||['elements','chaos','treeSwaps','treePoints'].includes(part))v=0}
 if(['filter','league','budget','rule','ssf','locked'].includes(part)){searchList=null;document.querySelector('.quick')?.remove()}
 if(['locked','damage'].includes(part))s[part]=v?[...s[part],sub]:s[part].filter(t=>t!==sub);
 else if(part==='rule')rule()[sub]=v;
 else if(part==='filter')rule().filters[sub]=v;
 else if(sub)s[part][sub]=v;
 else s[part]=v;
 if(part==='price'||part==='coin'){delete s.fallback;const fallback=document.querySelector('[data-key=fallback]');if(fallback)fallback.value=s.price}
 if(!['price','coin','fallback','gold','filter'].includes(part))plan=null;
 if(['league','coin','price','filter','rule','ssf'].includes(part)){query='';if($('trade'))$('trade').innerHTML=''}
 save();if(el.matches('select,[type=checkbox]'))render()
}
for(const key of ['file','ref'])$(key).onchange=e=>{
 const f=e.target.files[0];if(!f)return;e.target.value='';
 task(T('Reading PoB build…','读取 PoB 构筑…'),async()=>{
  if(f.size>5000000)throw Error('size');
  const xml=await f.text();
  if(key==='file')return openBuild(xml);
  const guide=await api('guide',{xml});
  if(!confirm(T('Replace base and unique filters with the guide’s equipped items? Review each in Gear.','使用攻略装备覆盖基底和暗金条件？请在装备页逐一确认。')))return;
  for(const k of b.slots){
   const x=guide[k];
   s.rules[k]={mod:'',filters:{},...s.rules[k],base:x?.base||'',unique:x?.unique?x.name:''}
  }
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
