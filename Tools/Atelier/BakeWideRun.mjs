// Writes Assets/Characters/Motion/RunWide.bin and Content/Pryors/Motion/RunWide.bin: the run at its full pace of 400 cm/s,
// approved on 30 December 2026, with empty hands, with a long gun and with a pistol, for Raven and for Hush. The run of
// Stride.bin, made at 251 cm/s, stays for the slower paces.
//   node Tools/Atelier/BakeWideRun.mjs [--check]
// Reads the approved study in output/run-stride, which stays out of Git. Both bodies are solved on the joints of the game's
// driver (SK_Model_F), so the result must not go through RetargetDriver.py. Hush's hips and legs are the ones of his own body.
// Layout: 'WIDE', version 1, tracks, clips, 60 Hz, the Gesture 11 track names in order, then each clip: body (0 Raven,
// 1 Hush), hands (0 empty, 1 long gun, 2 pistol), ground speed in cm/s, duration, frames and samples (time, pelvis x y z, 0,
// local rotations). The phase is the one of the run of Stride.bin, so every gait shares its feet.
import fs from 'fs';import path from 'path';import{fileURLToPath,pathToFileURL}from'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),STUDY=path.join(ROOT,'output/run-stride');
const OUT=['Assets/Characters/Motion/RunWide.bin','Content/Pryors/Motion/RunWide.bin'].map(p=>path.join(ROOT,p)),check=process.argv.includes('--check');
const gesture=fs.readFileSync(path.join(ROOT,'Content/Pryors/Motion/Gesture11.bin')),tracks=gesture.readUInt32LE(8),names=[];
for(let i=0,o=20;i<tracks;i++){const n=gesture.readUInt16LE(o);names.push(gesture.toString('ascii',o+2,o+2+n));o+=2+n}
process.chdir(STUDY);
const at=p=>import(pathToFileURL(path.join(STUDY,p)).href),{Rig}=await at('../preview_base/base/rig.js'),{setGun,hold,build,room,WIDE}=await at('wide.mjs'),{mul,cross,sub,dot,unit,rot,norm4}=await at('../preview_base/base/math.js');
const J=p=>JSON.parse(fs.readFileSync(path.join(STUDY,p))),mov=J('../preview_base/base/data/movimento.json'),driver=J('real/f.json'),LEGS=['pelvis',...['l','r'].flatMap(s=>['thigh_','calf_','foot_','ball_'].map(b=>b+s))];
// The study places the elbow and the wrist by hand. The game only keeps rotations, so each arm bone is aimed at the next joint.
const seat=(r,S)=>{for(const s of'lr')for(const[a,b]of[['upperarm_','lowerarm_'],['lowerarm_','hand_']]){const i=r.at[a+s],j=r.at[b+s],from=unit(rot(S.Q[i],r.LP[j])),to=unit(sub(S.P[j],S.P[i])),c=cross(from,to);S.Q[i]=norm4(mul(norm4([...c,1+dot(from,to)]),S.Q[i]))}};
const parts=[],head=Buffer.alloc(20);head.write('WIDE',0,'ascii');head.writeUInt32LE(1,4);head.writeUInt32LE(tracks,8);head.writeUInt32LE(6,12);head.writeFloatLE(60,16);parts.push(head);
for(const n of names){const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length,0);b.write(n,2,'ascii');parts.push(b)}
[['f','raven'],['m','hush']].forEach(([body,who],bi)=>{const r=new Rig(mov,driver,who),own=body=='m'?new Rig(mov,J('real/m.json'),who):null;
 ['none','rifle','pistol'].forEach((hands,hi)=>{setGun(hands);const long=hands=='rifle',b=build(r,body,hands,'run',WIDE);
  // The weapon keeps the place it has in the run of Stride.bin.
  if(long){const was=build(r,body,hands,'run');room(r,body,was);b.hold.free=was.hold.free}
  const legs=own&&build(own,body,hands,'run',WIDE),n=Math.ceil(b.dur*60-1e-4),rows=[];let last=null,miss=0,over=0;
  for(let i=0;i<=n;i++){const t=Math.min(i/60,b.dur),u=t/b.dur-b.mine.k,x=((u%1)+1)%1,S=b.full(x);
   if(hands!='none'){const k=hold(r,S,b.hold,x,long);miss=Math.max(miss,k.miss);over=Math.max(over,k.over)}
   seat(r,S);let p=r.P(S,'pelvis');
   if(own){const O=legs.full(x);p=own.P(O,'pelvis');for(const b of LEGS)S.Q[r.at[b]]=norm4(mul(mul(own.Q(O,b),[-1,-1,-1,1].map((s,i)=>s*own.ref[own.at[b]].q[i])),r.ref[r.at[b]].q))}
   const row=[t,...p,0];names.forEach((b,k)=>{let q=r.local(S,b);if(last&&q.reduce((s,x,j)=>s+x*last[5+4*k+j],0)<0)q=q.map(x=>-x);row.push(...q)});rows.push(last=row)}
  const h=Buffer.alloc(20);h.writeInt32LE(bi,0);h.writeInt32LE(hi,4);h.writeFloatLE(WIDE.v,8);h.writeFloatLE(b.dur,12);h.writeInt32LE(rows.length,16);
  parts.push(h,Buffer.from(Float32Array.from(rows.flat()).buffer));
  console.log(who.padEnd(6),hands.padEnd(7),b.dur.toFixed(3)+' s',rows.length,'samples, support hand off by',miss.toFixed(1),'cm, wrist over by',over.toFixed(0))})});
const data=Buffer.concat(parts);
if(check){const bad=OUT.filter(f=>!fs.existsSync(f)||!fs.readFileSync(f).equals(data));if(bad.length){console.error('Out of date:',bad.join(', '));process.exit(1)}console.log('Up to date')}
else for(const f of OUT)fs.writeFileSync(f,data);
