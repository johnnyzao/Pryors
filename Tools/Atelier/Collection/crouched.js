// The crouched stroke. The collarbone hardly moves, the elbow stays under the shoulder and the chest works with the arm.
// Empty hands bring the loot in front of the body. With a gun the hand comes back along the side to the hip. The T paths go
// over a table 75 cm high. The road is how empty hands leave the belly, over the thigh, and played backwards how they arrive.
// Solved on the joints of the game: crouched.json holds its rest pose and the crouched body the arm is laid over.
import {add,sub,mul,mulv,inv,rot,axis,dot,cross,unit,norm4,slerp,near} from './math.js';
// u | wrist x y z | elbow pole x y z | fingers x y z | palm x y z | collarbone forward, up (degrees)
export const tune={
 free:[
 [.00, 20,59,61, .5,-.3,-1, .05,.9,-.4, -.15,-.4,-.9, 9,0],
 [.12, 20,59,60, .5,-.3,-1, 0,.9,-.4, -.2,-.45,-.9, 9,0],
 [.27,  5,50,65, .6,-.2,-1, -.5,.8,-.1, -.3,-.6,-.7, 8,0],
 [.40, -8,34,70, .7,0,-1, -1,.35,.05, -.1,-1,-.2, 6,0],
 [.52,-11,25,72, 1,-.4,-.35, -1,.1,.05, .1,-1,0, 5,0],
 [.65, -9,27,75, 1,-.4,-.35, -1,.2,0, 0,-1,-.1, 5,0],
 [.80,  8,45,72, 1,-.5,-.45, -.45,.85,-.1, -.3,-.55,-.8, 7,0],
 [.91, 18,55,64, .5,-.3,-1, 0,.9,-.35, -.2,-.45,-.9, 9,0]],
 freeT:[
 [.00, 19,62,87.5, .95,-.3,-1, 0,1,0, -.1,-.1,-1, 9,0],
 [.12, 18,62,87, .95,-.3,-1, 0,1,0, -.1,-.1,-1, 9,0],
 [.27,  10,43,93, 1.2,-.8,-1, -.5,.8,.15, -.2,-.2,-1, 8,0],
 [.40, -6,30,85.5, 1.2,-.6,-1, -1,.3,.2, -.1,-.8,-.5, 6,0],
 [.52,-11,25,73, .7,.1,-1, -1,.1,.15, .1,-1,0, 5,0],
 [.65, -9,26,73, .7,.1,-1, -1,.15,.2, 0,-1,-.1, 5,0],
 [.80,  9,38,94, 1.1,-.7,-1.05, -.5,.8,.2, -.2,-.2,-1, 7,0],
 [.91, 17,54,92, .95,-.3,-1, 0,1,.05, -.1,-.1,-1, 9,0]],
 side:[
 [.00, 22,59,61, .5,-.4,-1, .05,.9,-.4, -.15,-.4,-.9, 8,0],
 [.12, 28,48,58, .4,-.5,-1, .15,.9,-.4, -.4,-.35,-.8, 7,0],
 [.26, 37,27,54, .6,-.8,-1, .25,.85,-.5, -.9,.1,-.3, 3,0],
 [.40, 39.5,14,54, .75,-.8,-.8, .25,.7,-.65, -1,.2,-.1, -1,1],
 [.52, 40,12,54, .8,-.8,-.8, .25,.7,-.65, -1,.2,-.1, -2,1],
 [.65, 39,20,54, .65,-.8,-.9, .25,.75,-.6, -1,.2,-.2, 1,0],
 [.80, 32,42,60, .4,-.5,-1, .15,.9,-.4, -.5,-.3,-.8, 5,0],
 [.91, 25,54,63, .5,-.4,-1, .1,.9,-.35, -.25,-.4,-.9, 8,0]],
 sideT:[
 [.00, 21,62,87.5, .95,-.3,-1, .05,1,0, -.1,-.1,-1, 8,0],
 [.12, 27,51,89, .8,-.5,-1, .1,1,.15, -.2,.1,-1, 7,0],
 [.25, 37,29,90, .75,-.8,-1, .15,1,.2, -.5,.1,-.9, 3,0],
 [.39, 40.5,15,73, .95,-.75,-.9, .45,.9,-.05, -.9,.3,-.2, -1,1],
 [.52, 41,13,61, 1,-.75,-.8, .3,.75,-.5, -1,.3,-.1, -2,1],
 [.65, 41,16,72, .95,-.75,-.9, .45,.9,0, -.9,.3,-.2, 1,0],
 [.79, 37,31,91, .75,-.8,-1, .15,1,.25, -.5,.1,-.9, 5,0],
 [.91, 25,54,88, .9,-.4,-1, .05,1,.05, -.1,0,-1, 8,0]]};
const curve=(K,u)=>{u-=Math.floor(u);const n=K.length,at=i=>{const k=Math.floor(i/n),a=K[i-k*n];return[a[0]+k,...a.slice(1)]};let i=n-1;while(K[i][0]>u)i--;const a=at(i-1),b=at(i),c=at(i+1),d=at(i+2),h=c[0]-b[0],s=(u-b[0])/h,q=s*s,w=q*s;return b.slice(1).map((_,k)=>{k++;const m0=(c[k]-a[k])/(c[0]-a[0])*h,m1=(d[k]-b[k])/(d[0]-b[0])*h;return(2*w-3*q+1)*b[k]+(w-2*q+s)*m0+(3*q-2*w)*c[k]+(w-q)*m1})};
const waves=(K,H=5,M=192)=>{const P=Array.from({length:M},(_,i)=>curve(K,i/M)),c=P[0].map((_,k)=>Array.from({length:H+1},(_,h)=>{let a=0,b=0;P.forEach((p,i)=>{const w=2*Math.PI*h*i/M;a+=p[k]*Math.cos(w);b+=p[k]*Math.sin(w)});return[a*(h?2:1)/M,b*2/M]}));return u=>c.map(x=>x.reduce((s,[a,b],h)=>s+a*Math.cos(2*Math.PI*h*u)+b*Math.sin(2*Math.PI*h*u),0))};
const mat=(f,n)=>{f=unit(f);n=unit(sub(n,mulv(f,dot(f,n))));const c=cross(f,n);const m=[[f[0],n[0],c[0]],[f[1],n[1],c[1]],[f[2],n[2],c[2]]],t=m[0][0]+m[1][1]+m[2][2];let q;
 if(t>0){const s=Math.sqrt(t+1)*2;q=[(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s,s/4]}else if(m[0][0]>m[1][1]&&m[0][0]>m[2][2]){const s=Math.sqrt(1+m[0][0]-m[1][1]-m[2][2])*2;q=[s/4,(m[0][1]+m[1][0])/s,(m[0][2]+m[2][0])/s,(m[2][1]-m[1][2])/s]}else if(m[1][1]>m[2][2]){const s=Math.sqrt(1+m[1][1]-m[0][0]-m[2][2])*2;q=[(m[0][1]+m[1][0])/s,s/4,(m[1][2]+m[2][1])/s,(m[0][2]-m[2][0])/s]}else{const s=Math.sqrt(1+m[2][2]-m[0][0]-m[1][1])*2;q=[(m[0][2]+m[2][0])/s,(m[1][2]+m[2][1])/s,s/4,(m[1][0]-m[0][1])/s]}return norm4(q)};
// Degrees of the chest at the object and at the bag: turn, roll, lean.
export const BODY={free:[[-6,1,2],[2,-1,-2]],side:[[5,4,-5],[-13,16,-7]]};
const MID=[13,27,77.5,.95,-.45,-.6,-.5,.6,-.3,-.5,-.6,-.5,3,0];
export const STANCES=[['free','free'],['freeT','free'],['side','side'],['sideT','side'],['free','free',true],['freeT','free',true]];
export function crouched(rig,data,names,frames){
 const{rest,local,seat,arm}=data,R=n=>rest[n],at=Object.fromEntries(data.bones.map((n,i)=>[n,i])),par=data.parents;
 const f0=sub(R('middle_01_l').p,R('hand_l').p);let n0=cross(f0,sub(R('index_01_l').p,R('pinky_01_l').p));if(n0[0]>0)n0=mulv(n0,-1);
 const H0=mul(inv(mat(f0,n0)),R('hand_l').q);rig.LP[rig.at.lowerarm_l]=[arm[0],0,0];rig.LP[rig.at.hand_l]=[arm[1],0,0];
 const under=n=>{const s=new Set([at[n]]);par.forEach((p,i)=>{if(s.has(p))s.add(i)});return[...s]};
 const turn=(S,n,q)=>{const o=S.P[at[n]].slice();for(const i of under(n)){S.P[i]=add(o,rot(q,sub(S.P[i],o)));S.Q[i]=norm4(mul(q,S.Q[i]))}};
 const one=(kind,path,hold)=>{const keys=[],chest=BODY[kind];
  for(let f=0;f<frames;f++){const u=f/frames,p=path(u),w=hold??u,src=hold==null?data.pose[f]:data.held,S={P:src.map(x=>x.slice(0,3)),Q:src.map(x=>x.slice(3))},out={};
   const e=.5-.5*Math.cos(2*Math.PI*(w-.02)),m=chest[0].map((v,i)=>v+(chest[1][i]-v)*e);
   for(const[n,k]of[['spine_02',.3],['spine_03',.35],['spine_05',.35]]){turn(S,n,axis([0,0,1],m[0]*k));turn(S,n,axis([0,1,0],-m[1]*k));turn(S,n,axis([1,0,0],-m[2]*k))}
   const Q=n=>S.Q[at[n]],P=n=>S.P[at[n]],cq=norm4(mul(mul(axis([0,0,1],p[12]),axis([0,1,0],-p[13])),mul(Q('spine_05'),seat))),cp=P('clavicle_l'),sh=add(cp,rot(mul(cq,inv(Q('clavicle_l'))),sub(P('upperarm_l'),cp)));
   const fake={P:[],Q:[]};fake.P[rig.at.upperarm_l]=sh;fake.Q[rig.at.lowerarm_l]=[0,0,0,1];
   const k=rig.solve(fake,'l',p.slice(0,3),p.slice(3,6),{q:norm4(mul(mat(p.slice(6,9),p.slice(9,12)),H0))}),hq=norm4(mul(k.lq,k.hand)),was=Q('hand_l');
   out.clavicle_l=cq;out.upperarm_l=k.uq;out.lowerarm_l=k.lq;out.hand_l=hq;
   const d=mul(inv(local.upperarm_l),mul(inv(cq),k.uq)),sp=near([0,0,0,1],norm4([d[0],0,0,d[3]]));
   for(const[t,s]of[['01',.65],['02',.30]])out['upperarm_twist_'+t+'_l']=mul(k.uq,slerp([0,0,0,1],inv(sp),s));
   for(const[t,s]of[['01',.72],['02',.34]])out['lowerarm_twist_'+t+'_l']=mul(k.lq,axis([1,0,0],k.w.twist*s));
   keys.push(names.map((n,i)=>{let q=out[n]??Q(n);if(/_l$/.test(n)&&!out[n])q=mul(mul(hq,inv(was)),Q(n));if(!/_l$|^spine/.test(n))return data.other[hold==null?f:Math.floor(hold*frames)][n];return norm4(mul(q,inv(R(n).q)))}))}
  return keys};
 return STANCES.map(([path,kind,road])=>{if(!road)return one(kind,waves(tune[path]));
  const a=waves(tune[path])(.57),b=waves(tune.side)(.5),ez=x=>x*x*(3-2*x);
  return one(kind,u=>{const x=ez(Math.min(1,u*frames/(frames-1)/.92)),q=1-x;return a.map((v,k)=>q*q*v+2*q*x*(2*MID[k]-(v+b[k])/2)+x*x*b[k])},.57)});
}
