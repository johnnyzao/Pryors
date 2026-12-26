const $=q=>document.querySelector(q),canvas=$('canvas'),ctx=canvas.getContext('2d'),main=$('main'),tip=$('#tip'),card=$('#card');
const palettes=[
'Lagoon 559fa8 78c5c6 fff3e1 d4cbc1 ffffff 8a8583 c2b9ae 16343e f7ff64 ffffff',
'Intercept 06101c 10324b 142d43 244966 0c1e34 6ab1cb 3c637e 081827 58eaff eafaff',
'Letterpress c7baa0 aa9978 eee4c8 b9aa8b eadfbf 554a3b a29374 f4eacf 302a23 302a23',
'Sherbet 6c57bc 8c75d0 fcd69c e99e78 9d5394 fff6dc b57489 30264e 8affce ffffff',
'Overprint 28242f 433448 eae8df 96919b ffffff 242029 6f6878 15141a ff643f ffffff'
].map(x=>x.split(' '));
let ink=true,v=1,w,h,s,z=1,cx=473,cy=180,selected=-1,way=-1,filter=0,hover=-1,drag,markers=[],p;
const groups=['All places','Heists','Trade','Entries','Street crates'],types=['','assalto','balcao','entrada','caixa'];
const names={5:'Tide House shop',6:'Porto selling dock',12:'Gaia Bank',13:'Gaia Police Station',14:'Gaia shop',16:'Gaia selling dock',28:'West Porto',29:'North Porto',30:'East Porto',31:'Ribeira',32:'West Gaia',33:'Gaia Monastery',34:'South Gaia',35:'Middle Island'};
const pts=city.pontos.map((a,i)=>({i,x:a.y,y:-a.x,g:types.indexOf(a.t),name:names[i]||a.nome.replace(/^Caixa de rua . /,'')}));
const visible=()=>pts.filter(a=>!filter||a.g===filter);
const glyphs={
bank:'M-9 -3L0 -9 9 -3Z M-7 0V6M-2 0V6M3 0V6M7 0V6M-9 9H9',
house:'M-9 0L0 -8 9 0M-6 -2V8H6V-2M-1 8V3H2V8',
gem:'M-9 -3L-5 -7H5L9 -3 0 8Z M-9 -3H9M-4 -3L0 8 4 -3',
box:'M0 -9L8 -5V5L0 9 -8 5V-5Z M-8 -5L0 -1 8 -5M0 -1V9M-4 -7L4 -3',
entry:'M-9 0H4M0 -4L4 0 0 4M-4 -8H8V8H-4',
shop:'M-8 -2L-6 -8H6L8 -2Q5 2 3 -2Q0 2 -3 -2Q-5 2 -8 -2M-6 1V8H6V1M-2 8V3H2V8',
cross:'M-3 -8H3V-3H8V3H3V8H-3V3H-8V-3H-3Z',
police:'M0 -9L8 -6Q8 5 0 9Q-8 5 -8 -6Z M-3 -1H3M0 -4V2',
cash:'M5 -5Q-4 -9 -5 -4Q-6 -1 0 0Q7 1 5 5Q3 8 -5 5M0 -9V9',
dock:'M0 -4V8M-5 -2H5M-8 2Q-6 8 0 8Q6 8 8 2M0 -4A2 2 0 1 1 .1 -4',
fuel:'M-8 8H2M-6 8V-8H1V8M-6 -2H1M1 0Q5 -1 5 4Q8 8 8 2V-4L5 -7',
screen:'M-8 -7H8V4H-8ZM0 4V8M-4 8H4'};
for(let a of pts)a.icon=a.g===4?'box':a.g===3?'entry':/Dock|dock/.test(a.name)?'dock':/House |Townhouse/.test(a.name)&&a.g===1?'house':/Bank/.test(a.name)?'bank':/ATM|Pawn/.test(a.name)?'cash':/Police/.test(a.name)?'police':/Jewelry/.test(a.name)?'gem':/Hospital/.test(a.name)?'cross':/Gas/.test(a.name)?'fuel':/Electronics/.test(a.name)?'screen':'shop';
function controls(){
 $('nav').innerHTML=['Lagoon Ink','Original Lagoon'].map((name,i)=>'<button class="'+(ink===(i===0)?'on':'')+'" onclick="theme('+(i+1)+')">'+name+'</button>').join('');
 $('section').innerHTML=groups.map((g,i)=>'<button class="'+(filter===i?'on':'')+'" onclick="group('+i+')">'+g+'<span>'+pts.filter(a=>!i||a.g===i).length+'</span></button>').join('')+'<select aria-label="Find a place" onchange="pick(+this.value,true)"><option value="-1">Find a place…</option>'+visible().map(a=>'<option value="'+a.i+'" '+(a.i===selected?'selected':'')+'>'+a.name+'</option>').join('')+'</select>';
 if(v===2||v===4){let row=document.createElement('div');row.className='step';row.innerHTML='<button onclick="cycle(-1)" aria-label="Previous place">‹</button><span>Browse places</span><button onclick="cycle(1)" aria-label="Next place">›</button>';document.querySelector("section").append(row)}card.hidden=selected<0;if(!card.hidden){let a=pts[selected];card.innerHTML='<button class="close" aria-label="Close" onclick="pick(-1)">×</button><small>'+groups[a.g]+'</small><strong>'+a.name+'</strong><button onclick="mark()">'+(way===selected?'Clear waypoint':'Set waypoint')+'</button> <button onclick="pick(selected,true)">Focus</button>'}
}
function cycle(step){let a=visible(),i=a.findIndex(q=>q.i===selected);pick(a[(i<0?(step>0?0:a.length-1):(i+step+a.length)%a.length)].i,true)}function mark(){way=way===selected?-1:selected;controls();draw()}
function pick(i,focus=false){selected=i;hover=-1;tip.hidden=true;if(focus&&i>=0){cx=pts[i].x;cy=pts[i].y;z=Math.max(z,2.7)}controls();draw()}
function group(i){filter=i;if(selected>=0&&i&&pts[selected].g!==i)selected=-1;controls();draw()}
function theme(i){ink=i===1;main.classList.toggle('ink',ink);v=1;p=palettes[0].map(x=>'#'+x);main.dataset.v=1;for(let [k,x] of Object.entries({panel:p[8],hot:p[9],fg:p[10],dark:v===3?'#fff5df':'#101522'}))main.style.setProperty('--'+k,x);controls();draw();main.animate([{opacity:.55},{opacity:1}],{duration:245});$('section').animate([{translate:['','28px 0','-30px 0','0 25px','0 -25px','45px 0'][v]},{translate:'0 0'}],{duration:330,easing:'ease-out'})}
function resize(){w=canvas.clientWidth;h=canvas.clientHeight;canvas.width=w*devicePixelRatio;canvas.height=h*devicePixelRatio;draw()}
function line(points,color,width,closed=false,fill=null){ctx.beginPath();for(let [x,y] of points)ctx.lineTo(y,-x);if(closed)ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill()}if(width){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}}
const roads=city.ruas.map(r=>[r.pontos,r.largura]).concat(city.cortes.map((r,i)=>[i?r:[[80,391],[80,599]],i?9:13]));
function draw(){
 if(!w)return;s=Math.min((w-410)/795,(h-80)/875)*z;let c=ctx,d=devicePixelRatio;
 c.setTransform(d,0,0,d,0,0);c.fillStyle=p[1];c.fillRect(0,0,w,h);
 c.save();c.translate(w/2-cx*s,h/2-cy*s);c.scale(s,s);c.lineJoin='round';c.lineCap='round';
 let l=cx-w/(2*s),t=cy-h/(2*s),r=cx+w/(2*s),b=cy+h/(2*s);
 c.strokeStyle=['','#ffffff0a','#58d6ff20','#4c351d23','#ffffff17','#fff1'][v];c.lineWidth=1/s;
 c.beginPath();for(let x=Math.floor((l-t-h/s)/50)*50;x<r+Math.abs(t)+h/s;x+=v===1?22:50){if(v===1||v===5){c.moveTo(x+t,t);c.lineTo(x+b,b)}else{c.moveTo(x,t);c.lineTo(x,b)}}if(v!==1&&v!==5)for(let y=Math.floor(t/50)*50;y<b;y+=50){c.moveTo(l,y);c.lineTo(r,y)}c.stroke();
 for(let a of city.terra){for(let size of (v===3?[38,27,17,7]:v===2?[24,11]:[38,18]))line(a.pontos,p[2],size,true,null);line(a.pontos,v===3?p[6]:v===4?'#492766':v===2?'#50a1bd':'#fff4dd',v===4?4:1.6,true,p[3])}
 for(let a of city.becos)line(a,p[7],3.2);
 for(let a of city.objetos){if(a.tipo==='Ponte de ferro')continue;c.save();c.translate(a.y,-a.x);c.rotate(a.yaw*Math.PI/180);let x=-a.d/2,y=-a.w/2;
 if(v===4||v===1&&!ink){c.fillStyle=v===4?'#a45762':'#b8aea1';c.fillRect(x+1.3,y+1.7,a.d,a.w)}
 c.fillStyle=ink?'#d7d2cb':p[4];c.fillRect(x,y,a.d,a.w);if(v===3&&a.w>9&&a.d>9){c.save();c.beginPath();c.rect(x,y,a.d,a.w);c.clip();c.beginPath();for(let j=x-a.w;j<x+a.d;j+=4){c.moveTo(j,y);c.lineTo(j+a.w,y+a.w)}c.strokeStyle='#7d674b88';c.lineWidth=.6;c.stroke();c.restore()}if(v===3||v===2||v===5){c.strokeStyle=v===2?'#49708b':p[6];c.lineWidth=.65;c.strokeRect(x,y,a.d,a.w)}c.restore()}
 for(let [a,n] of roads)line(a,p[5],n+(v===4?5:3));
 for(let [a,n] of roads)line(a,p[6],n*(v===2?.66:1));
 if(v===2||v===5){c.setLineDash([5,6]);for(let [a,n] of roads)if(n>=11)line(a,v===2?'#113245':'#f9b251',1.3);c.setLineDash([])}
 c.restore();const X=x=>w/2+(x-cx)*s,Y=y=>h/2+(y-cy)*s;
 c.textAlign='center';c.textBaseline='middle';c.fillStyle=v===3?'#4b382e':'#ffffffcc';
 if(ink)neighbourhoods(c,X,Y);else for(let [name,x,y] of [['Porto',250,-150],['Gaia',739,-262],['Ilha do Meio',653,624]]){c.font=['','italic 30px B','19px A','34px G','24px T','italic 24px A'][v];c.fillText(v===3?name:name.toUpperCase(),X(x),Y(y))}
 markers=[];let size=ink?Math.max(16,Math.min(33,12+s*12)):Math.max(15,Math.min(28,s*22));
 for(let a of visible().sort((a,b)=>(a.i===selected)-(b.i===selected))){
 let x=X(a.x),y=Y(a.y);if(x<-30||x>w+30||y<-30||y>h+30)continue;
 let ox=x,oy=y;for(let k=0;k<48&&markers.some(m=>Math.hypot(m.x-x,m.y-y)<size+2);k++){x=ox+Math.cos(k*2.4)*Math.sqrt(k+1)*size*.48;y=oy+Math.sin(k*2.4)*Math.sqrt(k+1)*size*.48}
 if(x!==ox){c.beginPath();c.moveTo(ox,oy);c.lineTo(x,y);c.strokeStyle='#1b2635';c.lineWidth=1;c.stroke()}
 markers.push({x,y,i:a.i});c.save();c.translate(x,y);let active=a.i===selected||a.i===hover,marked=a.i===way;
 if(ink){inkMarker(c,a,size,active,marked);c.restore();continue}
 if(marked||active){c.beginPath();c.arc(0,0,size*.8,0,7);c.strokeStyle=marked?'#ffbe13':p[9];c.lineWidth=3;c.stroke()}
 let u=size/24*(active?1.18:1);c.scale(u,u);let color=['','#fff','#acff57','#6ae7fc','#ffd24d'][a.g];
 if(v===2||v===4||v===5||active||marked){c.beginPath();if(v===2){c.moveTo(0,-15);c.lineTo(15,0);c.lineTo(0,15);c.lineTo(-15,0);c.closePath()}else if(v===5)c.rect(-12,-12,24,24);else c.arc(0,0,12,0,7);c.fillStyle=marked?'#ffbe13':active?p[9]:v===4?['','#503880','#087a62','#176288','#9a3957'][a.g]:'#101824';c.fill();c.strokeStyle=v===2?color:'#fff';c.lineWidth=1.5;c.stroke()}
 let path=new Path2D(glyphs[a.icon]);c.lineJoin='round';c.lineCap='round';if(v===1||v===3){c.strokeStyle=active||marked?'#fff5':'#fff8e9';c.lineWidth=5;c.stroke(path)}
 c.lineWidth=v===3?2:2.55;c.strokeStyle=marked?'#101722':active?(v===3?'white':'#171825'):v===3?'#403122':v===1?['','#17191d','#287310','#00598c','#894900'][a.g]:v===4?'white':color;c.stroke(path);c.restore()}
 c.fillStyle=v===3?'#302820':'white';c.font='15px B';let scale=z>3?25:100;c.save();if(ink){c.shadowColor='#081728';c.shadowBlur=4;c.strokeStyle='#112531';c.lineWidth=3;c.strokeText(scale+' m',w/2,h-34);c.strokeRect(w/2-scale*s/2,h-21,scale*s,2)}c.fillRect(w/2-scale*s/2,h-21,scale*s,2);c.fillText(scale+' m',w/2,h-34);c.restore();$('output').value=Math.round(z*100)+'%';
}
function zoom(f,x=w/2,y=h/2){let old=z;z=Math.max(.65,Math.min(8,z*f));cx+=(x-w/2)/s*(1-old/z);cy+=(y-h/2)/s*(1-old/z);tip.hidden=true;draw()}
function fit(){z=1;cx=473;cy=180;draw()}
$('#fit').onclick=fit;$('#plus').onclick=()=>zoom(1.3);$('#minus').onclick=()=>zoom(1/1.3);
canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0015),e.offsetX,e.offsetY)};
canvas.onpointerdown=e=>{if(e.button)return;canvas.setPointerCapture(e.pointerId);drag=[e.offsetX,e.offsetY,cx,cy];tip.hidden=true};
const hit=e=>markers.slice().reverse().find(m=>Math.hypot(e.offsetX-m.x,e.offsetY-m.y)<16)?.i??-1;
canvas.onpointermove=e=>{if(drag){cx=drag[2]-(e.offsetX-drag[0])/s;cy=drag[3]-(e.offsetY-drag[1])/s;draw();return}let i=hit(e);if(hover!==i){hover=i;draw()}canvas.style.cursor=i<0?'grab':'pointer';tip.hidden=i<0;if(i>=0){tip.innerText=pts[i].name;tip.style.left=Math.max(110,Math.min(w-110,e.offsetX))+'px';tip.style.top=Math.max(42,e.offsetY-19)+'px'}};
canvas.onpointerup=e=>{if(drag&&Math.hypot(e.offsetX-drag[0],e.offsetY-drag[1])<4)pick(hit(e));drag=null};canvas.onpointercancel=()=>drag=null;canvas.onpointerleave=()=>{hover=-1;tip.hidden=true;draw()};
window.onkeydown=e=>{if(e.target.tagName==='SELECT'&&e.key!=='Escape'&&!/^[12]$/.test(e.key))return;if(/^[12]$/.test(e.key))theme(+e.key);if(e.key==='Escape')pick(-1);if(e.key==='0')fit();if(e.key==='+'||e.key==='=')zoom(1.25);if(e.key==='-')zoom(.8);if(e.key.startsWith('Arrow')){cx+=({ArrowRight:60,ArrowLeft:-60}[e.key]||0)/s;cy+=({ArrowDown:60,ArrowUp:-60}[e.key]||0)/s;draw()}};
window.onresize=resize;theme(1);resize();Promise.all(['B','G','T'].map(f=>document.fonts.load('24px '+f))).then(draw);


