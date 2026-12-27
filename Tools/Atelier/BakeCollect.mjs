// Records the loot gesture for the game: node Tools/Atelier/BakeCollect.mjs [--check]
// Content/Pryors/Motion/Collect.bin holds one closed cycle, standing and crouched. Every key is the turn of a bone from its
// rest pose, so it fits any body. The game keeps the length of the bones, the legs, and the arm that holds the weapon.
import fs from 'node:fs';
import {Rig} from './Collection/rig.js';
import {reach} from './Collection/reach.js';

process.chdir(new URL('../..',import.meta.url).pathname.replace(/^\/([A-Za-z]:)/,'$1'));
const read=n=>JSON.parse(fs.readFileSync('Tools/Atelier/'+n+'.json'));
const FRAMES=48,FILE='Content/Pryors/Motion/Collect.bin';
const rig=new Rig(read('Downed/source/movimento'),read('Downed/source/hush'),'hush');
const names=read('BakeCash.bones').filter(n=>!/^(thigh|calf|foot|ball)/.test(n));
const parts=[Buffer.from('REAC')],head=Buffer.alloc(12);
[1,names.length,FRAMES].forEach((v,i)=>head.writeUInt32LE(v,4*i));
parts.push(head);
for(const n of names){const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length);b.write(n,2);parts.push(b)}
for(const low of [false,true])for(let f=0;f<FRAMES;f++){
  const S=reach(rig,f/FRAMES,low),keys=Buffer.alloc(names.length*8);
  names.forEach((n,i)=>rig.basis(S,n).forEach((v,k)=>{
    if(!Number.isFinite(v))throw Error('Invalid pose: '+n);
    keys.writeInt16LE(Math.round(v*32767),i*8+k*2);
  }));
  parts.push(keys);
}
const data=Buffer.concat(parts);
if(process.argv.includes('--check')){if(!fs.readFileSync(FILE).equals(data))throw Error(FILE+' is out of date')}
else fs.writeFileSync(FILE,data);
console.log(FILE,data.length);
