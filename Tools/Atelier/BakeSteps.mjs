// Writes Step.bin and Leap.bin in Assets/Characters/Motion and Content/Pryors/Motion: the steps of a body that faces
// its aim and the jumps, approved on 28 December 2026 for Raven and for Hush.
//   node Tools/Atelier/BakeSteps.mjs [--check]
// Reads the approved study in output/step-compare, which stays out of Git. Both bodies are solved on the joints of the
// game's driver (SK_Model_F), so the result must not go through RetargetDriver.py. Hush's hips and legs are the ones of
// his own body in the study: his skin follows the rotations of the driver, whose legs are 2% shorter.
// Both files: magic, version 1, tracks, clips, 60 Hz, the Gesture 11 track names in order, then the clips. Every clip
// ends with duration, frames and samples (time, pelvis x y z, 0, local rotations), after its own header:
// Step 'STEP': body (0 Raven, 1 Hush), hands (0 grenade, 1 long gun, 2 pistol), pace (0 slow, 1 fast), way (forward,
//   back, left, right, forward left, forward right, back left, back right), ground speed in cm/s. The left foot is
//   loaded at the same phase as in the walk or the run of Stride.bin, so any two of them share their feet.
// Leap 'LEAP': body, hands (0 empty, 1 long gun, 2 pistol), pace it left the ground at (0 standing, 1 walk, 2 run,
//   3 sprint), whether the free hand stays on the handguard, the second of the touchdown, the one that hands over to
//   the next stride, and the phase at which the walk, the run and the sprint take it. It starts leaving the ground.
//   The height of the capsule is not in it.
import fs from 'fs';import path from 'path';import{fileURLToPath,pathToFileURL}from'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),STUDY=path.join(ROOT,'output/step-compare'),check=process.argv.includes('--check');
const gesture=fs.readFileSync(path.join(ROOT,'Content/Pryors/Motion/Gesture11.bin')),tracks=gesture.readUInt32LE(8),names=[];
for(let i=0,o=20;i<tracks;i++){const n=gesture.readUInt16LE(o);names.push(gesture.toString('ascii',o+2,o+2+n));o+=2+n}
process.chdir(path.join(ROOT,'output/loco-compare'));process.env.DRIVER='1';
const at=p=>import(pathToFileURL(path.join(STUDY,p)).href),C=await at('core.mjs'),L=await at('lib.mjs'),{mul,inv,mix,slerp,norm4,cross,dot,unit,sub,rot}=await at('../preview_base/base/math.js');
const J=p=>JSON.parse(fs.readFileSync(path.join(STUDY,p))),fr=u=>((u%1)+1)%1;
const WAYS=['F','B','L','R','FL','FR','BL','BR'],SPEED=[120,251],GAIT=['walk','run'];
const LEGS=['pelvis',...['l','r'].flatMap(s=>['thigh_','calf_','foot_','ball_'].map(b=>b+s))];
// A saved frame is position and rotation of every bone in turn. A pose keeps the hips and the local rotations.
const reader=(r,bones,own)=>{const of=Object.fromEntries(bones.map((b,i)=>[b,i*7])),T=names.map(b=>[of[b],of[r.B[r.par[r.at[b]]]]]);if(T.some(([a,p],k)=>a==null||p==null&&k))throw Error('bones');
 // The study places the elbow and the wrist by hand. The game only keeps rotations, so each arm bone is aimed at the next joint.
 const arms=[];for(const s of'lr')for(const[a,b]of[['upperarm_','lowerarm_'],['lowerarm_','hand_']])arms.push([of[a+s],of[b+s],r.LP[r.at[b+s]]]);
 return(f,g)=>{f=f.slice();const q=o=>f.slice(o+3,o+7);for(const[a,b,rest]of arms){const from=unit(rot(q(a),rest)),to=unit(sub(f.slice(b,b+3),f.slice(a,a+3))),c=cross(from,to);f.splice(a+3,4,...norm4(mul(norm4([...c,1+dot(from,to)]),q(a))))}
  let p=f.slice(of.pelvis,of.pelvis+3);
  if(g){for(const b of LEGS)f.splice(of[b]+3,4,...norm4(mul(mul(g.slice(of[b]+3,of[b]+7),inv(own.ref[own.at[b]].q)),r.ref[r.at[b]].q)));p=g.slice(of.pelvis,of.pelvis+3)}
  return{p,q:T.map(([a,p])=>p==null?q(a):mul(inv(q(p)),q(a)))}}};
// Crossing the feet, one shin would pass through the other. The leg in the air goes round it, up to 10.5 cm away.
const segment=(a,b,c,d)=>{let m=99,v=null;for(let i=0;i<=16;i++)for(let j=0;j<=16;j++){const w=sub(mix(a,b,i/16),mix(c,d,j/16)),l=Math.hypot(...w);if(l<m){m=l;v=w}}return[m,v]};
const apart=(r,frames)=>{const n=frames.length,made=()=>frames.map(f=>{const Q=r.LQ.slice();names.forEach((b,k)=>Q[r.at[b]]=f.q[k]);return r.fk({L:Q,pelvis:f.p})}),shins=S=>segment(r.P(S,'calf_l'),r.P(S,'foot_l'),r.P(S,'calf_r'),r.P(S,'foot_r'));
 const before=Math.min(...made().map(S=>shins(S)[0]));if(before>=10.5)return frames;
 for(let turn=0;turn<12;turn++){const F=made(),G=F.map(shins),i0=G.reduce((b,g,i)=>g[0]<G[b][0]?i:b,0);if(G[i0][0]>=10.4)break;
  const S0=F[i0],c=r.P(S0,'ball_l')[2]>r.P(S0,'ball_r')[2]?'l':'r',side=c=='l'?1:-1,away=unit([0,Math.sign(G[i0][1][1]*side)||1,0]),push=(10.8-G[i0][0])*.7,ground=Math.min(...F.map(S=>r.P(S,'ball_'+c)[2]));
  frames=frames.map((f,i)=>{const d=Math.abs(((i-i0+n*1.5)%n)-n/2)/n,S=F[i],up=Math.min(1,Math.max(0,(r.P(S,'ball_'+c)[2]-ground-.4)/1.5)),w=Math.cos(Math.min(1,d/.16)*Math.PI/2)**2*up;if(w<1e-4)return f;
   const a=r.P(S,'foot_'+c),q=r.Q(S,'foot_'+c);C.leg(r,S,c,a.map((x,k)=>x+away[k]*push*w));r.turn(S,'foot_'+c,mul(q,inv(r.Q(S,'foot_'+c))));return{p:f.p,q:names.map(b=>r.par[r.at[b]]<0?r.Q(S,b):r.local(S,b))}})}
 console.log('  shins',before.toFixed(1),'to',Math.min(...made().map(S=>shins(S)[0])).toFixed(1),'cm');return frames};
const flat=(r,S,bones)=>bones.flatMap(b=>[...r.P(S,b),...r.Q(S,b)]);
const between=(a,b,x)=>({p:mix(a.p,b.p,x),q:a.q.map((v,i)=>slerp(v,b.q[i],x))});
const samples=(pose,dur)=>{const n=Math.ceil(dur*60-1e-4),rows=[];let last=null;for(let i=0;i<=n;i++){const t=Math.min(i/60,dur),S=pose(t),row=[t,...S.p,0];S.q.forEach((q,k)=>{if(last&&q.reduce((s,x,j)=>s+x*last[5+4*k+j],0)<0)q=q.map(x=>-x);row.push(...q)});rows.push(last=row)}
 const h=Buffer.alloc(8);h.writeFloatLE(dur,0);h.writeInt32LE(rows.length,4);return Buffer.concat([h,Buffer.from(Float32Array.from(rows.flat()).buffer)])};
const ints=(...v)=>{const b=Buffer.alloc(4*v.length);v.forEach((x,i)=>b.writeInt32LE(x,4*i));return b},reals=(...v)=>Buffer.from(Float32Array.from(v).buffer);
const file=(magic,clips)=>{const head=Buffer.alloc(20);head.write(magic,0,'ascii');head.writeUInt32LE(1,4);head.writeUInt32LE(tracks,8);head.writeUInt32LE(clips.length,12);head.writeFloatLE(60,16);
 return Buffer.concat([head,...names.map(n=>{const b=Buffer.alloc(2+n.length);b.writeUInt16LE(n.length,0);b.write(n,2,'ascii');return b}),...clips])};
const middle=(get,dur)=>{const c=C.contact(get,'L',dur);return c.a+c.n/2};
// Jumps (29 December 2026): the face stays ahead and level, and with a long gun the trunk turns 45% less over the hips
// and, running and sprinting, leans 75% less to the side. The legs are untouched. The arms of a long gun are the still hold of PryorsLeapHold.inl, one per weapon. The
// standing jump brings the stand they go back to.
const turned=(r,p,edit)=>{const Q=r.LQ.slice();names.forEach((b,k)=>Q[r.at[b]]=p.q[k]);const S=r.fk({L:Q,pelvis:p.p}),q=p.q.slice();for(const b of edit(S))q[names.indexOf(b)]=r.local(S,b);return{p:p.p,q}};
const about=(v,deg)=>{const a=deg*Math.PI/360,s=Math.sin(a);return[v[0]*s,v[1]*s,v[2]*s,Math.cos(a)]},SPINE=['spine_01','spine_02','spine_03','spine_04','spine_05'];
// Side tilt of a bone in degrees, and its level way ahead.
const tilt=(r,S,b)=>Math.asin(Math.max(-1,Math.min(1,rot(r.basis(S,b),[1,0,0])[2])))*180/Math.PI,level=(r,S,b)=>{const x=rot(r.basis(S,b),[1,0,0]),n=Math.hypot(x[0],x[1]);return[-x[1]/n,x[0]/n,0]};
const calm=(r,p,fast)=>turned(r,p,S=>{const q=mul(inv(r.basis(S,'pelvis')),r.basis(S,'spine_05')),t=2*Math.atan2(q[2]*Math.sign(q[3]||1),Math.abs(q[3]))*180/Math.PI;for(const b of SPINE)r.turn(S,b,about(unit(rot(r.basis(S,b),[0,0,1])),-t*.45/5));if(fast){const t=tilt(r,S,'spine_05'),a=level(r,S,'spine_05');for(const b of SPINE)r.turn(S,b,about(a,t*.75/5))}return SPINE});
const ahead=(r,p)=>turned(r,p,S=>{const t=tilt(r,S,'head');r.turn(S,'neck_01',about(level(r,S,'head'),t*.5));r.turn(S,'head',about(level(r,S,'head'),tilt(r,S,'head')-t*.1));const yaw=()=>{const v=rot(r.basis(S,'head'),[0,1,0]);return Math.atan2(v[0],v[1])*180/Math.PI},y=yaw();r.turn(S,'neck_01',about([0,0,1],y*.5));r.turn(S,'head',about([0,0,1],yaw()-y*.1));return['neck_01','head']});
const ARMS=['l','r'].flatMap(s=>['clavicle_','upperarm_','lowerarm_','hand_'].map(b=>names.indexOf(b+s)));
const steps=[],leaps=[];
[['f',''],['m','driver-']].forEach(([body,from],bi)=>{const r=C.rig(body),bones=C.bones(body),own=from&&C.rig(body,true),read=reader(r,bones,own),saved={},mine={},leg=x=>x.LP[x.at.calf_l].reduce((s,v)=>s+v*v,0)**.5+x.LP[x.at.foot_l].reduce((s,v)=>s+v*v,0)**.5,ratio=own?leg(r)/leg(own):1;
 // The strides in the phase of Stride.bin.
 const stride=(hands,gait)=>{if(hands!='none')L.setGun(hands);const b=L.build(r,body,hands,gait);return{dur:b.dur,at:x=>b.full(fr(x-b.mine.k))}};
 const load=GAIT.map(g=>{const s=stride('none',g);return middle(x=>C.joints(r,s.at(x)),s.dur)}),empty=GAIT.map(g=>stride('none',g));
 const cycle=o=>{const F=o.R.map(f=>f.slice(0,bones.length*7)),n=F.length;return{F,n,mid:middle(u=>{const x=fr(u)*n,i=Math.floor(x)%n;return o.P[i].map((p,k)=>mix(p,o.P[i+1][k],x-i))},o.dur)}};
 ['grenade','rifle','pistol'].forEach((hands,hi)=>{saved[hands]=J(`${from}steps-${body}-${hands}.json`);
  GAIT.forEach((gait,pace)=>WAYS.forEach((way,wi)=>{
   // Fast with a grenade: the legs of the long gun's step under the empty-handed run.
   const lent=hands=='grenade'&&pace,src=lent?'rifle':hands,o=(lent?(saved.rifle??=J(`${from}steps-${body}-rifle.json`)):saved[hands])[`${way},${gait},neu`],{F,n,mid}=cycle(o),shift=mid-load[pace];
   const legs=own&&cycle((mine[src]??=J(`steps-${body}-${src}.json`))[`${way},${gait},neu`]).F;if(legs&&legs.length!=n)throw Error('frames');
   let frames=F.map((f,i)=>{if(!lent)return read(f,legs?.[i]);const S=r.clone(empty[1].at(i/n-shift));bones.forEach((b,k)=>{const j=r.at[b];S.P[j]=f.slice(k*7,k*7+3);S.Q[j]=f.slice(k*7+3,k*7+7)});C.wear(r,S,C.joints(r,empty[1].at(i/n-shift)),'upper');C.grenade(r,S);return read(flat(r,S,bones),legs?.[i])});frames=apart(r,frames);
   steps.push(ints(bi,hi,pace,wi),reals(SPEED[pace]*ratio),samples(t=>{const x=fr(t/o.dur+shift)*n,i=Math.floor(x)%n;return between(frames[i],frames[(i+1)%n],x-Math.floor(x))},o.dur))}))});
 ['none','rifle','pistol'].forEach((hands,hi)=>{const all=J(`leap-${body}-${hands}.json`),up=own?J(`driver-leap-${body}-${hands}.json`):null;['idle','walk','run','sprint'].forEach((g,gi)=>{const o=all[g],T=o.pose.map((f,i)=>up?read(up[g].pose[Math.min(i,up[g].pose.length-1)],f):read(f)),F=T.map(p=>{if(hands=='rifle'){if(g=='idle'){p={p:p.p,q:p.q.slice()};for(const k of ARMS)p.q[k]=T[T.length-1].q[k]}p=calm(r,p,gi>1)}return ahead(r,p)});
  leaps.push(ints(bi,hi,gi,+o.two),reals(o.air,g=='idle'?o.air+.13:o.t1,...o.phase),samples(t=>F[Math.round(t*60)],(F.length-1)/60))})})});
// Header and samples were pushed apart.
const pack=(a,k)=>Array.from({length:a.length/k},(_,i)=>Buffer.concat(a.slice(i*k,i*k+k)));
for(const[name,data]of[['Step.bin',file('STEP',pack(steps,3))],['Leap.bin',file('LEAP',pack(leaps,3))]]){
 const out=['Assets/Characters/Motion/','Content/Pryors/Motion/'].map(p=>path.join(ROOT,p+name));
 if(check){const bad=out.filter(f=>!fs.existsSync(f)||!fs.readFileSync(f).equals(data));if(bad.length){console.error('Out of date:',bad.join(', '));process.exit(1)}console.log(name,'up to date')}
 else{for(const f of out)fs.writeFileSync(f,data);console.log(name,data.length,'bytes')}}
