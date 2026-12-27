// The one loot gesture: the free hand reaches the loot, sweeps back past the hip and shuts under the end of the bag.
// Cycle u: 0 at the loot, about .49 behind. Written as bones first: hips, spine, collarbone, arm, wrist, fingers.
import {add,sub,mul,mulv,inv,rot,axis,mix,ease,clamp,len,dot,unit,arc,slerp,near,norm4} from './math.js';
import fs from 'node:fs';
const X=[1,0,0],Y=[0,1,0],Z=[0,0,1],TAU=2*Math.PI,wrap=t=>t-Math.floor(t),FLEX=-16;
const POSES=JSON.parse(fs.readFileSync(new URL('./poses.json',import.meta.url)));

// How far back the hand is, 0 at the shelf and 1 at the hip. It lingers at the shelf and turns quickly at the hip.
const BACK=[[0,0],[.10,.01],[.17,.09],[.24,.28],[.32,.60],[.40,.90],[.49,1],[.58,.94],[.67,.72],[.76,.34],[.84,.13],[.92,.03]];
function curve(keys,u){
  u=wrap(u);const n=keys.length,at=i=>{const k=Math.floor(i/n),[t,p]=keys[i-k*n];return[t+k,p]};
  let i=n-1;while(keys[i][0]>u)i--;
  const a=at(i-1),b=at(i),c=at(i+1),d=at(i+2),h=c[0]-b[0],s=(u-b[0])/h,s2=s*s,s3=s2*s;
  const m0=(c[1]-a[1])/(c[0]-a[0])*h,m1=(d[1]-b[1])/(d[0]-b[0])*h;
  return(2*s3-3*s2+1)*b[1]+(s3-2*s2+s)*m0+(3*s2-2*s3)*c[1]+(s3-s2)*m1;
}
// The same curve as a short Fourier series: no key can show and every derivative is continuous.
const WAVES=(()=>{const N=256,o=[];for(let k=0;k<=5;k++){let a=0,b=0;for(let i=0;i<N;i++){const v=curve(BACK,i/N);a+=v*Math.cos(TAU*k*i/N);b+=v*Math.sin(TAU*k*i/N)}o.push([a*2/N,b*2/N])}o[0][0]/=2;return o})();
const back=u=>WAVES.reduce((s,[a,b],k)=>s+a*Math.cos(TAU*k*u)+b*Math.sin(TAU*k*u),0);
const speed=u=>WAVES.reduce((s,[a,b],k)=>s+TAU*k*(b*Math.cos(TAU*k*u)-a*Math.sin(TAU*k*u)),0); // about -4.5 to 4.5
const tune={shelf:[5,54,118],behind:[24,-10,110.5],bulge:13,scoop:2.2,pole:[.78,-1,.2],front:[1,-.25,-.3],lowFront:[.15,-.5,-1],lead:.05,
  lowShelf:[33,48,76],lowBehind:[37,-12,72],lowBulge:13,lowPole:[.6,-1,.2],slide:17,still:.3,
  // The body stands turned to the right of the loot: hips fixed, chest opening with the reach and leaning aside behind.
  hipYaw:13,yaw:9,swing:7,side:3,sway:8,upright:3,twist:18,frontTwist:-24,lift:17,draw:16};
// The hand travels low, at hip height, and only climbs over the last stretch to the shelf.
function wristAt(u,low){
  const f=back(u),g=clamp(f),k=low?6.75*g*g*(1-g):4*f*(1-f),A=low?tune.lowShelf:tune.shelf,B=low?tune.lowBehind:tune.behind;
  return[A[0]+(B[0]-A[0])*f+(low?tune.lowBulge:tune.bulge)*k,A[1]+(B[1]-A[1])*f,B[2]+(A[2]-B[2])*Math.pow(1-g,tune.scoop)];
}

// Every finger joint folds round its own -Z on both hands. Little finger closes first and opens last.
const NAMES=['index','middle','ring','pinky'];
const OPEN=[-13,-16,-9],CUP=.42,FIST=[62,78,46],THUMB=[14,26,34];
function hand(rig,S,side,close){
  const shape={};
  NAMES.forEach((name,j)=>{
    const c=close(j),bend=k=>OPEN[k]+(FIST[k]-OPEN[k])*c+(k===0?j*1.5*c:0);
    for(let k=0;k<3;k++){const b=name+'_0'+(k+1),i=rig.at[b+'_'+side];if(i==null)continue;
      let q=axis(Z,-bend(k));
      if(k===0)q=mul(axis(Y,(side==='l'?1:-1)*[-4,-1,2,5][j]*(1-c)),q);
      shape[b]=mul(rig.LQ[i],q)}
  });
  const c=close(1.5);THUMB.forEach((d,k)=>{const b='thumb_0'+(k+1),i=rig.at[b+'_'+side];if(i!=null)shape[b]=mul(rig.LQ[i],axis(Z,-(d*c-4*(1-c))))});
  rig.fingers(S,side,shape);
}

// The hips give a little with each stroke. Feet stay exactly where they were.
function hips(rig,S,d,yaw=0){
  const legs=['l','r'].map(s=>({s,f:S.P[rig.at['foot_'+s]],q:S.Q[rig.at['foot_'+s]],k:sub(S.P[rig.at['calf_'+s]],S.P[rig.at['thigh_'+s]])}));
  const i=rig.at.pelvis;rig.set(S,i,mul(axis(Z,yaw),S.Q[i]),add(S.P[i],d));
  for(const{s,f,q}of legs){
    const t=rig.at['thigh_'+s],c=rig.at['calf_'+s],e=rig.at['foot_'+s],H=S.P[t],K=S.P[c],A=len(sub(K,H)),B=len(sub(S.P[e],K));
    const g=sub(f,H),D=Math.min(len(g),(A+B)*.9995),ax=unit(g),bend=sub(K,H),side=unit(sub(bend,mulv(ax,dot(ax,bend))));
    const a=(A*A-B*B+D*D)/(2*D),knee=add(add(H,ax,a),side,Math.sqrt(Math.max(0,A*A-a*a)));
    rig.set(S,t,mul(arc(sub(K,H),sub(knee,H)),S.Q[t]),H);
    rig.set(S,c,mul(arc(sub(S.P[e],S.P[c]),sub(f,S.P[c])),S.Q[c]),S.P[c]);
    rig.set(S,e,q,f);
  }
}
function arm(rig,S,s,target,pole,wrist){rig.arm(S,s,target,pole,{l:rig.join(s,wrist)})}

// Ease the sleeve into the final upper-arm roll without changing the elbow hinge or the grip.
function distributeRoll(rig,S,side){
  const bone='upperarm_'+side,i=rig.at[bone];
  const delta=mul(inv(rig.LQ[i]),rig.local(S,bone));
  const spin=near([0,0,0,1],norm4([delta[0],0,0,delta[3]]));
  for(const [suffix,share] of [['01',.65],['02',.30]]){
    const j=rig.at['upperarm_twist_'+suffix+'_'+side];
    S.Q[j]=mul(rig.Q(S,bone),mul(slerp([0,0,0,1],inv(spin),share),rig.DQ[j]));
  }
}

export function reach(rig,c,low=false){
  const p=wrap(c),z=low?-39:0,at=(x,y,h)=>[x,y,h+z];
  const {pelvis,L}=POSES[low?'crouched':'standing'],S=rig.fk({pelvis,L});
  const m=low?.3:1;
  {const e=1-back(p+.13);hips(rig,S,[tune.still*(e-.5),1.2*tune.still*e,(low?-1:1)-.5*tune.still*e],tune.hipYaw*m)}
  // Shoulders lead the hand by 0.06 s, the chest by 0.08 s, the head hardly moves.
  const chest=1-back(p+.10),girdle=1-back(p+.075),lean=low?9:-3.5;
  for(const[b,k,lag]of[['spine_01',.24,.03],['spine_03',.40,.01],['spine_05',.36,0]]){
    const e=1-back(p+.10-lag);
    rig.turn(S,b,axis(X,-(lean+3.5-(low?0:tune.upright)+tune.still*3*(e-.5))*k));
    rig.turn(S,b,axis(Z,(tune.yaw+tune.swing*(e-.5)+tune.still*(12*e-6))*m*k));
    rig.turn(S,b,axis(Y,(tune.side+tune.sway*(e-.5))*m*k));
  }
  rig.turn(S,'neck_01',axis(X,(low?-(lean-6.5)*.55:4)));if(!low)rig.turn(S,'head',axis(X,-5));
  rig.turn(S,'neck_01',axis(Z,-tune.still*(12*chest-6)*.85));
  // The head undoes the turn of the body and keeps looking at the loot.
  {const y=-(tune.hipYaw+tune.yaw+tune.swing*(chest-.5))*m,t=-(tune.side+tune.sway*(chest-.5))*m;rig.turn(S,'neck_01',axis(Z,y*.45));rig.turn(S,'head',axis(Z,y*.55));rig.turn(S,'head',axis(Y,t*.8))}
  // Eyes on the loot: the head stays turned to the shelf and only eases back a little when the hand is behind.
  rig.turn(S,'neck_01',axis(Z,-5));rig.turn(S,'head',axis(Z,-7));
  rig.turn(S,'clavicle_l',axis(Z,(tune.draw*girdle-tune.draw*.7)));
  // The shoulder lifts and draws back as the elbow travels behind, a little ahead of the hand.
  rig.turn(S,'clavicle_l',axis(Y,-(5+tune.lift*back(p+.05))));

  const sway=[.8*(chest-.5),1.6*(chest-.5),-1.2*(chest-.5)];
  arm(rig,S,'r',add(at(-24,16,106),sway),[-.9,-.8,-.4],{twist:-25,flex:4,dev:1});
  hand(rig,S,'r',()=>.2);
  const e=1-back(p),drag=speed(p-.05)/4.5,far=wristAt(p,low);
  const pole=mix(low?tune.lowPole:tune.pole,low?tune.lowFront:tune.front,1-back(p+tune.lead));
  // The hand trails the forearm: it lags while it travels and catches up at each end.
  arm(rig,S,'l',far,pole,{twist:tune.twist+(tune.frontTwist-tune.twist)*Math.pow(clamp(1-back(p+.03)),1.6),flex:3+FLEX*drag,dev:2+4*drag});
  distributeRoll(rig,S,'l');distributeRoll(rig,S,'r');
  // Half closed from the shelf on; it only shuts behind the hip, little finger first, and opens once it is on its way out.
  const shut=j=>CUP*ease(.02+(3-j)*.012,.14+(3-j)*.012,p)+(1-CUP)*ease(.37+(3-j)*.012,.485+(3-j)*.012,p);
  hand(rig,S,'l',j=>shut(j)*(1-ease(.60+j*.016,.80+j*.016,p))+.04*back(p));
  return S;
}
