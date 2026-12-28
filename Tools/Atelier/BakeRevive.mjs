// Writes the assisted recovery of Assets/Characters/Motion/Downed and Content/Pryors/Motion/Downed: the knocked rest, both
// halves of the revive and the stand-up approved on 28 December 2026, for Raven (_f) and for Hush (_m).
//   node Tools/Atelier/BakeRevive.mjs [--check]
// Reads the approved study in output/revive-game, which stays out of Git. Both bodies are solved on the joints of the
// game's driver (SK_Model_F), so the result must not go through RetargetDriver.py.
// Layout: ERGB v2, as in PryorsDownClip.inl. The six heights are the ones of the driver itself, so a clip played whole is
// never corrected and only the blends with the crawl, the fall and the syringe are planted.
import fs from 'fs';import path from 'path';import{fileURLToPath,pathToFileURL}from'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),STUDY=path.join(ROOT,'output/revive-game'),HZ=60,END=5;
const DIRS=['Assets/Characters/Motion/Downed','Content/Pryors/Motion/Downed'].map(p=>path.join(ROOT,p)),check=process.argv.includes('--check');
process.chdir(STUDY);
const at=p=>import(pathToFileURL(path.join(STUDY,p)).href),L=await at('lib.mjs'),K=await at('skin.mjs'),{neu}=await at('make.mjs'),{mul,cross,sub,dot,unit,rot,norm4}=L.M;
const names=L.clip('downed').names,JOINTS=['hand_l','hand_r','calf_l','calf_r','ball_l','ball_r'];
// The study places the elbow and the wrist by hand. The game only keeps rotations, so each arm bone is aimed at the next joint.
const seat=(r,S)=>{for(const s of'lr')for(const[a,b]of[['upperarm_','lowerarm_'],['lowerarm_','hand_']]){const i=r.at[a+s],j=r.at[b+s],from=unit(rot(S.Q[i],r.LP[j])),to=unit(sub(S.P[j],S.P[i])),c=cross(from,to);S.Q[i]=norm4(mul(norm4([...c,1+dot(from,to)]),S.Q[i]))}};
// File, action of the study, first and last second on the clock of the revive. The crouched helper keeps the last pose:
// its breathing repeats every REST seconds, which PryorsDownClip.h knows as RestLoop.
const REST=2*Math.PI/1.9,TAKES=[['rest','id',0,7.5],['revive_patient','pt',0,END],['revive_stand','hs',0,END],['revive_low','hc',0,END],
 ['rise_helped','pt',END,8.33],['help_stand','hs',END,5.82],['help_low','hc',END,8.4+REST]];
let bad=[];
for(const b of'fm'){const m=K.load(b),done={};
 for(const[file,role,from,to]of TAKES){const q=done[role]??=neu(b,role,m),r=q.r,low=role=='hc',n=Math.ceil((to-from)*HZ-1e-6)+1,dur=to-from,rows=[];let moved=0;
  for(let i=0;i<n;i++){const t=from+Math.min(i/HZ,dur),S=q.raw(t),hand=['l','r'].map(s=>r.P(S,'hand_'+s));seat(r,S);
   const A=L.toLocal(r,S),F=L.fkL(r,{L:A.L,P:r.LP.map((p,k)=>k==r.at.pelvis?A.P[k]:p)});
   ['l','r'].forEach((s,k)=>moved=Math.max(moved,Math.hypot(...sub(hand[k],r.P(F,'hand_'+s)))));
   rows.push(i/HZ,...A.P[r.at.pelvis],...names.flatMap(x=>A.L[r.at[x]]),...JOINTS.map(x=>r.P(F,x)[2]))}
  const h=Buffer.alloc(24);h.writeUInt32LE(0x42475245,0);h.writeUInt32LE(2,4);h.writeUInt32LE(names.length,8);h.writeUInt32LE(n,12);h.writeFloatLE(HZ,16);h.writeFloatLE(dur,20);
  const data=Buffer.concat([h,...names.map(x=>{const y=Buffer.alloc(2+x.length);y.writeUInt16LE(x.length,0);y.write(x,2,'ascii');return y}),Buffer.from(Float32Array.from(rows).buffer)]);
  for(const d of DIRS){const f=path.join(d,`${file}_${b}.bin`);if(check){if(!fs.existsSync(f)||!fs.readFileSync(f).equals(data))bad.push(f)}else fs.writeFileSync(f,data)}
  if(!check)console.log(`${file}_${b}`.padEnd(18),dur.toFixed(2)+' s',n,'frames, hands moved by the rotations alone',moved.toFixed(2),'cm')}}
if(bad.length){console.error('Out of date:\n'+bad.join('\n'));process.exit(1)}
if(check)console.log('Up to date');
