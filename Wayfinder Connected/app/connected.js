let lite=false,hasBundle=false,usingBundle=false,pobVersion='',panelCode='';
let editingInstall=false,installedFolder='',installDraft='',installError='',pickerPending=false,pickerAttempt=0;
const locationHelp={
 path:['Paste an existing local folder or the full path to Path of Building-PoE2.exe.','请粘贴本机已有的文件夹路径或 Path of Building-PoE2.exe 的完整路径。'],
 wrongfolder:['This folder does not contain Path of Building-PoE2.exe. Open the folder containing the program and copy its address.','此文件夹中没有 Path of Building-PoE2.exe。请打开程序所在的文件夹并复制其地址。'],
 wrongfile:['Choose Path of Building-PoE2.exe or its folder. Shortcuts, installers and build XML files cannot be used here.','请选择 Path of Building-PoE2.exe 或其所在文件夹。此处不能使用快捷方式、安装包或构筑 XML。'],
 incomplete:['PoB files are missing. Extract the full PoB ZIP or repair the installation.','PoB 文件不完整。请完整解压 PoB 压缩包或修复安装。'],
 config:['Wayfinder could not save the installation path under Local AppData. Check folder permissions.','无法在本地应用数据目录中保存安装路径。请检查文件夹权限。'],
 picker:['Windows could not open the file picker. Paste the folder address below instead.','Windows 无法打开文件选择器。请在下方粘贴文件夹地址。'],
 timeout:['The file picker timed out. Paste the folder path or browse again.','文件选择超时。请粘贴文件夹地址或重新浏览。'],
 picking:['The Windows picker is open. Try Alt+Tab or paste a folder path below.','Windows 选择窗口已打开。可按 Alt+Tab 切换或在下方粘贴路径。'],
 cancel:['No file selected. Paste a folder path or browse again.','未选择文件。请粘贴路径或重新浏览。']
};
function locator(){
 const msg=pickerPending?'picking':installError;
 return '<section class="stack locator"><div class="row"><span class="eyebrow">WAYFINDER  /  '+T('SETUP','设置')+'</span>'+
 (ready?button('backInstall',T('Cancel','取消')):link('https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases',T('Get PoB 2','下载 PoB 2')))+'</div>'+
 (hasBundle?'<div class="line">'+button('useBundle',T('Use bundled PoB','使用内置 PoB'),'primary')+'<small>'+T('Ready to use. No folder selection needed.','已配置好，无需选择安装目录。')+'</small></div>':'')+
 '<h1>'+T('Locate Path of Building 2','选择 PoB 2 安装位置')+'</h1>'+
 (lite?'<p>'+T('Connected Lite uses your existing English PoB 2. You can also select the PoB folder from a previous full Connected download.','精简版复用电脑上的英文 PoB 2，也可选择完整互联版中的 PoB 文件夹。')+'</p>':'')+
 '<p>'+T('Open the folder containing <b>Path of Building-PoE2.exe</b> in File Explorer. Press <b>Ctrl+L</b>, then <b>Ctrl+C</b> and paste the address here.','在文件资源管理器中打开 <b>Path of Building-PoE2.exe</b> 所在的文件夹，按 <b>Ctrl+L</b>，再按 <b>Ctrl+C</b>，将地址粘贴到下方。')+'</p>'+
 '<label for="installPath">'+T('Installation folder or .exe path','安装目录或程序路径')+'<input type="text" id="installPath" spellcheck="false" autocomplete="off" maxlength="32767" value="'+esc(installDraft)+'" placeholder="C:\\Program Files\\Path of Building Community (PoE2)" aria-describedby="installMessage"></label>'+
 '<p id="installMessage" role="status" class="'+(msg&&!['cancel','picking'].includes(msg)?'bad':'note')+'">'+(msg?esc(locationHelp[msg]?T(...locationHelp[msg]):error(msg)):T('Use only a trusted PoB 2 installation. Select your character XML in the next step.','请仅使用可信的 PoB 2 安装目录。下一步再选择角色 XML 存档。'))+'</p>'+
 '<div class="line">'+button('savePath',T('Use this location','使用此路径'),'primary')+
 '<button type="button" data-action="browse" '+(pickerPending?'disabled':'')+'>'+T(pickerPending?'Waiting for Windows…':'Browse for .exe',pickerPending?'等待选择…':'浏览 .exe 文件')+'</button></div>'+
 '<small>'+T('If you only have a desktop shortcut, right-click it and choose Open file location.','只有桌面快捷方式时，右键点击快捷方式，选择“打开文件所在的位置”。')+'</small></section>'
}
async function saveLocation(useBundle=false){
 if(busy)return;
 const path=installDraft.trim();
 if(!useBundle&&!path){installError='path';render();$('installPath').focus();return}
 if(b&&!saved&&s.rows.length&&!confirm(T('Switching PoB closes this build and clears unsaved offers. Continue?','切换 PoB 将关闭当前构筑并清除未保存的报价。继续吗？')))return;
 ++pickerAttempt;pickerPending=false;installError='';
 await task(T('Checking installation…','检查安装目录…'),async()=>{
  try{
   await api('location',{path,useBundle});
   if(b){invalidateTransfer();source=input=query=id=libraryId='';b=ref=plan=null;s={};page=1}
   editingInstall=false;installDraft='';
   await detectConnection()
  }catch(e){editingInstall=true;installError=e.message;render()}
 })
}
async function pickLocation(){
 if(busy||pickerPending)return;
 const attempt=++pickerAttempt,initial=installDraft;
 pickerPending=true;installError='';render();
 try{
  const {path}=await api('browse');
  if(attempt!==pickerAttempt)return;
  pickerPending=false;
  if(path&&initial===installDraft){installDraft=path;return saveLocation()}
  if(!path)installError='cancel'
 }catch(e){if(attempt!==pickerAttempt)return;pickerPending=false;installError=e.message}
 render()
}
document.addEventListener('input',e=>{if(e.target.id==='installPath'){installDraft=e.target.value;installError=''}});
document.addEventListener('keydown',e=>{if(e.target.id==='installPath'&&e.key==='Enter'&&!e.isComposing){e.preventDefault();saveLocation()}});
let panelState='unsupported',savedBuilds=[],libraryId='',chosenBuild='',transfer=null,packet='',report=null,replaceBatch=true;
function panelOK(){return ['existing','installed'].includes(panelState)}
function connection(){
 if(!ready)return '';
 const ok=panelOK(),undo=panelState==='installed',install=['original','upgrade'].includes(panelState);
 const reason={
  missing:T('PoB was found, but Classes/TradeQuery.lua is missing. Extract all files or choose another folder.','已找到 PoB，但缺少 Classes/TradeQuery.lua。请完整解压或选择其他安装目录。'),
  unreadable:T('PoB was found. Wayfinder could not read its trade panel. Check folder permissions or switch copies.','已找到 PoB，但无法读取交易面板。请检查目录权限或切换版本。'),
  unsupported:T('PoB was found. This trade panel differs from the supported 0.27.0 and 0.28.0 versions. It was left unchanged.','已找到 PoB。此交易面板与支持的 0.27.0 和 0.28.0 版本不同，未修改文件。')
 };
 return '<section class="stack"><div class="row"><h2>'+T('PoB found','已找到 PoB')+' '+esc(pobVersion)+(usingBundle?T(' · Bundled',' · 内置版'):'')+'</h2><span class="chip">'+(ok?T('Price All ready','已连接 Price All'):install?(panelState==='upgrade'?T('Update available','有更新'):T('Stock panel','原版面板')):T('Manual mode','手动模式'))+'</span></div>'+
 '<small class="locationPath">'+esc(installedFolder)+'</small>'+
 '<p>'+esc(reason[panelState]||(install?T('Close PoB first. Wayfinder keeps a backup of the trade panel and adds the three Wayfinder buttons.','请先关闭 PoB。Wayfinder 会备份交易面板并添加三个按钮。'):usingBundle?T('Open this copy, sign in through PoB and save your character. Keep your other PoB installations if you like.','请打开此版本，在 PoB 中登录并保存角色。可以保留原先安装的 PoB。'):T('Use this PoB installation for pricing and open the same build in both apps.','请用此版本询价，并在两个程序中打开同一个构筑。')))+'</p>'+
 '<div class="line">'+
 (usingBundle?button('openBundle',T('Open bundled PoB','打开内置 PoB'),'primary'):hasBundle?button('useBundle',T('Use bundled PoB','使用内置 PoB'),ok?'':'primary'):'')+
 (install||undo?button('panel',install?(panelState==='upgrade'?T('Update Price All','更新 Price All'):T('Enable Price All','启用 Price All')):T('Restore original panel','还原原版面板'),install&&!hasBundle?'primary':'',install?'enable':'undo'):'')+
 button('changeInstall',T('Change installation','更改安装位置'))+button('recheck',T('Recheck','重新检查'))+'</div>'+
 (panelCode&&!ok&&!install?'<small>'+T('Panel ID for support','面板诊断编号')+' · '+esc(panelCode)+'</small>':'')+
 (panelState==='existing'&&!usingBundle?'<small>'+T('Existing panel detected. Its original installer handles removal.','检测到已有面板。请用原安装工具还原。')+'</small>':'')+
 (hasBundle?fold(T('Already have PoB? Keep or remove the old copy','已安装 PoB？保留或移除旧版'),'<p>'+T('You can keep both copies. Close the old one before trading. Copy your XML files from Documents → Path of Building (PoE2) → Builds or the old portable Builds folder to a safe backup. Open and verify a copy in the bundled PoB first.','可以保留两个版本。交易前先退出旧版。将文档 → Path of Building (PoE2) → Builds 或旧便携版 Builds 中的 XML 另存备份，先用内置版验证副本。')+'</p><p>'+T('To remove it after verification, go to Windows Settings → Apps → Installed apps → select the old PoB 2 → Uninstall. For an old portable copy, archive its folder. Keep your backups and never share Settings.xml.','确认无误后可选卸载旧版。Windows 设置 → 应用 → 已安装的应用 → 选择旧 PoB 2 → 卸载。旧便携版可归档文件夹。请保留备份，勿分享 Settings.xml。')+'</p>'):'')+'</section>'
}
function libraryPicker(){
 if(!ready||!savedBuilds.length)return '';
 return '<div class="stack">'+select('chooseBuild',T('Saved characters · newest first','角色存档 · 最新优先'),chosenBuild,savedBuilds.map(x=>[x.id,x.name+' · '+(x.origin==='Portable'?T('Portable','便携版'):T('Documents','文档'))]))+
 '<div class="line">'+button('loadSave',T('Connect to saved build','连接角色存档'),'primary')+button('refreshList',T('Refresh list','刷新列表'))+'</div></div>'
}
let manualBuild='',scanningSaves=false,libraryGeneration=0;
function setLibrary(files){
 savedBuilds=files;
 if(!files.some(x=>x.id===manualBuild))manualBuild='';
 chosenBuild=manualBuild||files[0]?.id||''
}
function onSaveScreen(){
 return ready&&!b&&!editingInstall&&!busy&&!document.hidden&&$('app')&&!$('guide').open
}
async function scanSaves(){
 if(!onSaveScreen()||scanningSaves)return;
 const generation=libraryGeneration;
 scanningSaves=true;
 try{
  const files=await api('library');
  if(!onSaveScreen()||generation!==libraryGeneration||document.activeElement?.dataset.key==='chooseBuild')return;
  if(JSON.stringify(savedBuilds)===JSON.stringify(files))return;
  setLibrary(files);
  render()
 }catch{/* Keep the last good list. The refresh button retries explicitly. */}
 finally{scanningSaves=false}
}
window.addEventListener('focus',scanSaves);
document.addEventListener('visibilitychange',scanSaves);
setInterval(scanSaves,5000);
async function detectConnection(){
 ++libraryGeneration;
 const st=await api('status');lite=!!st.lite;if(installedFolder!==st.folder)manualBuild='';ready=st.ready;panelState=st.panel;installedFolder=st.folder||'';
 hasBundle=st.hasBundle;usingBundle=st.usingBundle;pobVersion=st.pobVersion;panelCode=st.panelCode;
 if(ready){
  try{setLibrary(await api('library'))}catch{setLibrary([])}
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

 const funded=coins.filter(k=>Number(s.budget[k])>0||k==='exalted'&&s.budget.rate>0&&s.budget.divine>0);
 const choices=[['auto',T('Mix from wallet','按预算分配')],...funded];
 const controls=grid(
 select('bridgeCoin',T('Search currency','搜索通货'),s.bridgeCoin,choices)+
 select('bridgeMode',T('Search order','搜索顺序'),s.bridgeMode,[['rank',T('Prioritize useful stats','优先实用属性')],['cheap',T('Lowest price','价格最低')]])+
 select('bridgeCap',T('Price per slot','单件价格上限'),s.bridgeCap,[['smart',T('Full budget + cheaper options','完整预算 + 低价备选')],['split',T('Share the budget','分摊预算')],['full',T('Up to full wallet','最高可用全部预算')]]));
 const manual='<details class="manual"><summary>'+T('Slot filters, imported offers & manual entry','部位筛选、导入报价与手动添加')+' · '+s.rows.length+'</summary>'+market()+'</details>';
 const compareButton=s.rows.some(x=>x.status!=='sold')?button('compare',T('Compare current offers','比较现有报价')):'';
 if(!transfer)return '<section class="stack"><div class="row"><h2>'+T('Send searches to PoB','发送搜索到 PoB')+'</h2><span class="chip">'+esc(s.league)+' · '+esc(money(s.budget))+'</span></div>'+
 fold(T('Search currency, price caps & sorting','搜索通货、价格上限与排序'),
  controls+check('mixGaps',T('Try less represented currencies on repeat mixed searches','重复混合搜索优先补齐其他通货报价'),s.mixGaps)+'<small>'+T('By default each slot can use the full budget. Extra searches also look for cheaper options. Only the combined purchase must fit your wallet.','默认每件都可使用全部预算，并补搜低价备选。最终整套花费必须在预算内。')+'</small>')+
 '<div class="line">'+button('sendPlan',T('Copy searches to PoB →','复制搜索到 PoB →'),'primary')+compareButton+button('page',T('Edit budget','调整预算'),'',1)+'</div>'+recap()+'</section>'+manual;
 return '<section class="stack" id="handoff"><div class="row"><span class="chip">'+esc(s.league)+' · '+transfer.passes+T(' searches · up to ',' 次搜索 · 最多 ')+transfer.maxOffers+T(' offers',' 条报价')+'</span>'+button('editSelection',T('Edit slots','修改部位'))+'</div>'+
 '<h2>'+(usingBundle?T('Switch to the bundled PoB','切换到内置 PoB'):T('Switch to your selected PoB','切换到所选 PoB'))+'</h2>'+
 (transfer.manual?'<p>'+T('First copy this text with Ctrl+C.','请先按 Ctrl+C 复制下方文字。')+'</p><textarea id="wire" readonly>'+esc(transfer.wire)+'</textarea>':'<b class="good">'+T('✓ Searches copied. Keep the clipboard unchanged.','✓ 已复制搜索，请勿覆盖剪贴板。')+'</b>')+
  (transfer.missing.length?'<p class="bad">'+T('Choose a base or unique below','请在下方选择基底或暗金')+' · '+esc(transfer.missing.map(label).join(', '))+'</p>':'')+
  (transfer.measured?'<small>'+T('PoB tested modifier changes on your build. Search weights help find offers. DPS only ranks eligible plans by the weighted damage gain of your chosen skills.','已用 PoB 测试你的构筑对词缀的反应。搜索权重用于查找报价。仅 DPS 模式按所选技能的加权伤害提升排列合规方案。')+'</small>':'')+
  fold(T('First pass · caps and top weights per stat point','首轮搜索 · 价格上限与每点属性权重'),transfer.chosen.map(x=>'<div class="row"><span>'+esc(label(x.slot)+' '+x.target)+'</span><b>'+esc(money({[x.coin]:x.cap}))+'</b></div>'+ (x.priorities?.length?'<small>'+esc(x.priorities.join(' · '))+'</small>':'')).join(''))+
 '<p>'+T('Open Items → Trade for these items. Check the same build and league. Sign in and select Instant buyout. Click these three buttons in PoB in order.','打开 Items → Trade for these items。核对构筑和赛季，登录并选择 Instant buyout。依次点击 PoB 中的三个按钮。')+'</p>'+
 '<div class="handoff">'+['Fill from Wayfinder','Price All','Copy results for Wayfinder'].map((x,i)=>'<div><span class="pip">'+(i+1)+'</span><b>'+x+'</b></div>').join('')+'</div>'+
 '<small>'+T('Wait for Price All to finish before copying results.','请等 Price All 完成后再复制结果。')+'</small>'+
 '<div class="line">'+button('sendPlan',T('Copy searches again','重新复制搜索'))+'</div></section>'+
 '<section class="stack"><h2>'+T('Back in Wayfinder','返回 Wayfinder')+'</h2>'+
 '<div class="line">'+button('readResults',T('Paste & optimize →','粘贴并优化 →'),'primary')+compareButton+'</div>'+
  check('replaceBatch',T('Refresh matching slots and currencies. Keep owned and sold items.','刷新对应部位与通货，保留已购和已售记录。'),replaceBatch)+
  '<textarea id="packet" rows="2" data-key="packet" placeholder="'+T('Or press Ctrl+V here, then Paste & optimize','也可在此按 Ctrl+V，再点击粘贴并优化')+'">'+esc(packet)+'</textarea>'+
 recap()+'</section>'+manual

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
  if(!confirm(msg+'\n\n'+installedFolder))return;
  return task('PoB…',async()=>{
   panelState=await api('panel',{operation:value,confirm:'TradeQuery.lua',folder:installedFolder,panelCode});invalidateTransfer();await detectConnection();notify(T('Reopen PoB to apply the change.','请重新打开 PoB 使更改生效。'))
  })
 }
 case 'refreshSlot':s.scope=value;plan=searchList=null;page=2;invalidateTransfer();save();render(true);return;
 case 'sendPlan':return task(T('Testing modifiers in PoB…','正在用 PoB 测试词缀…'),async()=>{
  if(!unlocked().some(inScope))throw Error('empty');
  invalidateTransfer();
  transfer=await api('prepare',s);
  try{await navigator.clipboard.writeText(transfer.wire)}catch{transfer.manual=true}
  render(true);if($('wire'))$('wire').select();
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
  if(!res.added){document.querySelector('#packet')?.scrollIntoView({block:'center'});notify(T('No new matching offers. Review the import summary.','无符合条件的新报价。请查看导入摘要。'));return}
  transfer=null;render();await compare()
 })
 }
}

function externalSetup(){
 const ok=panelOK(),stock=['original','upgrade'].includes(panelState);
 const saves='<div class="stack">'+libraryPicker()+'<div class="line">'+button('file',T('Browse XML','选择 XML'))+(!savedBuilds.length?button('refreshList',T('Refresh saves','刷新存档')):'')+'</div></div>';
 if(!stock&&!ok)return connection()+saves;
 const installButtons='<div class="line">'+button('changeInstall',T('Change installation','更改安装位置'))+button('recheck',T('Recheck','重新检查'))+
 (hasBundle?button('useBundle',T('Use bundled PoB','使用内置 PoB')):'')+'</div>';
 return '<section class="stack welcome"><div class="row"><span class="eyebrow">WAYFINDER / CONNECTED'+(lite?' LITE':'')+'</span><span class="chip">PoB '+esc(pobVersion)+' · '+(ok?T('Price All ready','已连接 Price All'):(panelState==='upgrade'?T('Update available','有更新'):T('Stock panel','原版面板')))+'</span></div>'+
 '<h1>'+ (stock?T('Connect your installed PoB','连接已安装的 PoB'):T('Connect your character','连接角色存档'))+'</h1>'+
 '<small class="locationPath">'+esc(installedFolder)+'</small>'+
 (stock?'<p>'+T('Close PoB first. Wayfinder keeps a backup of Classes/TradeQuery.lua and adds these three buttons. Your builds stay where they are.','先关闭 PoB。Wayfinder 将备份 Classes/TradeQuery.lua 并添加以下三个按钮。存档位置不变。')+'</p>'+
 '<div class="handoff"><div>Fill from Wayfinder</div><div>Price All</div><div>Copy results for Wayfinder</div></div>'+
 '<div>'+button('panel',(panelState==='upgrade'?T('Update Price All','更新 Price All'):T('Enable Price All','启用 Price All')),'primary','enable')+'</div>'+
 '<small>'+T('After enabling, reopen the same PoB. If an update resets the buttons, click Recheck.','启用后请重新打开同一份 PoB。若更新后按钮消失，请点击重新检查。')+'</small>'+
 installButtons+fold(T('Continue without modifying PoB · manual entry','保留原版 PoB · 手动添加报价'),saves):
 '<p>'+T('Open this copy of PoB. Import or open your character, check your gear and skills, then press Ctrl+S. Choose the same save below.','请打开上方路径的 PoB。导入或打开角色，核实装备与技能，按 Ctrl+S 保存，在下方选择同一存档。')+'</p>'+
 saves+installButtons+
 (panelState==='installed'?fold(T('Undo the trade panel change','还原交易面板'),'<p>'+T('Close PoB, then restore the verified backup for this installation.','关闭 PoB，然后还原这份安装的已校验备份。')+'</p>'+button('panel',T('Restore original PoB panel','还原原版面板'),'','undo')):
 '<small>'+T('This copy already has the three buttons. No changes needed.','此版本已有三个按钮，无需修改。')+'</small>'))+'</section>'
}
