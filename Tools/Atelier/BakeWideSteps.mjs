// Writes StepWide.bin in Assets/Characters/Motion and Content/Pryors/Motion: the fast steps of a body that faces its aim,
// at the full pace of the run (400 cm/s), approved on 30 December 2026 for Raven and for Hush. Only the hips and the legs
// differ from the fast steps of Step.bin, which stay for the slower paces.
//   node Tools/Atelier/BakeWideSteps.mjs [--check]
// Reads the approved study in output/run-stride, which stays out of Git, and solves both bodies as BakeSteps.mjs does.
// Layout: 'STPW', version 1, tracks, clips, 60 Hz, the Gesture 11 track names in order, then each clip: body, hands
// (0 grenade, 1 long gun, 2 pistol), way, ground speed in cm/s, duration, frames and samples, all as in Step.bin. The
// phase is the one of the run of Stride.bin. Everything above the hips is copied from the fast step of Step.bin.
import fs from 'fs';import path from 'path';import{fileURLToPath,pathToFileURL}from'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),STUDY=path.join(ROOT,'output/run-stride'),check=process.argv.includes('--check');
const gesture=fs.readFileSync(path.join(ROOT,'Content/Pryors/Motion/Gesture11.bin')),tracks=gesture.readUInt32LE(8),names=[];
for(let i=0,o=20;i<tracks;i++){const n=gesture.readUInt16LE(o);names.push(gesture.toString('ascii',o+2,o+2+n));o+=2+n}
process.chdir(path.join(ROOT,'output/loco-compare'));process.env.DRIVER='1';
const at=p=>import(pathToFileURL(path.join(STUDY,p)).href),C=await at('../step-compare/core.mjs'),L=await at('../step-compare/lib.mjs'),{mul,inv,mix,slerp,norm4,cross,dot,unit,sub,rot}=await at('../preview_base/base/math.js');
const J=p=>JSON.parse(fs.readFileSync(path.join(STUDY,p))),fr=u=>((u%1)+1)%1;
const WAYS=['F','B','L','R','FL','FR','BL','BR'],SPEED=400;
const LEGS=['pelvis',...['l','r'].flatMap(s=>['thigh_','calf_','foot_','ball_'].map(b=>b+s))];
// A saved frame is position and rotation of every bone in turn. A pose keeps the hips and the local rotations.
const reader=(r,bones,own)=>{const of=Object.fromEntries(bones.map((b,i)=>[b,i*7])),T=names.map(b=>[of[b],of[r.B[r.par[r.at[b]]]]]);if(T.some(([a,p],k)=>a==null||p==null&&k))throw Error('bones');
 // The study places the elbow and the wrist by hand. The game only keeps rotations, so each arm bone is aimed at the next joint.
 const arms=[];for(const s of'lr')for(const[a,b]of[['upperarm_','lowerarm_'],['lowerarm_','hand_']])arms.push([of[a+s],of[b+s],r.LP[r.at[b+s]]]);
 return(f,g)=>{f=f.slice();const q=o=>f.slice(o+3,o+7);for(const[a,b,rest]of arms){const from=unit(rot(q(a),rest)),to=unit(sub(f.slice(b,b+3),f.slice(a,a+3))),c=cross(from,to);f.splice(a+3,4,...norm4(mul(norm4([...c,1+dot(from,to)]),q(a))))}
  let p=f.slice(of.pelvis,of.pelvis+3);
  if(g){for(const b of LEGS)f.splice(of[b]+3,4,...norm4(mul(mul(g.slice(of[b]+3,of[b]+7),inv(own.ref[own.at[b]].q)),r.ref[r.at[b]].q)));p=g.slice(of.pelvis,of.pelvis+3)}
  return{p,q:T.map(([a,p])=>p==null?q(a):mul(inv(q(p)),q(a)))}}};
// Crossing the feet, one shin would pass through the other. The leg in the air goes round it, up to 10.5 cm away.
const segment=(a,b,c,d)=>{let m=99,v=null;for(let i=0;i<=16;i++)for(let j=0;j<=16;j++){const w=sub(mix(a,b,i/16),mix(c,d,j/16)),l=Math.hypot(...w);if(l<m){m=l;v=w}}return[m,v]};
const apart=(r,frames)=>{const n=frames.length,made=()=>frames.map(f=>{const Q=r.LQ.slice();names.forEach((b,k)=>Q[r.at[b]]=f.q[k]);return r.fk({L:Q,pelvis:f.p})}),shins=S=>segment(r.P(S,'calf_l'),r.P(S,'foot_l'),r.P(S,'calf_r'),r.P(S,'foot_r'));
 const before=Math.min(...made().map(S=>shins(S)[0]));if(before>=10.5)return frames;
 for(let turn=0;turn<12;turn++){const F=made(),G=F.map(shins),i0=G.reduce((b,g,i)=>g[0]<G[b][0]?i:b,0);if(G[i0][0]>=10.4)break;
  const S0=F[i0],c=r.P(S0,'ball_l')[2]>r.P(S0,'ball_r')[2]?'l':'r',side=c=='l'?1:-1,away=unit([0,Math.sign(G[i0][1][1]*side)||1,0]),push=(10.8-G[i0][0])*.7,ground=Math.min(...F.map(S=>r.P(S,'ball_'+c)[2]));
  frames=frames.map((f,i)=>{const d=Math.abs(((i-i0+n*1.5)%n)-n/2)/n,S=F[i],up=Math.min(1,Math.max(0,(r.P(S,'ball_'+c)[2]-ground-.4)/1.5)),w=Math.cos(Math.min(1,d/.16)*Math.PI/2)**2*up;if(w<1e-4)return f;
   const a=r.P(S,'foot_'+c),q=r.Q(S,'foot_'+c);C.leg(r,S,c,a.map((x,k)=>x+away[k]*push*w));r.turn(S,'foot_'+c,mul(q,inv(r.Q(S,'foot_'+c))));return{p:f.p,q:names.map(b=>r.par[r.at[b]]<0?r.Q(S,b):r.local(S,b))}})}
 console.log('  shins',before.toFixed(1),'to',Math.min(...made().map(S=>shins(S)[0])).toFixed(1),'cm');return frames};
const flat=(r,S,bones)=>bones.flatMap(b=>[...r.P(S,b),...r.Q(S,b)]);
const between=(a,b,x)=>({p:mix(a.p,b.p,x),q:a.q.map((v,i)=>slerp(v,b.q[i],x))});
const samples=(pose,dur)=>{const n=Math.ceil(dur*60-1e-4),rows=[];let last=null;for(let i=0;i<=n;i++){const t=Math.min(i/60,dur),S=pose(t),row=[t,...S.p,0];S.q.forEach((q,k)=>{if(last&&q.reduce((s,x,j)=>s+x*last[5+4*k+j],0)<0)q=q.map(x=>-x);row.push(...q)});rows.push(last=row)}
 const h=Buffer.alloc(8);h.writeFloatLE(dur,0);h.writeInt32LE(rows.length,4);return Buffer.concat([h,Buffer.from(Float32Array.from(rows.flat()).buffer)])};
const ints=(...v)=>{const b=Buffer.alloc(4*v.length);v.forEach((x,i)=>b.writeInt32LE(x,4*i));return b},reals=(...v)=>Buffer.from(Float32Array.from(v).buffer);
const file=(magic,clips)=>{const head=Buffer.alloc(20);head.write(magic,0,'ascii');head.writeUInt32LE(1,4);head.writeUInt32LE(tracks,8);head.writeUInt32LE(clips.length,12);head.writeFloatLE(60,16);
 return Buffer.concat([head,...names.map(n=>{const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length,0);b.write(n,2,'ascii');return b}),...clips])};
const middle=(get,dur)=>{const c=C.contact(get,'L',dur);return c.a+c.n/2};
const step=fs.readFileSync(path.join(ROOT,'Content/Pryors/Motion/Step.bin')),wide=5+4*tracks,today=[];
if(step.toString('ascii',0,4)!='STEP')throw Error('Step.bin');
for(let c=0,o=20+names.reduce((s,n)=>s+2+n.length,0);c<96;c++){const dur=step.readFloatLE(o+20),n=step.readInt32LE(o+24);o+=28;today.push({dur,n,at:o});o+=n*wide*4}
// Local rotations of the fast step at a phase.
const above=(bi,hi,wi)=>{const{dur,n,at}=today[((bi*3+hi)*2+1)*8+wi],T=i=>step.readFloatLE(at+i*wide*4),q=(i,k)=>[0,1,2,3].map(j=>step.readFloatLE(at+(i*wide+5+4*k+j)*4));
 return u=>{const t=fr(u)*dur;let i=Math.min(Math.floor(t*60),n-2);const x=Math.min(1,(t-T(i))/(T(i+1)-T(i)));return names.map((b,k)=>LEGS.includes(b)?null:slerp(q(i,k),q(i+1,k),x))}};
const steps=[];
[['f',''],['m','driver-']].forEach(([body,from],bi)=>{const r=C.rig(body),bones=C.bones(body),own=from&&C.rig(body,true),read=reader(r,bones,own),leg=x=>x.LP[x.at.calf_l].reduce((s,v)=>s+v*v,0)**.5+x.LP[x.at.foot_l].reduce((s,v)=>s+v*v,0)**.5,ratio=own?leg(r)/leg(own):1;
 const run=L.build(r,body,'none','run'),empty=x=>run.full(fr(x-run.mine.k)),load=middle(x=>C.joints(r,empty(x)),run.dur);
 const cycle=o=>{const F=o.R.map(f=>f.slice(0,bones.length*7)),n=F.length;return{F,n,mid:middle(u=>{const x=fr(u)*n,i=Math.floor(x)%n;return o.P[i].map((p,k)=>mix(p,o.P[i+1][k],x-i))},o.dur)}};
 ['grenade','rifle','pistol'].forEach((hands,hi)=>{const lent=hands=='grenade',src=lent?'rifle':hands,saved=J(`${from}steps-${body}-${src}.json`),mine=own?J(`steps-${body}-${src}.json`):null;
  WAYS.forEach((way,wi)=>{const o=saved[`${way},neu`],{F,n,mid}=cycle(o),shift=mid-load,legs=own&&cycle(mine[`${way},neu`]).F;if(legs&&legs.length!=n)throw Error('frames');
   // With a grenade: the legs of the long gun's step under the empty-handed run of Stride.bin.
   const frames=apart(r,F.map((f,i)=>{if(!lent)return read(f,legs?.[i]);const S=r.clone(empty(i/n-shift));bones.forEach((b,k)=>{const j=r.at[b];S.P[j]=f.slice(k*7,k*7+3);S.Q[j]=f.slice(k*7+3,k*7+7)});C.wear(r,S,C.joints(r,empty(i/n-shift)),'upper');C.grenade(r,S);return read(flat(r,S,bones),legs?.[i])}));
   const over=above(bi,hi,wi);
   steps.push(Buffer.concat([ints(bi,hi,wi),reals(SPEED*ratio),samples(t=>{const x=fr(t/o.dur+shift)*n,i=Math.floor(x)%n,S=between(frames[i],frames[(i+1)%n],x-Math.floor(x)),up=over(t/o.dur);return{p:S.p,q:S.q.map((q,k)=>up[k]??q)}},o.dur)]))})})});
const data=file('STPW',steps),out=['Assets/Characters/Motion/','Content/Pryors/Motion/'].map(p=>path.join(ROOT,p+'StepWide.bin'));
if(check){const bad=out.filter(f=>!fs.existsSync(f)||!fs.readFileSync(f).equals(data));if(bad.length){console.error('Out of date:',bad.join(', '));process.exit(1)}console.log('StepWide.bin up to date')}
else{for(const f of out)fs.writeFileSync(f,data);console.log('StepWide.bin',data.length,'bytes')}
