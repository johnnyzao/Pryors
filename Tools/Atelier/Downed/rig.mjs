// One body on the game's skeleton: GASP stride, upper-body layer, arms solved last.
import{mul,inv,cross,add,sub,mulv,dot,len,unit,mix,rot,axis,norm4,slerp,clamp,frame3,RAD,DEG,near}from'./math.mjs';
export const LIMITS={elbow:[0,145],flex:[-70,75],dev:[-25,25],twist:[-95,95],neckPitch:[-60,50],neckYaw:[-75,75],spinePitch:[-35,70],spineYaw:[-40,40]};
export class Rig{
 constructor(mov,body,name){this.mov=mov;this.name=name;this.B=mov.bones;this.at=Object.fromEntries(this.B.map((b,i)=>[b,i]));this.par=mov.parents.map(p=>this.at[p]??-1);
  const drv=mov.ref.map(r=>({p:r.slice(0,3),q:norm4(r.slice(3))})),own=drv;
  // In the game every body moves on SK_Model_F's joints. Its own rest only places the mesh.
  this.rest=this.B.map((b,i)=>{const r=body.bones[b];return r?{p:r.slice(0,3),q:norm4(r.slice(3))}:drv[i]});
  const local=R=>this.par.map((p,i)=>p<0?R[i]:{p:rot(inv(R[p].q),sub(R[i].p,R[p].p)),q:mul(inv(R[p].q),R[i].q)});
  this.ref=own;this.drv=drv;const O=local(own),D=local(drv);this.LP=O.map(x=>x.p);this.LQ=O.map(x=>x.q);this.DQ=D.map(x=>x.q);
  this.kids=this.B.map((_,i)=>this.B.map((_,j)=>j).filter(j=>{let k=j;while(k>=0){if(k==i)return true;k=this.par[k]}return false}));
  const leg=R=>['calf_l','foot_l'].reduce((s,b)=>s+len(R[this.at[b]].p),0);this.legs=leg(O)/leg(D);this.reach=(len(O[this.at.lowerarm_r].p)+len(O[this.at.hand_r].p))/51.5;
  // Hinge sign of each elbow, read from a real stride.
  this.hg={};for(const s of'lr'){const S=this.fk(this.clip('correr',0)),U=sub(this.P(S,'lowerarm_'+s),this.P(S,'upperarm_'+s)),V=sub(this.P(S,'hand_'+s),this.P(S,'lowerarm_'+s));this.hg[s]=Math.sign(dot(cross(U,V),rot(S.Q[this.at['lowerarm_'+s]],[0,0,1])))}
  this.T0={};for(const s of'lr'){const q=this.DQ[this.at['hand_'+s]];this.T0[s]=2*Math.atan2(q[0],q[3])*DEG}}
 // Average turn of a bone over a clip, used to calm the chest without touching pelvis or legs.
 calm(name,bones){const c=this.mov.clips[name],n=this.mov.names.length,o={};for(const b of bones){const k=this.mov.names.indexOf(b);if(k<0)continue;let s=null;for(let i=0;i<c.frames;i++){const q=c.rot.slice((i*n+k)*4,(i*n+k)*4+4);s=s?near(s,q).map((x,j)=>x+s[j]):q}o[b]=norm4(s)}return o}
 P(S,b){return S.P[this.at[b]]} Q(S,b){return S.Q[this.at[b]]}
 clip(name,t){const c=this.mov.clips[name],n=this.mov.names.length,N=c.frames-1,u=(((t/c.duration)%1+1)%1)*N,i=Math.min(N-1,Math.floor(u)),f=u-i,L=this.LQ.slice();
  this.mov.names.forEach((b,k)=>{const a=(i*n+k)*4,z=a+n*4;L[this.at[b]]=slerp(c.rot.slice(a,a+4),c.rot.slice(z,z+4),f)});return{L,pelvis:mulv(mix(c.pelvis[i],c.pelvis[i+1],f),this.legs)}}
 fk({L,pelvis,offsets}){const Q=[],P=[];this.par.forEach((p,i)=>{if(p<0){Q[i]=L[i];P[i]=this.LP[i]}else{Q[i]=norm4(mul(Q[p],L[i]));P[i]=add(P[p],rot(Q[p],this.B[i]=='pelvis'?pelvis:(offsets?.[i]??this.LP[i])))}});return{Q,P,wrist:{}}}
 turn(S,b,q){const i0=this.at[b],r=S.P[i0];for(const i of this.kids[i0]){S.P[i]=add(r,rot(q,sub(S.P[i],r)));S.Q[i]=norm4(mul(q,S.Q[i]))}}
 set(S,i0,q,p){const d=mul(q,inv(S.Q[i0])),r=S.P[i0];for(const i of this.kids[i0]){S.P[i]=add(p,rot(d,sub(S.P[i],r)));S.Q[i]=norm4(mul(d,S.Q[i]))}}
 basis(S,b){return mul(S.Q[this.at[b]],inv(this.drv[this.at[b]].q))}
 local(S,b){const i=this.at[b];return mul(inv(S.Q[this.par[i]]),S.Q[i])}
 // Swing and twist of the wrist: pronation about the forearm, then flexion (Z) and deviation (Y).
 split(side,r){if(r[3]<0)r=r.map(x=>-x);const l=Math.hypot(r[0],r[3])||1,tw=[r[0]/l,0,0,r[3]/l],sw=mul(r,inv(tw));let t=2*Math.atan2(tw[0],tw[3])*DEG-this.T0[side];t=((t+540)%360+360)%360-180;
  const s=sw[3]<0?sw.map(x=>-x):sw,h=Math.acos(clamp(s[3],-1,1)),k=h<1e-5?2:2*h/Math.sin(h);return{twist:t,flex:-s[2]*k*DEG,dev:s[1]*k*DEG}}
 join(side,w){const a=Math.hypot(w.flex,w.dev),sw=a<1e-5?[0,0,0,1]:axis([0,w.dev/a,-w.flex/a],a);return norm4(mul(sw,axis([1,0,0],w.twist+this.T0[side])))}
 // Two-bone arm. wrist: {q} in the world or {l} relative to the forearm.
 solve(S,side,goal,pole,wrist){const a=this.at,u=a['upperarm_'+side],l=a['lowerarm_'+side],h=a['hand_'+side],O=S.P[u],A=len(this.LP[l]),B=len(this.LP[h]);
  const g=sub(goal,O),D=clamp(len(g),Math.sqrt(A*A+B*B+2*A*B*Math.cos(143*RAD)),(A+B)*.995),ax=unit(g);pole=unit(sub(pole,mulv(ax,dot(ax,pole))));
  const al=(A*A-B*B+D*D)/(2*D),E=add(add(O,ax,al),pole,Math.sqrt(Math.max(0,A*A-al*al))),W=add(O,ax,D),sg=side=='r'?-1:1,U=unit(sub(E,O)),V=unit(sub(W,E));
  let n=cross(U,V);n=len(n)<1e-4?rot(S.Q[l],[0,0,1]):mulv(unit(n),this.hg[side]);
  const face=x=>{const X=mulv(x,sg),Z=unit(sub(n,mulv(X,dot(X,n))));return frame3(X,cross(Z,X),Z)},lq=face(V);
  const ask=this.split(side,wrist.q?mul(inv(lq),wrist.q):wrist.l),w={twist:clamp(ask.twist,-93,93),flex:clamp(ask.flex,-68,73),dev:clamp(ask.dev,-24,24)};
  return{u,l,h,O,E,W,lq,uq:face(U),w,ask,hand:this.join(side,w),elbow:Math.acos(clamp(dot(U,V),-1,1))*DEG,miss:len(sub(goal,W))}}
 arm(S,side,goal,pole,wrist){const a=this.at,k=this.solve(S,side,goal,pole,wrist),{w,ask,lq}=k;this.set(S,k.u,k.uq,k.O);this.set(S,k.l,lq,k.E);this.set(S,k.h,norm4(mul(lq,k.hand)),k.W);
  for(const[k,f]of[['lowerarm_twist_01_',.72],['lowerarm_twist_02_',.34]])S.Q[a[k+side]]=norm4(mul(mul(lq,axis([1,0,0],w.twist*f)),this.DQ[a[k+side]]));
  S.wrist[side]={...w,ask,elbow:k.elbow,miss:k.miss,over:Math.max(0,Math.abs(ask.twist)-93)+Math.max(0,ask.flex-73,-68-ask.flex)+Math.max(0,Math.abs(ask.dev)-24)}}
 fingers(S,side,shape,w=1){for(const b in shape){const i=this.at[b+'_'+side];if(i==null)continue;const p=this.par[i],now=mul(inv(S.Q[p]),S.Q[i]);this.set(S,i,mul(S.Q[p],slerp(now,shape[b],w)),S.P[i])}}
 hand(S,side){const i=this.at['hand_'+side];return{p:S.P[i],q:S.Q[i]}}
 clone(S){return{P:S.P.slice(),Q:S.Q.slice(),wrist:{...S.wrist}}}
 // Every measured joint against its range.
 angles(S){const o={};for(const s of'lr'){const U=sub(this.P(S,'lowerarm_'+s),this.P(S,'upperarm_'+s)),V=sub(this.P(S,'hand_'+s),this.P(S,'lowerarm_'+s)),w=this.split(s,this.local(S,'hand_'+s)),n=s=='r'?'right':'left';
   o['Elbow '+n]=[Math.acos(clamp(dot(unit(U),unit(V)),-1,1))*DEG,LIMITS.elbow];o['Pulso flexão '+n]=[w.flex,LIMITS.flex];o['Wrist deviation '+n]=[w.dev,LIMITS.dev];o['Antebraço '+n]=[w.twist,LIMITS.twist]}
  const rel=(a,b)=>mul(inv(this.basis(S,a)),this.basis(S,b)),py=q=>{const f=rot(q,[0,1,0]);return[Math.atan2(-f[2],Math.hypot(f[0],f[1]))*DEG,Math.atan2(f[0],f[1])*DEG]};
  const N=py(rel('spine_05','head')),K=py(rel('pelvis','spine_05'));o['Pescoço inclinação']=[N[0],LIMITS.neckPitch];o['Pescoço rotação']=[N[1],LIMITS.neckYaw];o['Coluna inclinação']=[K[0],LIMITS.spinePitch];o['Coluna rotação']=[K[1],LIMITS.spineYaw];return o}
}
