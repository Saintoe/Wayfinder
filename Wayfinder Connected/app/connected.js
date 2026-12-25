let panelState='unsupported',savedBuilds=[],libraryId='',chosenBuild='',transfer=null,packet='',report=null,replaceBatch=true;
function panelOK(){return ['existing','installed'].includes(panelState)}
function connection(){
 if(!ready)return '';
 const ok=panelOK(),undo=panelState==='installed',install=panelState==='original';
 return '<section class="stack"><div class="row"><h2>'+T('PoB connection','PoB 连接')+'</h2><span class="chip">'+(ok?T('Price All ready','已连接 Price All'):install?T('Stock PoB','原版 PoB'):T('Manual mode','手动模式'))+'</span></div>'+
 '<p>'+T(ok?'Open this same character in PoB before pricing. The connection uses a search plan and one batch of results on your clipboard.':install?'Optional. Close PoB first. Enabling Price All backs up Classes/TradeQuery.lua and adds three buttons to the trade window. You can undo it here.':'Unrecognized PoB panel. No files changed. Use manual offers or choose a compatible PoB 2 installation.',
 ok?'请先在 PoB 中打开同一角色。通过剪贴板发送一份搜索计划，再将整批结果传回。':install?'可选。请先关闭 PoB。启用 Price All 会备份 Classes/TradeQuery.lua 并在交易窗口添加三个按钮。可在此撤销。':'无法识别 PoB 交易面板。未修改文件。请使用手动报价或选择兼容的 PoB 2。')+'</p>'+
 (install||undo?'<div class="line">'+button('panel',install?T('Enable Price All','启用 Price All'):T('Restore original PoB panel','还原 PoB 原版面板'),install?'primary':'',install?'enable':'undo')+'</div>':'')+
 (panelState==='existing'?'<small>'+T('Using an existing panel. Its original installer handles removal.','正在使用已有的面板。请通过原安装程序还原。')+'</small>':'')+'</section>'
}
function libraryPicker(){
 if(!ready||!savedBuilds.length)return '';
 return '<div class="stack">'+select('chooseBuild',T('Saved characters · newest first','角色存档 · 最新优先'),chosenBuild,savedBuilds.map(x=>[x.id,x.name]))+
 '<div class="line">'+button('loadSave',T('Connect to saved build','连接角色存档'),'primary')+button('refreshList',T('Refresh list','刷新列表'))+'</div></div>'
}
async function detectConnection(){
 const st=await api('status');ready=st.ready;panelState=st.panel;
 if(ready){
  savedBuilds=await api('library');
  if(!savedBuilds.some(x=>x.id===chosenBuild))chosenBuild=savedBuilds[0]?.id||''
 }
 render()
}
function invalidateTransfer(){transfer=null;packet='';report=null}
function recap(){
 if(!report)return '';
 return '<div class="tile"><b>'+T('New offers','新报价')+' · '+report.added+'</b>'+
 (report.unknown&&s.budget.gold!==''&&s.budget.gold!=null?'<p class="bad">'+report.unknown+T(' prices lack a gold fee. Enter the fees under Gear or clear the optional gold cap.',' 条报价缺少金币手续费。请在装备页面填写手续费或移除可选的金币上限。')+'</p>':'')+
 (report.missing.length?'<p>'+T('No usable offers','无可用报价')+' · '+esc(report.missing.map(label).join(', '))+'</p>':'')+
 (Object.keys(report.skips).length?'<small>'+reasons(report.skips)+'</small>':'')+'</div>'
}
function shopping(){
 if(s.ssf)return market();
 if(!panelOK())return connection()+market();
 const options=b.slots.filter(k=>!s.locked.includes(k)&&!s.rows.some(x=>x.slot===k&&x.status==='owned'));
 const funded=coins.filter(k=>Number(s.budget[k])>0||k==='exalted'&&s.budget.rate>0&&s.budget.divine>0);
 const choices=[['auto',T('Mix from wallet','按预算分配')],...funded];
 const controls=grid(select('scope',T('Slots to price','搜索范围'),s.scope,[['all',T('All unlocked','全部未锁定部位')],['gear',T('Main equipment','主要装备')],['extras',T('Flasks, charms & jewels','药剂、护符及珠宝')],...options])+
 select('bridgeCoin',T('Search currency','搜索通货'),s.bridgeCoin,choices)+
 select('bridgeMode',T('Search order','搜索顺序'),s.bridgeMode,[['rank',T('Prioritize useful stats','优先实用属性')],['cheap',T('Lowest price','价格最低')]])+
 select('bridgeCap',T('Price per slot','单件价格上限'),s.bridgeCap,[['split',T('Share the budget','分摊预算')],['full',T('Up to full wallet','最高可用全部预算')]]));
 return '<section class="stack"><div class="row"><h2>'+T('Price gear in PoB','在 PoB 中批量询价')+'</h2><span class="chip">'+esc(s.league)+' · '+esc(money(s.budget))+'</span></div>'+
 controls+'<small>'+T('One currency per row. Mixed searches prioritize Divines for the weapon and body armour. Useful stats favors resistance and life where appropriate. Use the filters below for damage mods, special bases or uniques.','每行使用一种通货。混合模式优先将神圣石用于武器和胸甲。实用属性优先考虑抗性和生命。可在下方设置伤害词缀、指定基底或暗金条件。')+'</small>'+
 '<div class="step"><span class="pip">1</span><div class="stack"><div class="line">'+button('sendPlan',T('Copy searches to PoB','复制搜索到 PoB'),'primary')+button('page',T('Edit budget','调整预算'),'',1)+'</div>'+
 (transfer?'<b class="good">'+transfer.chosen.length+T(' searches ready',' 个搜索已准备好')+'</b>'+
 (transfer.missing.length?'<p class="bad">'+T('Choose a base or unique below','请在下方选择基底或暗金')+' · '+esc(transfer.missing.map(label).join(', '))+'</p>':'')+
 fold(T('Check search caps','核对价格上限'),transfer.chosen.map(x=>'<div class="row"><span>'+esc(label(x.slot)+' '+x.target)+'</span><b>'+esc(money({[x.coin]:x.cap}))+'</b></div>').join(''))+
 (transfer.manual?'<p>'+T('Select this text and press Ctrl+C.','选中下方文字并按 Ctrl+C。')+'</p><textarea id="wire" readonly>'+esc(transfer.wire)+'</textarea>':''):'')+'</div></div>'+
 '<div class="step"><span class="pip">2</span><div><h3>PoB · Items → Trade for these items</h3><p>'+T('Use the same build, tree and league. Sign in through PoB. Select Instant buyout. Click the buttons in order, leaving the panel open until it finishes.','在 PoB 打开相同构筑、天赋树与赛季，登录后选择 Instant buyout。按顺序点击以下按钮，保持交易窗口开启直到完成。')+'</p><b>Fill from Wayfinder → Price All → Copy results for Wayfinder</b></div></div>'+
 '<div class="step"><span class="pip">3</span><div class="stack"><h3>'+T('Bring back all offers','导入整批报价')+'</h3><div class="line">'+button('readResults',T('Paste & optimize','粘贴并优化'),'primary')+
 (s.rows.length?button('compare',T('Compare current offers','比较现有报价')):'')+'</div>'+
 check('replaceBatch',T('Refresh matching slots and currencies. Keep owned and sold items.','刷新对应部位与通货，保留已购和已售记录。'),replaceBatch)+
 '<textarea id="packet" rows="2" data-key="packet" placeholder="'+T('Or press Ctrl+V here, then Paste & optimize','也可在此按 Ctrl+V，再点击粘贴并优化')+'">'+esc(packet)+'</textarea>'+
 '<small>'+T('If PoB omits gold fees, fill them in below before setting a gold limit. Flasks and charms use the same base and improved recovery, duration, charge or quality rolls unless you specify a target.','若 PoB 缺少金币手续费，请在下方补填再设置金币上限。未指定目标时，药剂与护符按相同基底的恢复、持续时间、充能或品质提升筛选。')+'</small></div></div>'+
 recap()+'</section><details class="manual"><summary>'+T('Slot filters, imported offers & manual entry','部位筛选、导入报价与手动添加')+' · '+s.rows.length+'</summary>'+market()+'</details>'
}
function connectedAct(action,value){
 switch(action){
 case 'refreshList':return task('PoB…',detectConnection);
 case 'reloadSave':case 'loadSave':return task('PoB…',async()=>{
  const k=action==='reloadSave'?libraryId:chosenBuild;
  if(b&&!saved&&s.rows.length&&!confirm(T('Reload the saved build and discard unsaved offers?','重新读取角色并放弃未保存的报价？')))return;
  await openBuild(await api('read',{library:k}),undefined,k)
 });
 case 'panel':{
  const msg=value==='enable'?T('Close PoB. Back up and modify Classes/TradeQuery.lua in your selected installation?','请关闭 PoB。确定备份并修改所选安装目录中的 Classes/TradeQuery.lua 吗？'):T('Close PoB. Restore the verified original TradeQuery.lua?','请关闭 PoB。确认恢复已验证的原始 TradeQuery.lua 吗？');
  if(!confirm(msg))return;
  return task('PoB…',async()=>{
   panelState=await api('panel',{operation:value,confirm:'TradeQuery.lua'});invalidateTransfer();render();notify(T('Reopen PoB to apply the change.','请重新打开 PoB 使更改生效。'))
  })
 }
 case 'refreshSlot':s.scope=value;s.bridgeCoin='auto';page=2;invalidateTransfer();save();render(true);return;
 case 'sendPlan':return task('PoB…',async()=>{
  invalidateTransfer();
  transfer=await api('prepare',s);
  try{await navigator.clipboard.writeText(transfer.wire)}catch{transfer.manual=true}
  render();if($('wire'))$('wire').select();
  notify(transfer.manual?T('Press Ctrl+C to copy the plan.','请按 Ctrl+C 复制计划。'):T('Copied. Click Fill from Wayfinder in PoB.','已复制。请在 PoB 中点击 Fill from Wayfinder。'))
 });
 case 'readResults':return task(T('Importing offers…','导入报价…'),async()=>{
  if(!transfer)throw Error('mismatch');
  let text=packet.trim();
  if(!text)try{text=await navigator.clipboard.readText()}catch{$('packet')?.focus();throw Error('packet')}
  if(!text.trim().startsWith('WFPICKS:'))throw Error('packet');
  const res=await api('collect',{...s,packet:text,replace:replaceBatch});
  report={added:res.added,missing:res.missing,skips:res.skips,unknown:res.rows.filter(x=>x.status==='active'&&x.price&&x.gold==null).length};
  packet='';plan=null;s.rows=res.rows;save();render();
  if(!res.added){notify(T('No new matching offers. Review the import summary.','无符合条件的新报价。请查看导入摘要。'));return}
  await compare()
 })
 }
}
