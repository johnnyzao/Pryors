// Draws the approved papers, chips, cards and numbers with the functions of the preview and saves them as PNG.
import {W,INK,BONE,RED,PAPER,cv,line,say,daub,loop,sheet,face,REDS} from '/pipas-punhos/scene.js';
const send=(n,c)=>new Promise(ok=>c.toBlob(async b=>{await fetch('/save/'+n,{method:'POST',body:b});ok()},'image/png'));
const src=await (await fetch('/pipas-punhos/game.js')).text(),grab=(a,b)=>{const i=src.indexOf(a);return src.slice(i,src.indexOf(b,i))};
const lib='const CW=66'+grab('const CW=66','const wins=').slice(11)+grab('const SUIT=','const bj=')+'const T={MeshStandardMaterial:class{constructor(o){this.map=o.map}}},tex=c=>c;'+grab('const cardTex=','const BACK=');
const draw=(a)=>{const i=src.indexOf(a)+a.length,j=src.indexOf('=>{',i-4);let k=src.indexOf('{',i),d=0,e=k;for(;;e++){if(src[e]==='{')d++;if(src[e]==='}'&&!--d)break}return 'x=>'+src.slice(k,e+1)};
const F=new Function('INK','BONE','RED','PAPER','cv','line','say','daub','loop','REDS',lib+`return {rl:${draw('const rl=sheet(0,.2,x')},bj:${draw('const bj=sheet(AT.bj,.2,x')},cardTex}`)(INK,BONE,RED,PAPER,cv,line,say,daub,loop,REDS);
const papers={Roulette:F.rl,Blackjack:F.bj,Fight:x=>{line(x,488,34,488,360,3);line(x,30,360,946,360,3);say(x,'Rounds',488,406,30,'N')}};
for(const [n,d] of Object.entries(papers)){
    const at=W.children.length,s=sheet(0,0,d);await new Promise(r=>setTimeout(r,50));s.paint();
    const big=W.children[at].material.map.image,c=cv(2048,1024),x=c.getContext('2d');
    x.fillStyle='#c0b69f';x.fillRect(0,0,2048,1024);x.drawImage(big,30,30,big.width-60,big.height-60,0,0,1952,944);x.drawImage(big,0,0,1952,944);
    ['#6d6a65','#8d9079',PAPER,'#1b1816'].forEach((q,i)=>{x.fillStyle=q;x.fillRect(i*128,952,128,72)});
    await send(`paper_${n}.png`,c)}
// One sheet of cells: cards, chips with their edge under them, and the numbers of the plates.
const A=cv(2048,2048),x=A.getContext('2d');x.fillStyle='#ddd7ca';x.fillRect(0,0,2048,1024);
for(let c=-1;c<52;c++){const k=F.cardTex(c).map,r=c<0?13:c%13,s=c<0?0:Math.floor(c/13);x.drawImage(k,r*146,s*256,146,256)}
const LOOK=[['#a39f96',INK,4],['#e2dcd0',INK,6],['#7a2a1f',BONE,8],['#1b1816',BONE,8],['#1b1816','#b34a36',12],['#77736c','#77736c',1]];
LOOK.forEach(([a,b,k],i)=>{const X=i*256;x.fillStyle=a;x.fillRect(X,1024,256,512);if(i<5)x.drawImage(face(i,256),X,1024);x.fillStyle=b;for(let j=0;j<k;j++)x.fillRect(X+(j+.32)*256/k,1280,256/k*.36,256)});
for(let n=0;n<37;n++)say(x,n,(n%16)*128+64,1536+Math.floor(n/16)*128+70,88,'L',REDS.has(n)?'#8d2b1e':INK);
await send('pieces.png',A);document.querySelector('#o').textContent='done';
