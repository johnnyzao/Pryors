#!/usr/bin/env node
// Records the approved blows at a glass with the weapon in the hands, without a browser or Unreal:
//   node Tools/Atelier/BakeStrike.mjs [--check]      target: Motion/Strike.bin
// Reads the study in output/glass-weapon/game, which stays out of Git. Both bodies are solved on the joints of the game's
// driver (SK_Model_F), so the result must not go through RetargetDriver.py. The fist of an empty hand is BakeSmash.mjs.
// One take per weapon, body and aim (0 a standing front, 1 a crouched one, 2 the top of the counter). The blow always lands
// PRE seconds into the take: the game brings it in and out (Mix) and repeats it for a second blow.
// STRK v1 LE: magic, u32 version/moving/still/takes, f32 Hz and seconds before the blow, names (u16 + ASCII, the moving bones
// with the weapon last, then the fingers), then per take u32 weapon/body/aim/frames, f32 struck point XYZ, one key per finger
// at the blow, and per frame the way and the turn of the hips and the moving bones. Keys are int16 XYZ in 0.1 mm and XYZW in
// SNORM16, in component space, turned from the bind pose. The weapon keeps its own turn. Mirrored in the game for the left shoulder.
import fs from'node:fs';import path from'node:path';import assert from'node:assert/strict';import{fileURLToPath,pathToFileURL}from'node:url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..'),study=path.join(root,'output/glass-weapon/game');
const K=await import(pathToFileURL(path.join(study,'strikes.mjs'))),{mul,inv,sub,add,rot}=K.math,{HZ,PRE,POST,NAMES,AIMS}=K;
const all=JSON.parse(fs.readFileSync(path.join(here,'BakeCash.bones.json'),'utf8')).filter(n=>!/^(thigh|calf|foot|ball)/.test(n));
const finger=n=>/^(thumb|index|middle|ring|pinky)_/.test(n),moving=all.filter(n=>!finger(n)),still=all.filter(finger);
const chunks=[];let worst=0,takes=0;
const u32=(...v)=>chunks.push(Buffer.from(Uint32Array.from(v).buffer)),f32=(...v)=>chunks.push(Buffer.from(Float32Array.from(v).buffer));
const key=(o,at,p,q)=>{const n=Math.hypot(...q),v=[...p.map(x=>x*100),...q.map(x=>x/n*32767)];v.forEach((x,i)=>{assert(Number.isFinite(x)&&Math.abs(x)<=32767.5);o[at+i]=Math.round(x);if(i<3)worst=Math.max(worst,Math.abs(o[at+i]-x)/100)})};
const frames=Math.round((PRE+POST)*HZ)+1;
for(const[b,who]of['raven','hush'].entries()){const rg=K.load(who),r=rg.r,hip=r.at.pelvis;for(let d=0;d<NAMES.length;d++){
 const tuned=JSON.parse(fs.readFileSync(path.join(study,`t-${b}-${d}.json`),'utf8'));
 for(let a=0;a<AIMS.length;a++){const o=Object.assign(K.setup(rg,d,b,a),tuned[a]);assert.equal(tuned[a].kind,K.FAMILY[d]);
  const base=K.rest(o,0),out=new Int16Array(((1+moving.length+1)*frames+still.length)*7);let at=0;
  const bone=(S,n)=>{const i=r.at[n];key(out,at,S.P[i],mul(S.Q[i],inv(r.ref[i].q)));at+=7};
  const hit=K.pose(o,o.hit,base);for(const n of still)bone(hit.S,n);
  const glass=K.struck(o,hit.W),tip=rot(inv(hit.W.q),sub(glass,hit.W.p));
  for(let i=0;i<frames;i++){const at2=o.hit-PRE+i/HZ;o.push=[0,0,0];let x=K.pose(o,at2,base);
   // The blow stops at the glass instead of going through it.
   for(let n=0;n<4;n++){const p=add(x.W.p,rot(x.W.q,tip)),deep=a==2?(p[1]>glass[1]-7?glass[2]-p[2]:0):p[1]-glass[1];if(deep<.6)break;o.push=add(o.push,a==2?[0,0,deep]:[0,-deep,0]);x=K.pose(o,at2,base)}
   const{S,W}=x;key(out,at,sub(S.P[hip],base.P[hip]),mul(S.Q[hip],inv(base.Q[hip])));at+=7;for(const n of moving)bone(S,n);key(out,at,W.p,W.q);at+=7}
  assert.equal(at,out.length);u32(d,b,a,frames);f32(...glass);chunks.push(Buffer.from(out.buffer));takes++}}}
const head=[Buffer.from('STRK'),Buffer.from(Uint32Array.from([1,moving.length+1,still.length,takes]).buffer),Buffer.from(Float32Array.from([HZ,PRE]).buffer)];
for(const n of[...moving,'weapon',...still]){const x=Buffer.alloc(2+n.length);x.writeUInt16LE(n.length);x.write(n,2,'ascii');head.push(x)}
const bytes=Buffer.concat([...head,...chunks]);assert(worst<.0051);console.log({moving:moving.length+1,still:still.length,takes,frames,bytes:bytes.length,worst});
for(const f of['Assets/Characters/Motion/Strike.bin','Content/Pryors/Motion/Strike.bin'])if(process.argv.includes('--check'))assert(fs.readFileSync(path.join(root,f)).equals(bytes),f+' is out of date');else fs.writeFileSync(path.join(root,f),bytes);
