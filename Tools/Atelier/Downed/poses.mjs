import {quadruped,support,rightStep,finishDigits} from './support.mjs'
import {add,sub,mul,inv,rot,axis,arc,unit,mix,slerp,ease,clamp,dist} from './math.mjs'
export function decode(buffer){
 const d=new DataView(buffer),n=d.getUint32(8,true),count=d.getUint32(12,true),names=[]
 if(d.getUint32(0,true)!==0x42475245||d.getUint32(4,true)!==2)throw Error('Invalid downed clip')
 let p=24
 for(let i=0;i<n;i++){const l=d.getUint16(p,true);names.push(new TextDecoder().decode(new Uint8Array(buffer,p+2,l)));p+=2+l}
 return {names,count,f:new Float32Array(buffer.slice(p)),w:10+4*n,duration:d.getFloat32(20,true)}
}
const x=[1,0,0],y=[0,1,0],z=[0,0,1]
export const sources={fall:'fall',idle:'downed',front:'front',back:'back',left:'left',right:'right',syringe:'syringe_gasp',rise:'rise',revive:'revive_downed',lift:'lift_downed',aid:'revive_helper',pull:'lift_helper'}
export function sample(r,c,t){
 const u=clamp(t*60,0,c.count-1),i=Math.min(c.count-2,Math.floor(u)),k=u-i,F=c.f,a=i*c.w,b=a+c.w,L=r.LQ.slice()
 c.names.forEach((n,j)=>{const at=r.at[n],a0=a+4+4*j,b0=b+4+4*j;if(at!=null)L[at]=slerp(F.subarray(a0,a0+4),F.subarray(b0,b0+4),k)})
 return {L,pelvis:mix([...F.slice(a+1,a+4)],[...F.slice(b+1,b+4)],k)}
}
export const blend=(A,B,k)=>({L:A.L.map((q,i)=>slerp(q,B.L[i],k)),pelvis:mix(A.pelvis,B.pelvis,k)})
export function place(S,drop,helper){
 const Q=axis(z,-90)
 if(helper){S.P=S.P.map(p=>add(rot(Q,p),[-60,-7.7,-drop]));S.Q=S.Q.map(q=>mul(Q,q))}
 else S.P=S.P.map(p=>[p[0],p[1],p[2]-drop])
 return S
}
// Exact lowest skinned vertex, all four influences, in centimetres.
export function floor(m,r,S,parts=null){
 const trans=m.names.map(b=>{
  const q=mul(r.Q(S,b),inv(m.bones[b].slice(3))),[a,b1,c,d]=q
  return [2*(a*c-b1*d),2*(b1*c+a*d),1-2*(a*a+b1*b1),r.P(S,b)[2]-rot(q,m.bones[b])[2]]
 })
 let lo=Infinity
 for(let i=0;i<m.n;i++){
  const x=m.pos[i*3],y=m.pos[i*3+1],z=m.pos[i*3+2];let height=0
  for(let k=i*4;k<i*4+4;k++)if(m.w[k]){const M=trans[m.j[k]];height+=m.w[k]*(x*M[0]+y*M[1]+z*M[2]+M[3])}
  if(parts){
   const group=m.targets[i]
   if(height<parts[group])parts[group]=height
  }
  lo=Math.min(lo,height)
 }
 return lo
}

export function toLocal(r,S){
 return {L:S.Q.map((q,i)=>r.par[i]<0?q:mul(inv(S.Q[r.par[i]]),q)),pelvis:r.P(S,'pelvis')}
}
export function limits(r,S){
 for(const s of 'lr'){
  const side='_'+s,hand='hand'+side,fore='lowerarm'+side
  const u=unit(sub(r.P(S,fore),r.P(S,'upperarm'+side))),v=unit(sub(r.P(S,hand),r.P(S,fore)))
  const rad=Math.acos(clamp(u[0]*v[0]+u[1]*v[1]+u[2]*v[2],-1,1))
  if(rad>2.528)r.turn(S,fore,slerp([0,0,0,1],arc(v,u),(rad-2.528)/rad))
  const l=r.local(S,hand),w=r.split(s,l)
  w.dev=clamp(w.dev,-24.99,24.99);w.flex=clamp(w.flex,-69.99,74.99)
  w.twist=clamp(w.twist,-94.99,94.99)
  const h=r.at[hand]
  r.set(S,h,mul(r.Q(S,fore),r.join(s,w)),S.P[h])
 }
 // Clamp in the parent anatomical frame, independent of which side is on the floor.
 for(const [parent,last,first,lo,hi,yawLimit] of [['pelvis','spine_05','spine_01',-35,70,40],['spine_05','head','neck_01',-60,50,75]]){
  const q=r.basis(S,parent),d=rot(mul(inv(q),r.basis(S,last)),[0,1,0])
  const deg=180/Math.PI,pitch=Math.atan2(-d[2],Math.hypot(d[0],d[1]))*deg,yaw=Math.atan2(d[0],d[1])*deg
  const p=clamp(pitch,lo+.2,hi-.2)/deg,h=clamp(yaw,.2-yawLimit,yawLimit-.2)/deg
  const target=[Math.sin(h)*Math.cos(p),Math.cos(h)*Math.cos(p),-Math.sin(p)]
  if(Math.abs(p*deg-pitch)+Math.abs(h*deg-yaw)>1e-5)r.turn(S,first,mul(mul(q,arc(d,target)),inv(q)))
 }
 return S
}
// Approved forward brace, with both hands down at 0.73 seconds.
const impacts=[null,['shove_stand_B_V',.49,.94,.055,.68]]
sources.shove_stand_B_V='shove_stand_B_V'
for(const n of ['getup_stand_F','Pose_Injured_Stand_Idle','Pose_Injured_Crouch','M_Neutral_GetUp_Front'])sources[n]=n
const upper=/^(clavicle|upperarm|lowerarm|hand|spine_0[345]|neck|head)/
function layer(r,A,B,k,mask){
 const L=A.L.map((q,i)=>mask.test(r.B[i])?slerp(q,B.L[i],k):q)
 return {L,pelvis:A.pelvis}
}
const directions={front:[0,1],back:[0,-1],left:[1,0],right:[-1,0]}
function ground(r,c,o,t,a='idle'){
 const dir=directions[a],phase=dir?t/1.05:0
 const breath=dir?Math.sin(phase*Math.PI*4):Math.sin(4*Math.PI*t/6.4)
 const source=r.fk(sample(r,c.M_Neutral_GetUp_Front,.75+.009*breath))
 return toLocal(r,quadruped(r,source,phase,dir,o,breath))
}
function rise(r,c,o,t){
 // GASPALS supplies the lift. The foot steps under the chest before either palm lets go.
 const rest=ground(r,c,o,0),push=sample(r,c.getup_stand_F,1.2)
 const press=toLocal(r,support(r,r.fk(push)))
 const k=ease(.06,.98,t),step=r.fk(blend(rest,press,k))
 rightStep(r,step,k)
 let A=toLocal(r,step)
 const gait=sample(r,c.getup_stand_F,1.56+1.23*clamp((t-1.11)/2.12))
 A=blend(A,gait,ease(1.13,1.93,t))
 return layer(r,A,sample(r,c.Pose_Injured_Stand_Idle,0),.55*ease(2.49,3.38,t),upper)
}
export function pose(r,c,o,a,t,context=null){
 if(!o)return r.fk(sample(r,c[a],t))
 if(a==='syringe'){
  let S=limits(r,kneeling(r,c,o,t))
  // Smooth the elbow as it opens to plant the hand after withdrawing the needle.
  if(t>3.18&&t<3.33){
   const before=toLocal(r,limits(r,kneeling(r,c,o,3.18)))
   const after=toLocal(r,limits(r,kneeling(r,c,o,3.33)))
   S=r.fk(blend(before,after,ease(3.18,3.33,t)))
  }

  finishDigits(r,S,'l',1)
  finishDigits(r,S,'r',1-ease(.04,.44,t)*(1-ease(3.55,3.97,t)))
  return S
 }
 const [hit,start,end,catchAt,finish]=impacts[o]
 let A
 if(a==='fall'){
  const pos=start+(end-start)*clamp(t/(finish*.68))
  const take=sample(r,c[hit],pos)
  const hurt=sample(r,c.Pose_Injured_Stand_Idle,0)
  A=layer(r,take,hurt,.47*(1-ease(.01,.38,t)),upper)
  const low=sample(r,c.Pose_Injured_Crouch,0)
  const brace=ground(r,c,o,0)
  A=blend(A,low,.82*ease(catchAt,finish*.68,t))
  const first='r'
  const spread=layer(r,A,brace,ease(catchAt+.09,finish-.045,t),/^(clavicle|upperarm|lowerarm|hand|index|middle|pinky|ring|thumb)/)
  const lunge=layer(r,A,brace,ease(catchAt+.01,finish-.14,t),new RegExp('^(thigh|calf|foot|ball)_'+first+'$'))
  A=blend(lunge,brace,ease(catchAt+.15,finish,t))
  A=layer(r,A,spread,1,/^(clavicle|upperarm|lowerarm|hand|index|middle|pinky|ring|thumb)/)
 }else if(a==='idle')A=ground(r,c,o,t)
 else if(directions[a]){
  A=ground(r,c,o,t,a)
  if(context?.prev==='idle')A=blend(ground(r,c,o,0),A,ease(0,.27,t))
  if(context?.next==='syringe')A=blend(A,ground(r,c,o,0),ease(.71,1.05,t))
  if(context?.next==='revive')A=blend(A,ground(r,c,o,0),ease(.71,1.05,t))
 }else if(a==='rise'){
  A=rise(r,c,o,t)
 }else if(a==='revive')A=ground(r,c,o,t/5*6.4)
 else if(a==='lift')A=rise(r,c,o,t*3.5/1.95)
 else A=sample(r,c[a],t)
 const S=limits(r,r.fk(A))
 const open=a==='fall'?ease(.2,finish,t):a==='rise'||a==='lift'?1-ease(1.15,1.87,a==='rise'?t:t*3.5/1.95):a==='aid'||a==='pull'?0:1
 for(const s of 'lr')finishDigits(r,S,s,open)
 return S
}
export function settle(m,r,S,o,a,t,context=null){
 if(o){
  const u=a==='lift'?t*3.5/1.95:t
  const supportWeight=a==='idle'||a==='syringe'||a==='revive'?1:a==='fall'?ease(.25,impacts[o][4],t):a==='rise'||a==='lift'?1-ease(0,.52,u):directions[a]?Math.max(context?.prev==='idle'?1-ease(0,.27,t):0,context?.next?.match(/syringe|revive/)?ease(.71,1.05,t):0):0
  if(supportWeight)r.turn(S,'pelvis',axis(x,.78*supportWeight))
 }
 if(o&&directions[a]){
  if(!m.targets){
   m.targets=new Uint8Array(m.n)
   for(let i=0;i<m.n;i++){
    let k=i*4
    for(let j=k+1;j<i*4+4;j++)if(m.w[j]>m.w[k])k=j
    const name=m.names[m.j[k]]
    m.targets[i]=/^hand/.test(name)?0:/^calf/.test(name)?1:2
   }
  }
  const h=[Infinity,Infinity,Infinity]
  floor(m,r,S,h)
  const weight=(context?.prev==='idle'?ease(0,.27,t):1)*(context?.next?.match(/syringe|revive/)?1-ease(.33,.51,t):1)
  const tilt=clamp((h[1]-h[0])*1.05,-2.5,2.5)*weight
  r.turn(S,'pelvis',axis(x,tilt))
 }
 return place(S,floor(m,r,S),a==='aid'||a==='pull')
}




// Re-express the approved four-second gesture relative to the right thigh.
function kneeling(r,c,o,t){
 const rest=ground(r,c,o,0),B=r.fk(rest),ref=sample(r,c.syringe,Math.max(.75,t<3.15?t:3.15+(1-(1-clamp((t-3.15)*6))**2)/12)),I=r.fk(ref)
 const arm=ease(.01,.75,t)*(1-ease(3.21,4,t))
 const lean=ease(0,.71,t)*(1-ease(3.19,3.99,t))
 if(lean<1e-8)return B
 const support=r.hand(B,'l'),leftPole=sub(r.P(B,'lowerarm_l'),r.P(B,'upperarm_l'))
 const thigh='thigh_r',turn=mul(r.Q(B,thigh),inv(r.Q(I,thigh)))
 const follow=n=>add(r.P(B,thigh),rot(turn,sub(r.P(I,n),r.P(I,thigh))))
 // Swing the arm around the puncture point, keeping the barrel across the view.
 const pivot=add(r.P(B,thigh),[-11,4.5,-14])
 const approach=axis([0,0,1],-9*ease(.76,1.42,t)*(1-ease(2.8,3.24,t)))
 const press=ease(1.28,1.7,t)*(1-ease(2.82,3.11,t))
 const target=add(add(pivot,rot(approach,sub(add(follow('hand_r'),[-8.65,0,0]),pivot))),[3.45,-1.35,0],press)
 const q=mul(approach,mul(turn,r.Q(I,'hand_r')))
 const tilt=mul(axis([0,1,0],21*lean),axis([1,0,0],6*lean))
 r.turn(B,'spine_01',tilt)
 r.turn(B,'neck_01',axis([0,0,1],14*lean))
 // Reserve reach for the outside knee and palm during a lateral step.
 for(const side of ['l','r']){
  const clav='clavicle_'+side
  const shoulder=sub(r.P(B,'upperarm_'+side),r.P(B,clav))
  r.turn(B,clav,arc(shoulder,add(shoulder,[0,0,-(side==='r'?1.95:1.15)*lean])))
 }
 r.arm(B,'l',support.p,leftPole,{q:support.q})
 const pole=sub(add(follow('lowerarm_r'),[-8.65,0,0]),r.P(B,'upperarm_r'))
 r.arm(B,'r',target,pole,{q})
 const work=toLocal(r,B)
 for(const n of r.B){
  const i=r.at[n]
  if(/^(index|middle|ring|pinky|thumb).*_r$/.test(n))work.L[i]=slerp(rest.L[i],ref.L[i],arm)
  else if(/^(upperarm|lowerarm|hand).*_r$/.test(n))work.L[i]=slerp(rest.L[i],work.L[i],arm)
 }
 return r.fk(work)
}
