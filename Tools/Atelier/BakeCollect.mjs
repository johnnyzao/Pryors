// Records the loot gesture for the game: node Tools/Atelier/BakeCollect.mjs [--check]
// Content/Pryors/Motion/Collect.bin holds seven stances of 48 frames: one closed cycle standing, four crouched (empty hands and
// with a gun, each on the floor and over a table) and the way out of empty hands for floor and table. Every key is the turn of
// a bone from its rest pose, so it fits any body. The game keeps the length of the bones, the legs, and the arm with the weapon.
import fs from 'node:fs';
import {Rig} from './Collection/rig.js';
import {reach} from './Collection/reach.js';
import {crouched} from './Collection/crouched.js';

process.chdir(new URL('../..',import.meta.url).pathname.replace(/^\/([A-Za-z]:)/,'$1'));
const read=n=>JSON.parse(fs.readFileSync('Tools/Atelier/'+n+'.json'));
const FRAMES=48,FILE='Content/Pryors/Motion/Collect.bin';
const rig=new Rig(read('Downed/source/movimento'),read('Downed/source/hush'),'hush');
const names=read('BakeCash.bones').filter(n=>!/^(thigh|calf|foot|ball)/.test(n));
const parts=[Buffer.from('REAC')],head=Buffer.alloc(12);
[2,names.length,FRAMES].forEach((v,i)=>head.writeUInt32LE(v,4*i));
parts.push(head);
for(const n of names){const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length);b.write(n,2);parts.push(b)}
const low=Array.from({length:FRAMES},(_,f)=>{const S=reach(rig,f/FRAMES,true);return Object.fromEntries(names.map(n=>[n,rig.basis(S,n)]))});
const standing=Array.from({length:FRAMES},(_,f)=>{const S=reach(rig,f/FRAMES,false);return names.map(n=>rig.basis(S,n))});
for(const stance of [standing,...crouched(rig,{...read('Collection/crouched'),other:low},names,FRAMES)])for(const pose of stance){
  const keys=Buffer.alloc(names.length*8);
  pose.forEach((q,i)=>q.forEach((v,k)=>{
    if(!Number.isFinite(v))throw Error('Invalid pose: '+names[i]);
    keys.writeInt16LE(Math.round(v*32767),i*8+k*2);
  }));
  parts.push(keys);
}
const data=Buffer.concat(parts);
if(process.argv.includes('--check')){if(!fs.readFileSync(FILE).equals(data))throw Error(FILE+' is out of date')}
else fs.writeFileSync(FILE,data);
console.log(FILE,data.length);
