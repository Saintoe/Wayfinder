const attrNames={Str:'Strength',Dex:'Dexterity',Int:'Intelligence'};
function changeName(c){
 return (c.src?label(c.src)+' → ':T('Add ','新增 '))+label(c.dst)+' (+5)'
}
class PassiveChanges extends HTMLElement {
 connectedCallback(){
  this.tree=b.passiveMap;
  const nodes=new Map(this.tree.nodes.map(n=>[n.id,n]));
  this.steps=[...this.querySelectorAll('[data-step]')];
  this.routes=this.steps.map(btn=>this.tree.paths[btn.dataset.node].map(id=>nodes.get(id)));
  this.canvas=this.querySelector('.branchCanvas');
  this.toggle=this.querySelector('.branchToggle');
  this.index=0;this.overview=false;
  this.onclick=e=>{
   const button=e.target.closest('[data-step],.branchToggle');
   if(!button)return;
   e.stopPropagation();
   if(button===this.toggle)this.overview=!this.overview;
   else{this.index=+button.dataset.step;this.overview=false}
   this.draw();
   const btn=this.steps[this.index],list=btn.parentElement;
   const offset=btn.getBoundingClientRect().top-list.getBoundingClientRect().top;
   if(offset<0||offset+btn.offsetHeight>list.clientHeight)list.scrollTop+=offset-4;
   if(button.classList.contains('branchPin'))btn.focus({preventScroll:true})
  };
  this.observer=new ResizeObserver(()=>this.draw());
  this.observer.observe(this.canvas);
  this.draw()
 }
 disconnectedCallback(){this.observer?.disconnect()}
 draw(){
  this.canvas.classList.toggle('overview',this.overview);
  const w=this.canvas.clientWidth,h=this.canvas.clientHeight;
  if(!w||!h)return;
  const route=this.routes[this.index],start=route[0],target=route.at(-1),full=this.overview;
  this.toggle.textContent=full?T('Zoom to change','查看改动'):T('Show allocated tree','查看已分配天赋');
  this.querySelector('.branchControls span').textContent=full?T('Allocated tree','已分配天赋'):T('Shared node #','共用节点 #')+target.id;
  this.steps.forEach((btn,i)=>btn.setAttribute('aria-pressed',String(i===this.index)));
  const all=this.tree.nodes;
  const region=full?[...all.filter(n=>n.active),...this.routes.flat()]:route;
  const xs=region.map(n=>n.x),ys=region.map(n=>n.y);
  const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
  const pad=full?32:55;
  const scale=Math.min(.38,(w-2*pad)/Math.max(1,right-left),(h-2*pad)/Math.max(1,bottom-top));
  if(scale<=0)return;
  const xy=new Map(all.map(n=>[n.id,[w/2+(n.x-(left+right)/2)*scale,h/2+(n.y-(top+bottom)/2)*scale]]));
  const pathIds=route.map(n=>n.id),inPath=new Set(pathIds);
  const edgeKey=(i,j)=>Math.min(i,j)+'-'+Math.max(i,j);
  const focus=new Set(pathIds.slice(1).map((id,i)=>edgeKey(id,pathIds[i])));
  const active=new Set(all.filter(n=>n.active).map(n=>n.id));
  const paths={context:'',allocated:'',focus:''};
  for(const [i,j,arc] of this.tree.links){
   const [x,y]=xy.get(i),[u,v]=xy.get(j);
   const kind=focus.has(edgeKey(i,j))?'focus':active.has(i)&&active.has(j)?'allocated':'context';
   if(full&&kind==='context')continue;
   const r=Math.abs(arc)*scale;
   const curve=r?'A'+r+' '+r+' 0 0 '+(arc<0?1:0)+' ':'L';
   paths[kind]+='M'+x+' '+y+curve+u+' '+v
  }
  let svg=Object.entries(paths).map(([type,d])=>'<path class="'+type+'" d="'+d+'"/>').join('');
  const visible=all.filter(n=>{
   const [x,y]=xy.get(n.id);
   return x>=-12&&x<=w+12&&y>=-12&&y<=h+12&&(!full||n.active||inPath.has(n.id))
  });
  for(const n of visible){
   const [x,y]=xy.get(n.id);
   const type=inPath.has(n.id)?'focus':n.active?'allocated':'context';
   const r=full?(n.major?3.6:2.2):n.major?10:type==='focus'?7:5;
   svg+='<circle class="'+type+'" cx="'+x+'" cy="'+y+'" r="'+r+'"><title>'+esc(n.name)+' · #'+n.id+(n.active?T(' · Allocated',' · 已分配'):T(' · Unallocated',' · 未分配'))+'</title></circle>'
  }
  if(!full&&start!==target){
   const [x,y]=xy.get(start.id);
   const width=Math.min(w-12,start.name.length*7.7+22);
   const cx=Math.min(w-width/2-6,Math.max(width/2+6,x));
   const score=cy=>visible.reduce((cost,n)=>{
    const [u,v]=xy.get(n.id);
    return cost+(Math.abs(u-cx)<width/2+10&&Math.abs(v-cy)<23?(inPath.has(n.id)?10:1):0)
   },0);
   const away=xy.get(route[1].id)[1]<y?33:-33;
   const cy=score(y+away)<=score(y-away)+2?y+away:y-away;
   svg+='<circle class="origin" cx="'+x+'" cy="'+y+'" r="5"/>'+
    '<rect class="anchorBox" x="'+(cx-width/2)+'" y="'+(cy-13)+'" width="'+width+'" height="26" rx="9"/>'+
    '<text x="'+cx+'" y="'+(cy+4.5)+'" text-anchor="middle">'+esc(start.name)+'</text>';
  }
  const caption=this.steps[this.index].innerText.replaceAll('\n',' ');
  this.canvas.innerHTML='<svg role="img" aria-label="'+esc((full?T('Allocated tree','已分配天赋'):T('Branch from ','起始节点 ')+start.name)+' · '+caption)+'" viewBox="0 0 '+w+' '+h+'">'+svg+'</svg>';
  // Numbered HTML pins stay legible as the tree scales. The step buttons also
  // provide keyboard access when several changes sit on neighbouring nodes.
  const placed=[];
  this.routes.forEach((branch,i)=>{
   if(!full&&i!==this.index)return;
   const [u,v]=xy.get(branch.at(-1).id);
   let x=u,y=v;
   // Separate adjacent pins in the overview, keeping a line to the true node.
   if(full){
    const free=(a,b)=>a>14&&b>14&&a<w-14&&b<h-14&&placed.every(([p,q])=>Math.hypot(a-p,b-q)>27);
    for(let j=0;!free(x,y)&&j<120;j++){
     const angle=j*2.4,r=8*Math.sqrt(j+1);
     x=u+r*Math.cos(angle);y=v+r*Math.sin(angle)
    }
    placed.push([x,y]);
    if(x!==u)this.canvas.querySelector('svg').insertAdjacentHTML('beforeend','<line x1="'+u+'" y1="'+v+'" x2="'+x+'" y2="'+y+'" stroke="var(--accent)" stroke-width="1.5"/>')
   }
   const pin=document.createElement('button');
   pin.type='button';pin.className='branchPin';pin.dataset.step=i;
   pin.style.left=x+'px';pin.style.top=y+'px';pin.textContent=i+1;
   pin.setAttribute('aria-pressed',String(i===this.index));
   pin.title=this.steps[i].innerText.replaceAll('\n',' ')+' · #'+branch.at(-1).id;
   pin.setAttribute('aria-label',pin.title);
   this.canvas.append(pin)
  });
 }
}
customElements.define('wf-passive-tree',PassiveChanges);
function changeGraph(changes){
 const tree=b.passiveMap;
 const nodes=new Map((tree?.nodes||[]).map(n=>[n.id,n]));
 if(!changes.every(c=>tree?.paths?.[c.node]?.length&&tree.paths[c.node].every(id=>nodes.has(id)))){
  return '<p>'+T('Tree map unavailable for this save.','该存档无法显示天赋图。')+'</p><ol>'+changes.map(c=>'<li><b>'+esc(changeName(c))+'</b><br>'+esc(c.route)+'</li>').join('')+'</ol>';
 }
 const list=changes.map((c,i)=>{
  const first=nodes.get(tree.paths[c.node][0]);
  return '<button type="button" data-step="'+i+'" data-node="'+c.node+'" aria-pressed="'+(i===0)+'"><span>'+(i+1)+'</span><div><b>'+esc(changeName(c))+'</b><small>'+esc(first.name)+'</small></div></button>'
 }).join('');
 return '<wf-passive-tree><div class="branchChoices" role="group" aria-label="'+T('Passive changes','天赋改动')+'">'+list+'</div><div class="branchView">'+
  '<div class="branchCanvas"></div><div class="branchControls"><span>'+T('Shared tree','共用天赋')+'</span><button type="button" class="branchToggle">'+T('Show allocated tree','查看已分配天赋')+'</button></div></div></wf-passive-tree>'
}
function treeAdvice(a){
 const t=a.passives,attrs={Str:'Strength',Dex:'Dexterity',Int:'Intelligence'};
 const order=a.equipOrder?.length?'<p>'+T('Equip in this order','穿戴顺序')+' · '+a.equipOrder.map(s=>esc(label(s))).join(' → ')+'</p>':'';
 if(!t)return order;
 const points=t.changes.filter(c=>!c.src).length;
 return '<div class="autoBox treeAdvice"><b>'+T('Before equipping','穿戴前')+' · '+(t.changes.length-points)+T(' changes · ',' 处改动 · ')+points+T(' new points',' 个新点数')+'</b>'+
 changeGraph(t.changes)+
 '<p class="note">'+T('Select a change to see its branch. Change only the numbered node. Check refund costs in game.','点击查看分支，仅调整编号节点。请在游戏中确认洗点费用。')+'</p>'+
 '<p>'+T('With new gear, before → after tree changes','穿上新装备，天赋调整前 → 调整后')+'</p><div class="good">'+Object.keys(attrs).map(k=>label(k)+' '+num(t.before[k])+' → '+num(a[k])+' ('+num(t.required[k])+T(' needed)',' 需求)')).join(' · ')+'</div>'+order+'</div>';
}
