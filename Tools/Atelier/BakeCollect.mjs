import fs from 'node:fs';
import {Rig} from './Collection/rig.js';
import {evaluate, MODES} from './Collection/collect.js';
import {mix} from './Collection/math.js';

// Bake the approved study onto the native pickup clock, retaining its grip events.
const read=n=>JSON.parse(fs.readFileSync('Tools/Atelier/Downed/source/'+n+'.json'));
const motion=read('movimento');
motion.clips.parado=JSON.parse(fs.readFileSync('Tools/Atelier/Collection/Idle.json'));
const rig=new Rig(motion,read('hush'),'hush');
const names=JSON.parse(fs.readFileSync('Tools/Atelier/BakeCash.bones.json'));
const table=names.map(n=>{const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length);b.write(n,2);return b});
for(const mode of ['bag','rifle']){
  const header=Buffer.alloc(40);header.write('CASH');
  [1,names.length,67,1].forEach((v,i)=>header.writeUInt32LE(v,4+4*i));
  [60,1.1,.32,.64,.98].forEach((v,i)=>header.writeFloatLE(v,20+4*i));
  const keys=Buffer.alloc(67*(names.length+1)*14);
  let offset=0;
  function put(p,q){
    for(const v of [...p.map(x=>x*100),...q.map(x=>x*32767)]){
      if(!Number.isFinite(v))throw Error('Invalid pose');
      keys.writeInt16LE(Math.round(v),offset);offset+=2;
    }
  }
  let releaseRotation;
  for(let i=0;i<=66;i++){
    const t=i/60;
    const phase=t<.32?.15*t/.32:t<.64?.15+.5*(t-.32)/.32:.65+.35*(t-.64)/.46;
    const {S,palm,itemX}=evaluate(rig,{mode,phase:'loop',t:phase*MODES[mode].loopDur});
    const fall=Math.max(0,Math.min(1,(t-.64)/.34));
    const end=mode==='bag'?[-7,24,106]:[16,-24,119];
    if(t<=.65)releaseRotation=itemX?.q??[0,0,0,1];
    put(mix(palm,end,fall*fall*(3-2*fall)),releaseRotation);
    for(const n of names)put(rig.P(S,n),rig.basis(S,n));
  }
  const file='Content/Pryors/Motion/'+(mode==='bag'?'CollectFront':'CollectSide')+'.bin';
  const data=Buffer.concat([header,...table,keys]);
  if(process.argv.includes('--check')){if(!fs.readFileSync(file).equals(data))throw Error(file)}
  else fs.writeFileSync(file,data);
  console.log(file,data.length);
}
