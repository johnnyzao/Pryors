// Writes Assets/Characters/Motion/Stride.bin and Content/Pryors/Motion/Stride.bin: the walk, run and sprint approved on
// 28 December 2026, with empty hands, with a long gun and with a pistol, for Raven and for Hush, and how each of them
// holds a weapon standing.
//   node Tools/Atelier/BakeStride.mjs [--check]
// Reads the approved studies in output/loco-compare and output/step-compare, which stay out of Git. Both bodies are solved on the joints of the
// game's driver (SK_Model_F), so the result must not go through RetargetDriver.py. Hush's hips and legs are the ones of
// his own body in the study: his skin follows the rotations of the driver, whose legs are 2% shorter.
// Layout: 'STRD', version 2, tracks, clips, 60 Hz, the Gesture 11 track names in order, then each clip: body (0 Raven,
// 1 Hush), hands (0 empty, 1 long gun, 2 pistol), slot (1 walk, 2 run, 3 sprint), ground speed in cm/s, duration, frames
// and samples (time, pelvis x y z, 0, local rotations). The phase is the one of Gesture 11, so every gait shares its feet.
// The standing poses come last, long gun and pistol of each body: slot 0, no speed and the same sample twice. The game
// takes the arms from them, over its own idle.
import fs from 'fs';import path from 'path';import{fileURLToPath,pathToFileURL}from'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),STUDY=path.join(ROOT,'output/loco-compare');
const OUT=['Assets/Characters/Motion/Stride.bin','Content/Pryors/Motion/Stride.bin'].map(p=>path.join(ROOT,p)),check=process.argv.includes('--check');
const gesture=fs.readFileSync(path.join(ROOT,'Content/Pryors/Motion/Gesture11.bin')),tracks=gesture.readUInt32LE(8),names=[];
for(let i=0,o=20;i<tracks;i++){const n=gesture.readUInt16LE(o);names.push(gesture.toString('ascii',o+2,o+2+n));o+=2+n}
process.chdir(STUDY);
const at=p=>import(pathToFileURL(path.join(STUDY,p)).href),{Rig}=await at('../preview_base/base/rig.js'),{setGun,hold,build,room}=await at('tune.mjs'),{mul,cross,sub,dot,unit,rot,norm4}=await at('../preview_base/base/math.js');
const J=p=>JSON.parse(fs.readFileSync(path.join(STUDY,p))),mov=J('../preview_base/base/data/movimento.json'),driver=J('real/f.json'),LEGS=['pelvis',...['l','r'].flatMap(s=>['thigh_','calf_','foot_','ball_'].map(b=>b+s))];
// The study places the elbow and the wrist by hand. The game only keeps rotations, so each arm bone is aimed at the next joint.
const seat=(r,S)=>{for(const s of'lr')for(const[a,b]of[['upperarm_','lowerarm_'],['lowerarm_','hand_']]){const i=r.at[a+s],j=r.at[b+s],from=unit(rot(S.Q[i],r.LP[j])),to=unit(sub(S.P[j],S.P[i])),c=cross(from,to);S.Q[i]=norm4(mul(norm4([...c,1+dot(from,to)]),S.Q[i]))}};
const SPEED={walk:120,run:251,sprint:510},parts=[];
const head=Buffer.alloc(20);head.writeUInt32LE(0x44525453,0);head.writeUInt32LE(2,4);head.writeUInt32LE(tracks,8);head.writeUInt32LE(22,12);head.writeFloatLE(60,16);parts.push(head);
for(const n of names){const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length,0);b.write(n,2,'ascii');parts.push(b)}
[['f','raven'],['m','hush']].forEach(([body,who],bi)=>{const r=new Rig(mov,driver,who),own=body=='m'?new Rig(mov,J('real/m.json'),who):null;
 ['none','rifle','pistol'].forEach((hands,hi)=>['walk','run','sprint'].forEach((gait,gi)=>{
  setGun(hands);const long=hands=='rifle'&&gait!='sprint',b=build(r,body,hands,gait);if(long)room(r,body,b);const legs=own&&build(own,body,hands,gait);
  const n=Math.ceil(b.dur*60-1e-4),rows=[];let last=null,miss=0,over=0;
  for(let i=0;i<=n;i++){const t=Math.min(i/60,b.dur),u=t/b.dur-b.mine.k,S=b.full(((u%1)+1)%1);
   if(hands!='none'){const k=hold(r,S,b.hold,((u%1)+1)%1,long);miss=Math.max(miss,k.miss);over=Math.max(over,k.over)}
   seat(r,S);
   let p=r.P(S,'pelvis');
   if(own){const O=legs.full(((u%1)+1)%1);p=own.P(O,'pelvis');for(const b of LEGS)S.Q[r.at[b]]=norm4(mul(mul(own.Q(O,b),[-1,-1,-1,1].map((s,i)=>s*own.ref[own.at[b]].q[i])),r.ref[r.at[b]].q))}
   const row=[t,...p,0];names.forEach((b,k)=>{let q=r.local(S,b);if(last&&q.reduce((s,x,j)=>s+x*last[5+4*k+j],0)<0)q=q.map(x=>-x);row.push(...q)});rows.push(last=row)}
  const h=Buffer.alloc(24);h.writeInt32LE(bi,0);h.writeInt32LE(hi,4);h.writeInt32LE(gi+1,8);h.writeFloatLE(SPEED[gait],12);h.writeFloatLE(b.dur,16);h.writeInt32LE(rows.length,20);
  parts.push(h,Buffer.from(Float32Array.from(rows.flat()).buffer));
  console.log(who.padEnd(6),hands.padEnd(7),gait.padEnd(7),b.dur.toFixed(3)+' s',rows.length,'samples, phase',b.mine.k.toFixed(3),'support hand off by',miss.toFixed(1),'cm, wrist over by',over.toFixed(0))}))});
process.env.DRIVER='1';
const C=await at('../step-compare/core.mjs'),{stand,ROOM}=await at('../step-compare/stand.mjs');
['f','m'].forEach((body,bi)=>['rifle','pistol'].forEach((hands,hi)=>{
 const r=C.rig(body),{S,k}=stand(r,body,hands,hands=='rifle'?ROOM[body]:undefined);seat(r,S);
 const pose=[...r.P(S,'pelvis'),0,...names.flatMap(b=>r.local(S,b))],h=Buffer.alloc(24);[bi,hi+1,0].forEach((v,i)=>h.writeInt32LE(v,4*i));h.writeFloatLE(1/60,16);h.writeInt32LE(2,20);
 parts.push(h,Buffer.from(Float32Array.from([0,...pose,1/60,...pose]).buffer));
 console.log(['raven','hush'][bi].padEnd(6),hands.padEnd(7),'stand   support hand off by',k.miss.toFixed(1),'cm, wrist over by',k.over.toFixed(0))}));
const data=Buffer.concat(parts);
if(check){const bad=OUT.filter(f=>!fs.existsSync(f)||!fs.readFileSync(f).equals(data));if(bad.length){console.error('Out of date:',bad.join(', '));process.exit(1)}console.log('Up to date')}
else for(const f of OUT)fs.writeFileSync(f,data);
