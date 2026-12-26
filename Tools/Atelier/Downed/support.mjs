import {add,sub,mul,inv,rot,axis,arc,unit,mix,slerp,ease,clamp,dist,cross,dot,mulv,frame3} from './math.mjs'
const frame=(a,b)=>{const u=unit(a),w=unit(cross(u,b));return frame3(u,cross(w,u),w)}
const dir=(r,S,a,b)=>sub(r.P(S,b),r.P(S,a))
const qBetween=(a,b,c,d)=>mul(frame(c,d),inv(frame(a,b)))
const Y=[0,1,0],Z=[0,0,1],X=[1,0,0]
export function palm(r,s){
 const v=b=>r.ref[r.at[b+'_'+s]].p,p=v('hand')
 const forward=sub(v('middle_01'),p),across=sub(v('index_01'),v('pinky_01'))
 const side=s==='l'?1:-1
 const q=qBetween(forward,across,[side*.13,1,-.12],[-side,0,0])
 return mul(q,r.ref[r.at['hand_'+s]].q)
}
function leg(r,S,s,ankle,pole){
 const a='thigh_'+s,b='calf_'+s,c='foot_'+s,O=r.P(S,a)
 const U=dir(r,S,a,b),V=dir(r,S,b,c),A=Math.hypot(...U),B=Math.hypot(...V)
 const D=clamp(dist(O,ankle),Math.sqrt(A*A+B*B+2*A*B*Math.cos(149*Math.PI/180)),A+B-.1)
 const f=unit(sub(ankle,O)),k=unit(sub(pole,mulv(f,dot(f,pole))))
 const l=(A*A+D*D-B*B)/(2*D)
 const mid=add(add(O,f,l),k,Math.sqrt(Math.max(0,A*A-l*l)))
 const L=sub(mid,O),R=sub(ankle,mid)
 const orientation=qBetween(U,V,L,R)
 r.turn(S,a,orientation)
 r.turn(S,b,arc(dir(r,S,b,c),R))
}
export function support(r,S,w=1){
 const B=r.clone(S)
 const pelvis=r.at.pelvis
 r.set(B,pelvis,B.Q[pelvis],[3,-10,45.55])
 const chest=dir(r,B,'pelvis','spine_05')
 r.turn(B,'spine_01',arc(chest,[.06,1,-.018]))
 const chin=dir(r,B,'spine_05','head')
 r.turn(B,'neck_01',arc(chin,[.15,1,-.09]))
 const leftFoot=r.Q(B,'foot_l')
 leg(r,B,'r',[-18,23,8.94],[-.65,1,1.3])
 leg(r,B,'l',[18,-46,17],[.24,1,-.9])
 r.set(B,r.at.foot_r,mul(axis(Z,12),r.ref[r.at.foot_r].q),r.P(B,'foot_r'))
 r.set(B,r.at.foot_l,leftFoot,r.P(B,'foot_l'))
 for(const s of 'lr'){
  const sign=s==='l'?1:-1
  const p=[sign*27,40,s==="l"?2.9:3.38]
  r.arm(B,s,p,[sign*.55,-1,.12],{q:palm(r,s)})
  spread(r,B,s,sign)
 }
 const L=B.Q.map((q,i)=>r.par[i]<0?q:slerp(r.local(S,r.B[i]),mul(inv(B.Q[r.par[i]]),q),w))
 return r.fk({L,pelvis:mix(S.P[pelvis],B.P[pelvis],w)})
}

function spread(r,B,s,sign){
  for(const j of [1,2]){
   const b='thumb_0'+j+'_'+s,next='thumb_0'+(j+1)+'_'+s
   r.turn(B,b,arc(sub(r.P(B,next),r.P(B,b)),[-sign*.72,1,.04]))
  }
  for(const name of r.B)if(/^(index|middle|pinky|ring)_/.test(name)&&name.endsWith('_'+s)){
   const i=r.at[name]
   const from=r.ref[r.at['hand_'+s]].p,to=r.ref[i].p
   if(name.includes('metacarpal'))continue
   const j=r.at[name.replace(/0([12])_/,(_,k)=>'0'+(+k+1)+'_')]
   if(j===i||j==null)continue
   const v=sub(B.P[j],B.P[i])
   const k=name.includes('index')?-.11:name.includes('middle')?0:name.includes('ring')?.07:.15
   r.turn(B,name,arc(v,[sign*(.13+k),1,-.04]))
  }
 }

// Ground locomotion uses alternating diagonal contacts. Travel is measured in centimetres.
export function quadruped(r,S,phase=0,dir=null,variant=1,breath=0){
 const B=r.clone(S),moving=!!dir,travel=dir||[0,0],osc=Math.sin(phase*Math.PI*2)
 const swing=(k)=>{
  if(!moving)return [0,0]
  const u=(phase+(k>0?0:.5))%1
  const forward=u<.5?1-4*u:4*u-3
  const lift=u<.5?0:Math.sin((u-.5)*Math.PI*2)**2
  return [forward*10,lift]
 }
 const pelvis=r.at.pelvis
 r.set(B,pelvis,B.Q[pelvis],[moving?osc*2.15:breath*.54,-11,45.46])
 r.turn(B,'pelvis',axis(Y,-5.7))
 const chest=dirVec(r,B,'pelvis','spine_05')
 r.turn(B,'spine_01',arc(chest,[.01,1,.085+.014*breath]))
 const chin=dirVec(r,B,'spine_05','head')
 r.turn(B,'neck_01',arc(chin,[.02,1,-.59+.035*breath]))
 for(const s of 'lr'){
  const sign=s==='l'?1:-1
  const [offset,lift]=swing(sign),[step,kneeLift]=swing(-sign)
  const clav='clavicle_'+s,upper='upperarm_'+s
  const armVec=dirVec(r,B,clav,upper)
  const h=52.4+breath*.36-1.6*Math.abs(osc)*(moving?1:0)
  r.turn(B,clav,arc(armVec,[armVec[0],armVec[1],h-r.P(B,clav)[2]]))
  // Both toes trail the shin with a small outward turn.
  const ankle='foot_'+s
  const toe='ball_'+s
  const foot=mul(arc(dirVec(r,B,ankle,toe),[sign*3.4,-7.2,-12.5]),r.Q(B,ankle))
  const goal=[sign*16+step*travel[0],-51+step*travel[1],(sign<0?13.9:15.25)+(moving?1.5:0)+kneeLift*4]
  leg(r,B,s,goal,[sign*.08+.024*step*travel[0],1,-1.2])
  r.set(B,r.at['foot_'+s],foot,r.P(B,'foot_'+s))
  const p=[sign*23+offset*travel[0],42+offset*travel[1],2.15+lift*6]
  r.arm(B,s,p,[sign*.4,-1,.12],{q:palm(r,s)})
  spread(r,B,s,sign)
 }
 return B
}
const dirVec=dir


export function rightStep(r,S,k){
 if(k<=0||k>=1)return
 const foot='foot_r',ankle=r.P(S,foot),rotation=r.Q(S,foot)
 const wave=4*k*(1-k),start=[-16,-51,16],end=[-18,23,8.94]
 const goal=add(mix(start,end,k),[-12*wave,0,9*wave])
 const pole=sub(r.P(S,'calf_r'),r.P(S,'thigh_r'))
 leg(r,S,'r',goal,pole)
 r.set(S,r.at[foot],rotation,r.P(S,foot))
}

// Fit the study mesh at its own bind proportions. Each open finger follows a single
// longitudinal axis from the knuckle to its tip, with a small fan across the palm.
export function finishDigits(r,S,s,amount){
 if(amount<=0)return
 const sign=s==='l'?1:-1,hand='hand_'+s,base=r.P(S,hand)
 const local=mul(r.Q(S,hand),inv(palm(r,s)))
 const pos=(dx,dy,dz)=>add(base,rot(local,[dx*sign,dy,dz]))
 const names=['index','middle','ring','pinky']
 const offsets=[-2.37,-.43,1.39,3.04],reach=[7.75,8.05,7.68,6.65]
 const slopes=[-.08,.055,.17,.29]
 for(let j=0;j<names.length;j++){
  const name=names[j],n=k=>name+'_'+k+'_'+s
  const met=n('metacarpal'),chain=[met,n('01'),n('02'),n('03')]
  const fwd=unit(rot(local,[sign*slopes[j],1,.12]))
  let root=pos(offsets[j],reach[j],-1.55)
  for(let k=0;k<4;k++){
   const id=r.at[chain[k]],next=r.at[chain[Math.min(3,k+1)]],prev=r.at[chain[Math.max(0,k-1)]]
   const bind=k===3?sub(r.rest[id].p,r.rest[prev].p):sub(r.rest[next].p,r.rest[id].p)
   const start=k===0?pos(offsets[j]*.56,3.4,-1.03):root
   const aim=k===0?unit(sub(root,start)):fwd
   const swing=arc(rot(mul(S.Q[id],inv(r.rest[id].q)),bind),aim)
   S.Q[id]=slerp(S.Q[id],mul(swing,S.Q[id]),amount)
   S.P[id]=mix(S.P[id],start,amount)
   if(k>0)root=add(root,fwd,Math.hypot(...bind)*.88)
  }
 }
}
