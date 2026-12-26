// Bake the approved forward collapse on the game driver. See Downed/README.md.
// ERGB v3 appends local digit deltas after the six ERGB v2 joint heights.
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
import {finishDigits} from './Downed/support.mjs'
import {Rig} from './Downed/rig.mjs'
import {unpack,skinned,owner} from './Downed/skin.mjs'
import {decode,sources,pose,place,floor,settle,limits,toLocal,blend,sample} from './Downed/poses.mjs'
import {add,sub,rot,mul,inv,unit,axis,mix,clamp,slerp,ease,dist,dot,DEG,norm4,near} from './Downed/math.mjs'
const root=fileURLToPath(new URL('../../',import.meta.url)),source=root+'Tools/Atelier/Downed/source/'
const bytes=n=>new Uint8Array(read(source+n)).buffer,json=n=>JSON.parse(read(source+n+'.json'))
const r=new Rig(json('movimento'),json('hush'),'hush'),skin=unpack(json('hush'),bytes('hush-0.bin'))
const clips=Object.fromEntries(Object.entries(sources).map(([a,n])=>[a,decode(bytes(n+'.bin'))]))
const test=process.argv.includes('--trial'),check=process.argv.includes('--check'),out=root+'output/knock-01-bake/'
const targets=test?[out+'trial/']:['Assets/Characters/Motion/Downed/','Content/Pryors/Motion/Downed/'].map(d=>root+d)
const data=new Map(),reports={},pair=[],bodies=[],turn=axis([0,0,1],90)
const indexes=re=>Array.from({length:skin.n},(_,i)=>i).filter(i=>re.test(owner(skin,i)))
const patch=indexes(/^(spine|clavicle|upperarm_r|lowerarm_r|pelvis|hand_r|.*_0[123]_r)/),hands=Object.fromEntries(['r','l'].map(s=>[s,indexes(new RegExp('^(hand|index|middle|ring|thumb|pinky).*_'+s+'$'))]))
function distance(P,H,s,region=patch){
 const skinA=skinned(skin,r,P,region),skinB=skinned(skin,r,H,hands[s])
 const hand=r.P(H,'hand_'+s),nearby=skinA.filter(v=>dist(v,hand)<23)
 let d=3600
 for(const a of nearby)for(const b of skinB){
  const u=a[0]-b[0],v=a[1]-b[1],w=a[2]-b[2]
  d=Math.min(d,u*u+v*v+w*w)
 }
 return Math.sqrt(d)
}
function rescue(P,H,time){
 const reach=ease(.4,1.3,time)*(1-ease(6.26,6.69,time))
 if(!reach)return
 const clasp=ease(4.44,5.0,time)
 const shoulder=r.P(P,'upperarm_r'),back=r.P(P,'spine_02')
 const aim=mix(add(shoulder,[-10.5,-4,6.7]),add(r.P(P,'hand_r'),[-1,5,3]),clasp)
 const lean=(1-clasp)*clamp((dist(aim,r.P(H,'upperarm_r'))-44)*1.6,0,34)
 r.turn(H,'spine_01',axis([0,1,0],lean*reach))
 limits(r,H)
 for(const s of 'rl'){
  const w=s==='r'?reach:reach*(1-ease(5.36,5.84,time))
  if(!w)continue
  const arm='upperarm_'+s,hand='hand_'+s,elbow='lowerarm_'+s
  const pole=mix(sub(r.P(H,elbow),r.P(H,arm)),[-12,19,-18],s==='r'?clasp:0)
  const goal=s==='r'?aim:add(back,[-17,-2,14])
  r.arm(H,s,mix(r.P(H,hand),goal,w),pole,{q:r.Q(H,hand)})
 }
 limits(r,H)
}
function local(S,helper){
 const A=toLocal(r,S)
 A.offsets=[]
 for(const name of clips.idle.names){
  if(!/^(index|middle|ring|pinky|thumb)_/.test(name))continue
  const i=r.at[name],p=r.par[i]
  A.offsets[i]=rot(inv(S.Q[p]),sub(S.P[i],S.P[p]))
 }
 if(helper){
  A.pelvis=rot(turn,add(A.pelvis,[60,7.7,0]))
  A.L[0]=r.LQ[0]
 }
 return A
}
function frame(a,t,f){
 let S=pose(r,clips,1,a,t)
 if(a==='lift'){
  const k=ease(.04,.64,t)
  S=limits(r,r.fk(blend(toLocal(r,S),sample(r,clips.lift,t),k)))
 }
 if(a==='revive'||a==='lift'){
  const take=sample(r,clips.lift,a==='lift'?t:0)
  const reach=a==='lift'?1:ease(4.27,5,t)
  const A=toLocal(r,S)
  for(const name of clips.idle.names){
   if(!/^(clavicle|upperarm|lowerarm|hand|index|middle|ring|pinky|thumb).*_r$/.test(name))continue
   const i=r.at[name]
   A.L[i]=slerp(A.L[i],take.L[i],reach)
  }
  S=limits(r,r.fk(A))
  if(reach>0){
   const before=toLocal(r,S)
   const ref=r.fk(take)
   place(ref,floor(skin,r,ref),false)
   const target=add(r.P(ref,'hand_r'),[0,0,floor(skin,r,S)])
   const pole=mix([-15,-8,-24],sub(r.P(ref,'lowerarm_r'),r.P(ref,'upperarm_r')),ease(0,.64,t)*(a==='lift'?1:0))
   r.arm(S,'r',mix(r.P(S,'hand_r'),target,reach),pole,{q:slerp(r.Q(S,'hand_r'),r.Q(ref,'hand_r'),reach)})
   S=limits(r,r.fk(blend(before,toLocal(r,S),ease(0,.35,reach))))
  }
  finishDigits(r,S,'r',1-reach)
  finishDigits(r,S,'l',a==='lift'?1-ease(.04,.64,t):1)
 }
 settle(skin,r,S,1,a,t)
 const helper=a==='aid'||a==='pull'
 if(helper)rescue(bodies[f],S,t+(a==='aid'?0:5))
 const A=local(S,helper),B=r.fk(A)
 const drop=floor(skin,r,B)
 A.pelvis[2]-=drop
 return A
}
const joint=['hand_l','hand_r','calf_l','calf_r','ball_l','ball_r']
for(const a of ['fall','idle','front','back','left','right','syringe','rise','revive','aid','lift','pull']){
 const c=clips[a],file=sources[a]+'.bin',buf=read(source+file),start=buf.length-c.f.byteLength
 // Neighbouring withdrawal samples must always read the original take.
 if(a==='syringe')clips[a]={...c,f:c.f.slice()}
 const width=c.w+3*c.names.length,encoded=Buffer.alloc(start+4*width*c.count)
 buf.copy(encoded,0,0,start)
 encoded.writeUInt32LE(3,4)
 const stats=reports[a]={frames:c.count,duration:c.duration,violations:{},peakTravel:0}
 let prev=null
 for(let f=0;f<c.count;f++){
  const t=f/60,A=frame(a,t,f),i=f*c.w,F=c.f
  F.set(A.pelvis,i+1)
  c.names.forEach((name,j)=>{
   const q=norm4(A.L[r.at[name]]),p=i+4+j*4
   F.set(f?near(F.subarray(p-c.w,p-c.w+4),q):q,p)
  })
  const deltas=new Float32Array(3*c.names.length)
  c.names.forEach((name,j)=>{
   const at=r.at[name]
   if(A.offsets[at])deltas.set(sub(A.offsets[at],r.LP[at]),j*3)
  })
  const B=r.fk({...sample(r,c,t),offsets:A.offsets})
  F.set(joint.map(n=>r.P(B,n)[2]),i+c.w-6)
  const pos=start+4*width*f
  Buffer.from(F.buffer,i*4,c.w*4).copy(encoded,pos)
  Buffer.from(deltas.buffer).copy(encoded,pos+c.w*4)
  if(a==='revive'||a==='lift')bodies[f]=B
  if(a==='aid'||a==='pull'){
   place(B,0,true)
   const time=t+(a==='aid'?0:5)
   if(a==='pull'&&f<=90){
    const gap=distance(bodies[f],B,'r',hands.r)
    stats.claspGap=Math.max(stats.claspGap||0,gap)
    assert(gap<.5,'Lost right-hand clasp at frame '+f)
   }
   pair.push([Math.round(time*60),...['r','l'].map(s=>+distance(bodies[f],B,s).toFixed(3))])
  }
  const angles=r.angles(B)
  for(const s of 'rl'){
   const [u,v,w]=['thigh_','calf_','foot_'].map(n=>r.P(B,n+s))
   angles['Knee '+s]=[Math.acos(clamp(dot(unit(sub(v,u)),unit(sub(w,v))),-1,1))*DEG,[0,150]]
  }
  for(const [name,[v,[lo,hi]]] of Object.entries(angles)){
   assert(Number.isFinite(v))
   if(v<lo-.01||v>hi+.01)stats.violations[name]=(stats.violations[name]||0)+1
  }
  if(prev)for(const b of ['hand_l','hand_r','pelvis','head','foot_l','foot_r'])stats.peakTravel=Math.max(stats.peakTravel,dist(r.P(B,b),r.P(prev,b)))
  prev=B
 }
 assert(c.f.every(Number.isFinite))
 data.set(file,encoded)
 console.log(a,stats.peakTravel.toFixed(2),stats.violations)
}
data.set('syringe.bin',data.get('syringe_gasp.bin'))
data.set('syringe_gasp_grip.bin',read(source+'syringe_gasp_grip.bin'))
if(test){
 mkdirSync(out,{recursive:true})
 write(out+'report.json',JSON.stringify({reports,pair},null,2))
 console.log(pair.filter(x=>x[0]%15===0).map(x=>x.join(' ')).join('\n'))
}
for(const row of Object.values(reports))assert.deepEqual(row.violations,{})
for(const dir of targets){
 if(!check)mkdirSync(dir,{recursive:true})
 for(const [file,b] of data)if(check)assert(read(dir+file).equals(b),file);else write(dir+file,b)
}
