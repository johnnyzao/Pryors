import {add,sub,mul,inv,rot,axis,mix,lerp,slerp,ease,clamp,norm4,near} from './math.js';

const X=[1,0,0], Y=[0,1,0], Z=[0,0,1], TAU=2*Math.PI;
const wrap=t=>t-Math.floor(t);
const timing=loopDur=>({inDur:loopDur*.55,loopDur,outDur:loopDur*.45});
export const MODES={bag:timing(1.7),rifle:timing(1.8),pistol:timing(1.8)};
export function timeline(mode,phase='all'){
  const {inDur:a,loopDur:b,outDur:c}=MODES[mode];
  const duration={in:a,loop:b,out:c,all:a+2*b+c}[phase];
  return {duration,evalAt(t){
    if(phase!=='all')return {stage:phase,u:phase==='loop'?wrap(t/b):clamp(t/duration)};
    const x=wrap(t/duration)*duration;
    if(x<a)return {stage:'in',u:x/a};
    if(x<a+2*b)return {stage:'loop',u:wrap((x-a)/b)};
    return {stage:'out',u:(x-a-2*b)/c};
  }};
}

// A cyclic filter on the recorded base keeps its support phase across the full replay seam.
const filtered=new WeakMap();
export function base(rig,stance,time){
  let bank=filtered.get(rig);
  if(!bank)filtered.set(rig,bank={});
  const clip=rig.mov.clips[stance], n=clip.frames-1;
  if(!bank[stance]){
    const raw=Array.from({length:n},(_,i)=>rig.clip(stance,i/n*clip.duration));
    const radius=stance==='andar'?2:4;
    bank[stance]=raw.map((pose,i)=>{
      const samples=Array.from({length:radius*2+1},(_,j)=>raw[(i+n+j-radius)%n]);
      const weights=samples.map((_,j)=>Math.exp(-.5*((j-radius)/(radius*.52))**2));
      const total=weights.reduce((a,b)=>a+b);
      function avg(data){
        const out=data[0].map(()=>0);
        data.forEach((v,j)=>v.forEach((x,k)=>out[k]+=x*weights[j]/total));
        return out;
      }
      return {pelvis:avg(samples.map(s=>s.pelvis)),L:pose.L.map((q,k)=>
        norm4(avg(samples.map(s=>near(q,s.L[k])))))};
    });
  }
  const bankFrames=bank[stance];
  const phase=stance==='baixo'?.38+.034*Math.sin(TAU*time):wrap(time);
  const x=phase*n,i=Math.floor(x),a=bankFrames[i],b=bankFrames[(i+1)%n];
  return rig.fk({pelvis:mix(a.pelvis,b.pelvis,x-i),L:a.L.map((q,k)=>slerp(q,b.L[k],x-i))});
}

// Stagger the outer fingers. Thumb opposition lags the knuckles on closure.
function fingers(rig,S,side,amount,strength){
  const shape={},left=side==='l';
  for(const [j,name] of ['index','middle','ring','pinky','thumb'].entries()){
    const bend=amount*(j===4?.65:.93+.045*j);
    for(let i=1;i<=3;i++){
      const bone=name+'_0'+i,ref=rig.LQ[rig.at[bone+'_'+side]];
      if(!ref)continue;
      shape[bone]=mul(ref,axis(left?Y:Z,(left?1:-1)*bend*[0,52,68,42][i]));
    }
  }
  rig.fingers(S,side,shape,strength);
}

// Solve in component space, then blend rotations in the parent frame.
// This preserves bone lengths even at the entry and exit of the overlay.
function arm(rig,S,s,target,pole,wrist,w){
  const bones=['upperarm_','lowerarm_','hand_'].map(b=>b+s);
  const original=bones.map(b=>rig.local(S,b));
  const twistBones=['lowerarm_twist_01_','lowerarm_twist_02_'].map(b=>b+s);
  const twist=twistBones.map(b=>rig.local(S,b));
  rig.arm(S,s,target,pole,{l:rig.join(s,wrist)});
  if(w===1)return;
  const solved=bones.map(b=>rig.local(S,b));
  const roll=twistBones.map(b=>rig.local(S,b));
  function apply(b,a,q){
    const i=rig.at[b];
    rig.set(S,i,mul(S.Q[rig.par[i]],slerp(a,q,w)),S.P[i]);
  }
  bones.forEach((b,i)=>apply(b,original[i],solved[i]));
  twistBones.forEach((b,i)=>apply(b,twist[i],roll[i]));
}

// Ease the sleeve into the final upper-arm roll without changing the elbow hinge or the grip.
function distributeRoll(rig,S,side,weight){
  const bone='upperarm_'+side,i=rig.at[bone];
  const delta=mul(inv(rig.LQ[i]),rig.local(S,bone));
  const spin=near([0,0,0,1],norm4([delta[0],0,0,delta[3]]));
  for(const [suffix,share] of [['01',.65],['02',.30]]){
    const j=rig.at['upperarm_twist_'+suffix+'_'+side];
    S.Q[j]=mul(rig.Q(S,bone),mul(slerp([0,0,0,1],inv(spin),share*weight),rig.DQ[j]));
  }
}

const gripFrames=new WeakMap();
const onTable=[18,50,94];
export const pickupPhase=.15;
export const releasePhase=.65;
const wave=v=>.5-.5*Math.cos(TAU*v);
export function evaluate(rig,{mode='bag',stance='parado',phase='all',t=0}={}){
  const tl=timeline(mode,phase),{stage,u}=tl.evalAt(t);
  const front=mode==='bag',low=stance==='baixo',walking=stance==='andar';
  const loop=stage==='loop',enter=stage==='in';
  const z=low?-39:walking?-4:0;
  const at=(x,y,h)=>[x,y,h+z];
  const clock=loop?u:enter?(u-1)*.55:u*.45;
  const S=base(rig,stance,clock+.23);
  const weight=loop?1:enter?ease(.02,.92,u):1-ease(.05,.98,u);
  const lead=loop?1:enter?ease(0,.78,u):1-ease(.17,1,u);
  // Extend the loop through both cuts before fading the arms to their base.
  const c=loop?u:enter?-.15*Math.tanh(-clock/.15):.1*Math.tanh(clock/.1);
  const v=c-pickupPhase, stroke=wave(v), turn=wave(v+.057);
  const arc=Math.sin(TAU*v), lift=arc*arc;
  // Settle into one forward lean. The recorded stride and the head stay independent of the scoop.
  const pitch=low?10:17;
  for(const [bone,w] of [['spine_01',.24],['spine_03',.40],['spine_05',.36]])
    rig.turn(S,bone,axis(X,-pitch*w*lead));
  rig.turn(S,'neck_01',axis(X,-lead*12));
  rig.turn(S,'clavicle_l',axis(Z,lead*(4-(front?3:6)*turn)));
  const bagX=front?{p:at(-7,24,90.8),q:axis(X,0)}:{p:at(17,-15,82),q:axis(Z,-28)};
  const right=front?add(bagX.p,[-13,-1,16]):at(-25,23,mode==='rifle'?120:110);
  arm(rig,S,'r',right,[-1,-.5,-.74],{twist:front?8:-19,flex:4,dev:1},1);
  fingers(rig,S,'r',.72,1);
  let weaponX=null;
  if(!front){
    const scale=mode==='rifle'?1:.55;
    const q=mul(axis(Z,11),axis(X,55));
    const socket=add(rig.P(S,'hand_r'),rot(rig.Q(S,'hand_r'),[-5,2,0]));
    weaponX={p:add(socket,rot(q,[0,8,7.5]),scale),q,scale};
  }

  // One fold over the front rim, or a low sweep beside the hip with the elbow trailing.
  const destination=front?at(-7,24,114):at(28,-10,102);
  const target=mix(at(...onTable),destination,stroke);
  target[0]+=lift*(front?1.5:9);
  target[1]+=lift*(front?6:0);
  target[2]+=lift*(front?13+2*arc:-3+arc);
  const pole=front?[.82,-.26,-.95+.13*turn]:[1.18,-.52,-.65+1.05*turn];
  const wrist={twist:-88+stroke*(front?30:18),flex:-5+8*stroke,dev:2};
  const depth=rig.name==="raven"?(front?8.85:8.15):(front?9.12:8.38);
  const socket=[9,0,-depth];
  let goal=sub(target,[0,4,-7]);
  const local=rig.join('l',wrist);
  for(let i=0;i<10;i++){
    const pose=rig.solve(S,'l',goal,pole,{l:local});
    goal=sub(target,rot(mul(pose.lq,pose.hand),socket));
  }
  arm(rig,S,'l',goal,pole,wrist,weight);
  if(!loop){
    const liftWeight=Math.sin(Math.PI*weight);
    const hand=rig.P(S,'hand_l'),elbow=rig.P(S,'lowerarm_l');
    const control=sub(elbow,rig.P(S,'upperarm_l'));
    const correction=add(hand,[2,-7,14]);
    const wrist=rig.local(S,'hand_l');
    const temp=rig.clone(S);
    rig.arm(temp,'l',correction,control,{l:wrist});
    for(const bone of ['upperarm_l','lowerarm_l','hand_l']){
      const i=rig.at[bone],q=slerp(rig.local(S,bone),rig.local(temp,bone),liftWeight);
      rig.set(S,i,mul(S.Q[rig.par[i]],q),S.P[i]);
    }
  }
  distributeRoll(rig,S,'l',weight);
  distributeRoll(rig,S,'r',1);
  const closed=ease(.115,.219,c)*(1-ease(.571,.692,c));
  fingers(rig,S,'l',.105+.212*closed,weight);
  const h=rig.hand(S,'l'),palm=add(h.p,rot(h.q,socket));
  let itemX=null;
  // Bring the next bundle up from the existing pile during the return.
  if(enter||loop&&u<pickupPhase||loop&&u>=.8||stage==='out'){
    const feed=loop&&u>=.8?ease(.8,.99,u):1;
    itemX={p:at(18,50,90.5+3.5*feed),q:[0,0,0,1]};
  }
  if(loop&&u>=pickupPhase&&u<releasePhase+.098){
    let ref=gripFrames.get(rig);
    if(!ref)gripFrames.set(rig,ref={});
    const key=mode+stance;
    if(Math.abs(u-pickupPhase)<1e-8)ref[key]=inv(h.q);
    if(!ref[key]){
      const grab=evaluate(rig,{mode,stance,phase:'loop',t:pickupPhase*MODES[mode].loopDur});
      ref[key]=inv(rig.Q(grab.S,'hand_l'));
    }
    const fall=clamp((u-releasePhase)/.098);
    const inside=add(bagX.p,front?[0,0,13]:[6,1,13]);
    itemX={p:mix(fall>0?destination:palm,inside,fall*fall),q:mul(h.q,ref[key])};
  }
  return {S,stage,u,palm,itemX,weaponX,bagX,duration:tl.duration};
}
