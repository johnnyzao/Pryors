#!/usr/bin/env node
// Records the approved fist through the glass for the game, without a browser or Unreal:
//   node Tools/Atelier/BakeSmash.mjs [--check]      target: Motion/Smash.bin
// Reads the study in output/glass-compare, which stays out of Git. Both bodies are solved on the joints of the game's driver
// (SK_Model_F), so the result must not go through RetargetDriver.py.
// The torso, the head and the free arm. The weapon stays in the other hand, which keeps the pose of the game (PryorsSmash.cpp).
// SMSH v2 LE: magic, u32 version/bones/takes, f32 Hz, names (u16 + ASCII), then per take u32 body/model/crouched/frames and
// f32 hold and the struck point of the glass XYZ, and per frame the way and the turn of the hips and the bones as int16 XYZ in
// 0.1 mm and XYZW in SNORM16. Positions in component space, rotations relative to the bind pose. The blow alone: the game
// brings it in and out (Mix). Mirrored in the game for the left shoulder.
import fs from'node:fs';import path from'node:path';import assert from'node:assert/strict';import{fileURLToPath,pathToFileURL}from'node:url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..'),study=path.join(root,'output/glass-compare');
const{CASES,HZ,LAST,AGAIN,load,solve,math}=await import(pathToFileURL(path.join(study,'game.mjs'))),{mul,inv,sub}=math;
assert.equal(LAST,.42);assert.equal(AGAIN,.5);
const names=JSON.parse(fs.readFileSync(path.join(here,'BakeCash.bones.json'),'utf8')).filter(n=>!/^(thigh|calf|foot|ball)/.test(n)&&!/_r$/.test(n));
const chunks=[];let worst=0,frames=0,takes=0;
const u32=(...v)=>chunks.push(Buffer.from(Uint32Array.from(v).buffer)),f32=(...v)=>chunks.push(Buffer.from(Float32Array.from(v).buffer));
const key=(o,at,p,q)=>{const n=Math.hypot(...q),v=[...p.map(x=>x*100),...q.map(x=>x/n*32767)];v.forEach((x,i)=>{assert(Number.isFinite(x)&&Math.abs(x)<=32767.5);o[at+i]=Math.round(x);if(i<3)worst=Math.max(worst,Math.abs(o[at+i]-x)/100)})};
for(const[b,who]of['raven','hush'].entries()){const rig=load(who);for(const c of CASES){
 const{r,F}=solve(who,c,rig),hip=r.at.pelvis,out=new Int16Array(F.length*(1+names.length)*7);let at=0;
 for(const{raw:S,base}of F){key(out,at,sub(S.P[hip],base.P[hip]),mul(S.Q[hip],inv(base.Q[hip])));at+=7;
  for(const n of names){const i=r.at[n];key(out,at,S.P[i],mul(S.Q[i],inv(r.ref[i].q)));at+=7}}
 // The glass itself. The study already keeps the joints behind it by the skin of each body.
 const glass=c.top?[c.x,c.reach,c.at]:[c.x,c.front+c.glass,c.z];
 u32(b,c.model,c.st,F.length);f32(c.T,...glass);chunks.push(Buffer.from(out.buffer));frames+=F.length;takes++}}
const head=[Buffer.from('SMSH'),Buffer.from(Uint32Array.from([2,names.length,takes]).buffer),Buffer.from(Float32Array.from([HZ]).buffer)];
for(const n of names){const x=Buffer.alloc(2+n.length);x.writeUInt16LE(n.length);x.write(n,2,'ascii');head.push(x)}
const bytes=Buffer.concat([...head,...chunks]);assert(worst<.0051);console.log({bones:names.length,takes,frames,bytes:bytes.length,worst});
for(const f of['Assets/Characters/Motion/Smash.bin','Content/Pryors/Motion/Smash.bin'])if(process.argv.includes('--check'))assert(fs.readFileSync(path.join(root,f)).equals(bytes),f+' is out of date');else fs.writeFileSync(path.join(root,f),bytes);
