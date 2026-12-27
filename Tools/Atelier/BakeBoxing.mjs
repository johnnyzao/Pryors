// Quaternius UAL1_Standard.fbx (CC0), Punch_Jab and Punch_Cross. In Blender 4.5,
// sample the armature in world cm on every integer frame, in the order
// upperarm_l, upperarm_r, lowerarm_l, hand_l, lowerarm_r, hand_r (XYZ).
// Use the original length ratios but shorten the hold and return to one guard.
// Run from the project root with node Tools/Atelier/BakeBoxing.mjs [--check].
import fs from 'node:fs';
import {Rig} from './Collection/rig.js';
import {axis, mul, inv, mix, clamp, ease, norm4, sub, len, DEG} from './Collection/math.js';

const read = path => JSON.parse(fs.readFileSync(path));
const source = read('Assets/Characters/Motion/Boxing.json');
const movement = read('Tools/Atelier/Downed/source/movimento.json');
const skeleton = read('Tools/Atelier/StudyRig.json');
movement.ref = movement.bones.map(b => [...skeleton[b].position, ...skeleton[b].world]);
const rig = new Rig(movement, {bones:{}}, 'driver');
const X=[1,0,0], Y=[0,1,0], Z=[0,0,1];
const count=40, contact=18;
const names = rig.B.filter(n=>/^(spine_|neck_|head$|clavicle_|upperarm_[lr]$|lowerarm_[lr]$|hand_|(thumb|index|middle|ring|pinky)_0)/.test(n));

function channels(cross, phase) {
    const frames=cross ? source.Cross : source.Jab;
    const touch=cross ? 9 : 7, last=frames.length-1;
    const at=phase<=.45 ? touch*phase/.45 : touch+(last-touch)*(phase-.45)/.55;
    const i=Math.min(last-1, Math.floor(at)), t=at-i;
    // Widen the two-frame outbound motion by a short symmetric filter.
    const smooth=k=>frames[clamp(k,0,last)].map((v,j)=>
        .5*v+.25*(frames[clamp(k-1,0,last)][j]+frames[clamp(k+1,0,last)][j]));
    const row=mix(smooth(i),smooth(i+1),t);
    const guard=source.Jab[0];
    const hand=cross ? 16 : 10;
    const extent=ease(0,.12,phase)*(1-ease(.87,1,phase))*clamp((row[hand]-guard[hand])/(smooth(touch)[hand]-guard[hand]));
    const turn=Math.atan2(row[1]-row[4],row[3]-row[0])*DEG;
    const shoulder=clamp(turn*.46,-22,27);
    return {extent,shoulder,row};
}

function pose(cross,phase) {
    const S=rig.fk({L:rig.LQ,pelvis:rig.LP[rig.at.pelvis]});
    const {extent:e,row}=channels(cross,phase);
    const lead=channels(cross,phase+.032*Math.sin(Math.PI*phase)).shoulder;
    const settle=ease(0,.12,phase)*(1-ease(.87,1,phase));
    const yaw=10+(lead-10)*settle;
    const lean=-7-6*e-1.6*e*Math.exp(-(((phase-.45)/.055)**2));
    for(let i=1;i<=5;i++) rig.turn(S,'spine_0'+i,mul(axis(Z,yaw/5),axis(X,lean/5)));
    for(let i=1;i<=2;i++) rig.turn(S,'neck_0'+i,mul(axis(X,(-lean-5)/2),axis(Z,-yaw/2)));
    const home=rig.P(S,'neck_01');
    for(const side of 'lr') {
        const sign=side==='l'?1:-1, active=side===(cross?'r':'l'), reach=active?e:0;
        const offset=side==='l'?6:12;
        rig.turn(S,'clavicle_'+side,mul(axis(Z,sign*(6+14*reach)),axis(Y,-sign*(4+9*reach))));
        // The non-striking hand covers the jaw even when the source pulls it behind the body.
        const guard=[sign*(side==='l'?14:16),side==='l'?26:19,-1];
        const striking=[sign*3,71,3];
        const goal=mix(guard,striking,reach);
        const travel=settle*(1-reach);
        goal[0]+=sign*travel*clamp((Math.abs(row[offset+3])-Math.abs(source.Jab[0][offset+3]))*.3,-2,3);
        goal[2]+=travel*clamp((row[offset+5]-source.Jab[0][offset+5])*.38,-4,2);
        const flare=clamp((Math.abs(row[offset])-20)*.012,-.08,.16);
        const pole=[sign*(.39+flare*travel+.28*reach),-.15,-1];
        const wrist=rig.join(side,{twist:-12-55*reach,flex:0,dev:0});
        rig.arm(S,side,home.map((x,j)=>x+goal[j]),pole,{l:wrist});
        const fist={};
        for(const digit of ['pinky','ring','middle','index','thumb']) {
            const angles=digit==='thumb'?[14,26,34]:[57,73,43];
            angles.forEach((angle,j)=>{
                const key=digit+'_0'+(j+1);
                fist[key]=mul(rig.LQ[rig.at[key+'_'+side]],axis(Z,-angle));
            });
        }
        rig.fingers(S,side,fist);
    }
    return S;
}

const parts=[Buffer.from('BOX1')];
const word=n=>{const b=Buffer.alloc(2); b.writeUInt16LE(n);parts.push(b)};
word(count+1);word(names.length);
for(const n of names) {word(n.length);parts.push(Buffer.from(n))}
const guard=pose(false,0);
for(const cross of [false,true]) {
    const reaches=[];
    let maxStep=0, previous;
    const wrist=cross?'hand_r':'hand_l';
    for(let f=0;f<=count;f++) {
        const S=pose(cross,f/count);
        for(const [joint,[v,[lo,hi]]] of Object.entries(rig.angles(S)))
            if(!(v>=lo && v<=hi)) throw Error(joint+' '+v+' at '+f);
        const hand=rig.P(S,wrist);
        reaches.push(hand[1]);
        if(previous)maxStep=Math.max(maxStep,len(sub(hand,previous)));
        previous=hand;
        const output=Buffer.alloc(8*names.length);
        names.forEach((n,j)=>{
            const q=norm4(rig.basis(S,n));
            if(f===0 || f===count) {
                if(Math.abs(mul(q,inv(rig.basis(guard,n)))[3])<.999999)throw Error('Guard seam '+n);
            }
            q.forEach((v,k)=>{
                if(!Number.isFinite(v))throw Error(n);
                output.writeInt16LE(Math.round(v*32767),j*8+k*2);
            });
        });
        parts.push(output);
    }
    const best=Math.max(...reaches);
    console.log(cross?'Cross':'Jab',{peak:reaches.indexOf(best)/count,reach:best,atContact:reaches[contact],maxStep});
    if(best-reaches[contact]>.001 || best<60 || maxStep>18) throw Error('Contact or speed');
}
const data=Buffer.concat(parts), path='Content/Pryors/Motion/Boxing.bin';
if(process.argv.includes('--check')) {
    if(!fs.readFileSync(path).equals(data))throw Error('Outdated boxing clip');
} else fs.writeFileSync(path,data);
