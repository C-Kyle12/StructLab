"use strict";
const $=id=>document.getElementById(id), canvas=$("canvas"), ctx=canvas.getContext("2d");
const words={
 zh:{select:"選取／移動",add:"＋ 新增節點",connect:"＋ 連接桿件",undo:"復原",snap:"格點",fit:"適合畫面",properties:"節點／桿件設定",pick:"選取節點或桿件",blank:"點選畫面中的節點或桿件，或從上方選單選取。",support:"支承類型",free:"無支承",pin:"鉸支承（固定 x、y）",ry:"滾支承（固定 y）",rx:"滾支承（固定 x）",sign:"正 x 向右、正 y 向上；向下力輸入負值。",apply:"套用",delete:"刪除",coordinate:"也可輸入精確座標。",addexact:"新增座標",node:"節點",member:"桿件",supportShort:"支承",force:"外部載重",none:"尚未選取",hselect:"點選節點設定支承與載重；拖曳可移動節點。點選桿件可刪除。",hadd:"點擊空白格點新增節點，或在右側輸入精確座標。",hconnect:"依序點選兩個節點，建立一根桿件。",second:"請點選另一個節點。",duplicate:"此座標已存在節點。",same:"請選取兩個不同節點。",edgeduplicate:"兩節點之間已有桿件。",invalid:"請輸入有效數值。",limit:"已達節點或桿件上限。",removed:"已刪除。",saved:"已更新模型。",undone:"已復原上一步。",selectnode:"請先點選節點。",length:"長度"},
 en:{select:"Select / move",add:"+ Add node",connect:"+ Connect",undo:"Undo",snap:"Snap",fit:"Fit view",properties:"Node / member settings",pick:"Select node or member",blank:"Click a node or member, or select from the list.",support:"Support type",free:"Free",pin:"Pin (fix x and y)",ry:"Roller (fix y)",rx:"Roller (fix x)",sign:"Positive x right, positive y up; negative load acts downward.",apply:"Apply",delete:"Delete",coordinate:"Or enter exact coordinates.",addexact:"Add coordinates",node:"Node",member:"Member",supportShort:"Support",force:"External load",none:"No selection",hselect:"Click a node to set supports and loads, or drag to move it. Click a member to delete it.",hadd:"Click an empty grid point to add a node, or enter exact coordinates.",hconnect:"Click two nodes in sequence to create a member.",second:"Click another node.",duplicate:"A node already exists there.",same:"Choose two different nodes.",edgeduplicate:"These nodes are already connected.",invalid:"Enter valid numbers.",limit:"Node or member limit reached.",removed:"Deleted.",saved:"Model updated.",undone:"Last change undone.",selectnode:"Select a node first.",length:"Length"}
};
let lang="zh", model={nodes:[],members:[]}, initialized=false, mode="select", selected=null, first=null, history=[], view={cx:3,cy:2,span:12}, drag=null, W=600,H=400, theme={};
const tr=k=>words[lang][k]||k, clone=v=>JSON.parse(JSON.stringify(v)), node=id=>model.nodes.find(n=>n.id===id);
function send(type,extra={}){parent.postMessage({isStreamlitMessage:true,type,...extra},"*")}
function persist(){send("streamlit:setComponentValue",{value:clone(model),dataType:"json"})}
function frame(){send("streamlit:setFrameHeight",{height:Math.ceil(document.body.getBoundingClientRect().height)+4})}
function status(k,error=false){$("status").textContent=tr(k);$("status").className=error?"error":"";frame()}
function commit(next,k="saved"){history.push(clone(model)); if(history.length>60)history.shift();model=next;persist();refresh();status(k)}
function applyTheme(t){theme=t||theme;let dark=(theme.base==="dark")||(/^#[0-9a-f]{6}$/i.test(theme.backgroundColor||"")&&parseInt(theme.backgroundColor.slice(1,3),16)<100);
const palette=dark?{bg:"#111827",panel:"#1e293b",fg:"#e2e8f0",muted:"#94a3b8",border:"#475569",accent:"#60a5fa",grid:"#29374c",danger:"#f87171",onaccent:"#111827"}:{bg:"#ffffff",panel:"#f1f5f9",fg:"#0f172a",muted:"#64748b",border:"#cbd5e1",accent:"#2563eb",grid:"#e2e8f0",danger:"#dc2626",onaccent:"#ffffff"};
for(const [key,v] of Object.entries(palette))document.documentElement.style.setProperty("--"+key,v);
document.documentElement.style.colorScheme=dark?"dark":"light";
}
function color(k){return getComputedStyle(document.documentElement).getPropertyValue("--"+k).trim()}
function fit(){let xs=model.nodes.map(n=>n.x_m),ys=model.nodes.map(n=>n.y_m);if(!xs.length){view={cx:5,cy:2,span:12};return}
let dx=Math.max(...xs)-Math.min(...xs),dy=Math.max(...ys)-Math.min(...ys);
view={cx:(Math.max(...xs)+Math.min(...xs))/2,cy:(Math.max(...ys)+Math.min(...ys))/2,span:Math.max(6,dx+3,(dy+3)*W/H)*1.12}}
function pxPerM(){return Math.max(.00001,W/view.span)}
function screen(x,y){let s=pxPerM();return [W/2+(x-view.cx)*s,H/2-(y-view.cy)*s]}
function world(x,y){let s=pxPerM();return [view.cx+(x-W/2)/s,view.cy-(y-H/2)/s]}
function snapped(x,y){let step=Number($("snap").value);return world(x,y).map(v=>Math.round(v/step)*step)}
function line(a,b,c,w=1){ctx.strokeStyle=c;ctx.lineWidth=w;ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke()}
function label(t,x,y,c,align="center"){ctx.fillStyle=c;ctx.textAlign=align;ctx.font="12px system-ui";ctx.fillText(t,x,y)}
function arrow(a,b,c){line(a,b,c,2);let ang=Math.atan2(b[1]-a[1],b[0]-a[0]);line(b,[b[0]-8*Math.cos(ang-.45),b[1]-8*Math.sin(ang-.45)],c,2);line(b,[b[0]-8*Math.cos(ang+.45),b[1]-8*Math.sin(ang+.45)],c,2)}
function draw(){
 let rect=canvas.getBoundingClientRect(),dpr=window.devicePixelRatio||1;W=rect.width||600;H=rect.height||400;
 if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr)}
 ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);ctx.fillStyle=color("bg");ctx.fillRect(0,0,W,H);
 let [xmin,ymax]=world(0,0),[xmax,ymin]=world(W,H),step=Number($("snap").value);
 while(step*pxPerM()<18)step*=2;
 for(let x=Math.ceil(xmin/step)*step;x<=xmax;x+=step){let a=screen(x,0);line([a[0],0],[a[0],H],Math.abs(x)<1e-8?color("muted"):color("grid"));label(Number(x.toFixed(2)),a[0],H-6,color("muted"))}
 for(let y=Math.ceil(ymin/step)*step;y<=ymax;y+=step){let a=screen(0,y);line([0,a[1]],[W,a[1]],Math.abs(y)<1e-8?color("muted"):color("grid"));label(Number(y.toFixed(2)),5,a[1]-4,color("muted"),"left")}
 label("x (m) →",W-7,16,color("muted"),"right");label("y (m) ↑",7,16,color("muted"),"left");
 for(let [index,m] of model.members.entries()){let a=node(m.i),b=node(m.j);if(!a||!b)continue;line(screen(a.x_m,a.y_m),screen(b.x_m,b.y_m),selected==="m"+index?color("accent"):color("muted"),selected==="m"+index?5:3)}
 for(let n of model.nodes){let [x,y]=screen(n.x_m,n.y_m);if(n.fix_x||n.fix_y){ctx.strokeStyle="#22a06b";ctx.lineWidth=2;ctx.beginPath();if(n.fix_x&&!n.fix_y){ctx.moveTo(x-2,y);ctx.lineTo(x-14,y-8);ctx.lineTo(x-14,y+8)}else{ctx.moveTo(x,y+3);ctx.lineTo(x-9,y+15);ctx.lineTo(x+9,y+15)}ctx.closePath();ctx.stroke();if(!n.fix_x||!n.fix_y){ctx.beginPath();ctx.arc(n.fix_y?x:x-18,n.fix_y?y+19:y,3,0,2*Math.PI);ctx.stroke()}}
 if(n.fx_kN){let s=Math.sign(n.fx_kN);arrow([x-40*s,y],[x-8*s,y],"#ea580c");label("Fx "+n.fx_kN,x-43*s,y-7,"#ea580c")}
 if(n.fy_kN){let s=Math.sign(n.fy_kN);arrow([x,y+40*s],[x,y+8*s],"#ea580c");label("Fy "+n.fy_kN,x+10,y+43*s,"#ea580c","left")}
 ctx.beginPath();ctx.arc(x,y,(selected==="n"+n.id||first===n.id)?8:5,0,2*Math.PI);ctx.fillStyle=color("accent");ctx.fill();ctx.strokeStyle=color("bg");ctx.lineWidth=2;ctx.stroke();label("N"+n.id,x,y-12,color("fg"))}
}
function refresh(updateForm=true){
 document.querySelectorAll("[data-t]").forEach(el=>el.textContent=tr(el.dataset.t));
 for(let k of ["select","add","connect"])$(k).classList.toggle("active",mode===k);
 $("hint").textContent=tr("h"+mode);$("undo").disabled=!history.length;
 $("count").textContent=model.nodes.length+" "+tr("node")+" / "+model.members.length+" "+tr("member");
 const pick=$("pick");pick.replaceChildren(new Option(tr("none"),""));
 for(let n of model.nodes)pick.add(new Option(tr("node")+" "+n.id,"n"+n.id));
 for(let [k,m] of model.members.entries())pick.add(new Option(tr("member")+" "+(k+1)+" ("+m.i+"–"+m.j+")","m"+k));
 pick.value=selected||"";
 const n=selected?.startsWith("n")?node(Number(selected.slice(1))):null,m=selected?.startsWith("m")?model.members[Number(selected.slice(1))]:null;
 $("nodeform").hidden=!n||mode==="add";$("memberform").hidden=!m||mode==="add";$("addform").hidden=mode!=="add";$("blank").hidden=!!n||!!m||mode==="add";
 if(n&&updateForm){$("x").value=n.x_m;$("y").value=n.y_m;$("fx").value=n.fx_kN;$("fy").value=n.fy_kN;$("support").value=n.fix_x?(n.fix_y?"pin":"rx"):(n.fix_y?"ry":"free")}
 if(m){let a=node(m.i),b=node(m.j);$("edgeinfo").textContent=tr("member")+" "+(Number(selected.slice(1))+1)+" · "+m.i+"–"+m.j+" · "+tr("length")+" "+Math.hypot(a.x_m-b.x_m,a.y_m-b.y_m).toFixed(3)+" m"}
 draw();frame()
}
function hit(x,y){let best=12,id=null;for(let n of model.nodes){let a=screen(n.x_m,n.y_m),d=Math.hypot(a[0]-x,a[1]-y);if(d<best){best=d;id="n"+n.id}}if(id)return id;
 best=9;for(let [i,m] of model.members.entries()){let a=node(m.i),b=node(m.j);if(!a||!b)continue;let p=screen(a.x_m,a.y_m),q=screen(b.x_m,b.y_m),dx=q[0]-p[0],dy=q[1]-p[1],d2=dx*dx+dy*dy;if(!d2)continue;let t=Math.max(0,Math.min(1,((x-p[0])*dx+(y-p[1])*dy)/d2)),d=Math.hypot(x-p[0]-t*dx,y-p[1]-t*dy);if(d<best){best=d;id="m"+i}}
 return id}
function finite(...a){return a.every(Number.isFinite)&&a.every(v=>Math.abs(v)<=1e6)}
function addNode(x,y){if(!finite(x,y))return status("invalid",true);if(model.nodes.length>=100)return status("limit",true);if(model.nodes.some(n=>n.x_m===x&&n.y_m===y))return status("duplicate",true);let next=clone(model),id=Math.max(0,...next.nodes.map(n=>n.id))+1;next.nodes.push({id,x_m:x,y_m:y,fix_x:false,fix_y:false,fx_kN:0,fy_kN:0});selected="n"+id;commit(next)}
function connect(id){if(first===null){first=id;selected="n"+id;refresh();status("second");return}if(first===id){first=null;refresh();return status("same",true)}
 let a=first;first=null;if(model.members.some(m=>(m.i===a&&m.j===id)||(m.i===id&&m.j===a)))return status("edgeduplicate",true);
 if(model.members.length>=400)return status("limit",true);let next=clone(model);next.members.push({i:a,j:id});selected="m"+(next.members.length-1);commit(next)}
function remove(){if(!selected)return;let next=clone(model),id=Number(selected.slice(1));if(selected[0]==="n"){next.nodes=next.nodes.filter(n=>n.id!==id);next.members=next.members.filter(m=>m.i!==id&&m.j!==id)}else next.members.splice(id,1);selected=null;first=null;commit(next,"removed")}
for(let k of ["select","add","connect"])$(k).onclick=()=>{mode=k;first=null;refresh();status("")}
$("undo").onclick=()=>{if(history.length){model=history.pop();selected=null;first=null;persist();refresh();status("undone")}}
$("fit").onclick=()=>{fit();draw()}
$("out").onclick=()=>{view.span=Math.min(1e6,view.span*1.4);draw()}
$("in").onclick=()=>{view.span=Math.max(.5,view.span/1.4);draw()}
$("snap").onchange=draw
$("pick").onchange=()=>{selected=$("pick").value||null;mode="select";first=null;refresh()}
$("addexact").onclick=()=>{if(!$("ax").value||!$("ay").value)return status("invalid",true);addNode(Number($("ax").value),Number($("ay").value));fit();draw()}
$("apply").onclick=()=>{if(!selected?.startsWith("n"))return;let id=Number(selected.slice(1)),keys=["x","y","fx","fy"];if(keys.some(k=>$(k).value===""))return status("invalid",true);let [x,y,fx,fy]=keys.map(k=>Number($(k).value));if(!finite(x,y,fx,fy))return status("invalid",true);if(model.nodes.some(n=>n.id!==id&&n.x_m===x&&n.y_m===y))return status("duplicate",true);let next=clone(model),n=next.nodes.find(n=>n.id===id),s=$("support").value;Object.assign(n,{x_m:x,y_m:y,fx_kN:fx,fy_kN:fy,fix_x:s==="pin"||s==="rx",fix_y:s==="pin"||s==="ry"});commit(next)}
$("delete").onclick=remove;$("deletemember").onclick=remove;
function local(e){let r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
canvas.addEventListener("pointerdown",e=>{let [x,y]=local(e),h=hit(x,y);if(mode==="select"&&h?.startsWith("n")){selected=h;drag={id:Number(h.slice(1)),start:[x,y],old:clone(model),moved:false};canvas.setPointerCapture(e.pointerId);refresh()}});
canvas.addEventListener("pointermove",e=>{if(!drag)return;let [x,y]=local(e);if(Math.hypot(x-drag.start[0],y-drag.start[1])<5&&!drag.moved)return;drag.moved=true;let [a,b]=snapped(x,y),n=node(drag.id);if(!model.nodes.some(o=>o.id!==n.id&&o.x_m===a&&o.y_m===b)){n.x_m=a;n.y_m=b;draw()}});
canvas.addEventListener("pointerup",e=>{let [x,y]=local(e),h=hit(x,y);if(drag){let d=drag;drag=null;if(d.moved){let next=clone(model);model=d.old;commit(next)}else refresh();return}
 if(mode==="add"){if(h?.startsWith("n"))return status("duplicate",true);addNode(...snapped(x,y))}
 else if(mode==="connect"){if(!h?.startsWith("n"))return status("selectnode",true);connect(Number(h.slice(1)))}
 else{selected=h;refresh()}});
canvas.addEventListener("pointercancel",()=>{if(drag){model=drag.old;drag=null;refresh()}});
window.addEventListener("message",e=>{let data=e.data;if(e.source!==parent||data?.type!=="streamlit:render")return;lang=data.args?.lang==="en"?"en":"zh";if(!initialized){model=clone(data.args?.model||{nodes:[],members:[]});initialized=true;fit()}applyTheme(data.theme);refresh()});
new ResizeObserver(()=>{draw();frame()}).observe(canvas);
send("streamlit:componentReady",{apiVersion:1});frame();
