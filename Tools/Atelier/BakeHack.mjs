#!/usr/bin/env node
// Records the Terminal gesture at the outer gate device for the game, without a browser or Unreal:
//   node Tools/Atelier/BakeHack.mjs [--check]      target: Motion/Hack.bin
// Only the hands: the game stows and draws the weapon itself (PryorsHackGesture.cpp).
// HACK v1 LE: magic, u32 version/bones/takes, f32 Hz, names (u16 + ASCII), then per take u32 body/part/frames,
// and per frame the Terminal, the plug and the bones as int16 XYZ in 0.1 mm and XYZW in SNORM16. Hidden: zero rotation.
// Parts: 0 way in (from the weapon away to the keys), 1 hold with the finger up, 2 the same with the key pressed (both one
// breath, looped), 3 way out (from the last press to the weapon, and .2 s more to blend).
// Positions in component space, rotations relative to the bind pose, as in Unlock.bin.
import fs from'node:fs';import path from'node:path';import assert from'node:assert/strict';import{fileURLToPath,pathToFileURL}from'node:url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..'),study=path.join(root,'output/bairro/portao/gesto');
const{load}=await import(pathToFileURL(path.join(study,'tools/load.mjs'))),{STOW,IN,OUT,PLUG,LOCK,EXIT,times}=await import(pathToFileURL(path.join(study,'study.js'))),{mul,inv,rot,add,sub,len,dot,unit,cross,tpt}=await import(pathToFileURL(path.join(study,'base/math.js')));
const HZ=100,FADE=.2,HOLD=3,BREATH=1.4,names=JSON.parse(fs.readFileSync(path.join(here,'BakeCash.bones.json'),'utf8')).filter(n=>!/^(thigh|calf|foot|ball)/.test(n));
assert.deepEqual([STOW,IN.take,IN.plug,IN.let,IN.key,OUT.take,OUT.pull,OUT.let,OUT.draw],[.28,1.02,1.4,1.48,1.86,.32,.44,.52,.7]);
const chunks=[];let worst=0,frames=0,seat=0,cable=1;
const u32=(...v)=>chunks.push(Buffer.from(Uint32Array.from(v).buffer)),f32=(...v)=>chunks.push(Buffer.from(Float32Array.from(v).buffer));
const key=(o,at,p,q)=>{const n=q?Math.hypot(...q):1,v=[...(p??[0,0,0]).map(x=>x*100),...(q??[0,0,0,0]).map(x=>x/n*32767)];
 v.forEach((x,i)=>{assert(Number.isFinite(x)&&Math.abs(x)<=32767.5);o[at+i]=Math.round(x);if(i<3)worst=Math.max(worst,Math.abs(o[at+i]-x)/100)})};
chunks.push(Buffer.from('HACK'));u32(1,names.length,8);f32(HZ);
for(const n of names){const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length);b.write(n,2,'ascii');chunks.push(b)}
for(const[body,who]of['raven','hush'].entries()){const{rig:r,u}=load(who),p=u.plan(HOLD,[]),T=times(HOLD);
 for(const[part,from,to]of[[0,STOW,IN.key],[1,IN.key,IN.key+BREATH],[2,IN.key,IN.key+BREATH],[3,T.x,T.d+FADE]]){
  const count=Math.round((to-from)*HZ)+1,out=new Int16Array(count*(2+names.length)*7);let at=0;assert(Math.abs((to-from)*HZ+1-count)<1e-6);
  for(let f=0;f<count;f++){const t=from+f/HZ;p.hits=part==2?[t]:[];const o=u.work(p,t,{state:0,from:0,mix:1,clock:t,clock0:0,armed:true});
   for(const x of[o.term,o.plug]){key(out,at,x?.p,x?.q);at+=7}
   for(const n of names){const i=r.at[n];key(out,at,o.S.P[i],mul(o.S.Q[i],inv(r.ref[i].q)));at+=7}
   if(o.term){if(t>=p.plug&&t<p.xtake)seat=Math.max(seat,len(sub(tpt(o.plug,[0,0,PLUG.tip]),add(LOCK,[0,1.3,0]))));
    // The spline mesh needs an up axis the curve never runs along: the same one as CableUp in PryorsHackGesture.cpp.
    const c=u.cable(o.term,o.plug);for(let k=0;k<=24;k++){const v=k/24,w=1-v,d=[0,1,2].map(i=>3*(w*w*(c[1][i]-c[0][i])+2*w*v*(c[2][i]-c[1][i])+v*v*(c[3][i]-c[2][i])));cable=Math.min(cable,len(cross(unit(d),unit([1,1,-1]))))}}}
  u32(body,part,count);chunks.push(Buffer.from(out.buffer));frames+=count}}
const bytes=Buffer.concat(chunks);assert(worst<.0051&&seat<.01&&cable>.3);console.log({bones:names.length,frames,bytes:bytes.length,worst,seat,cable});
for(const f of['Assets/Characters/Motion/Hack.bin','Content/Pryors/Motion/Hack.bin'])if(process.argv.includes('--check'))assert(fs.readFileSync(path.join(root,f)).equals(bytes),f+' is out of date');else fs.writeFileSync(path.join(root,f),bytes);
