// Reads the exported bodies. The page draws them, the tools skin them on the CPU to measure.
import{rot,inv,mul,add,sub,mulv}from'./math.mjs';
export function unpack(json,buf){const p=json.parts[0],n=p.vertices;let o=0;const F=c=>{const a=new Float32Array(buf,o,n*c);o+=n*c*4;return a},pos=F(3),nor=F(3),uv=F(2),w=F(4),j=new Uint16Array(buf,o,n*4);o+=n*8;return{n,pos,nor,uv,w,j,index:new Uint32Array(buf.slice(o)),groups:p.groups,names:Object.keys(json.bones),bones:json.bones}}
export function skinned(m,rig,S,list){const X=m.names.map(b=>{const i=rig.at[b],r=m.bones[b],q0=inv(r.slice(3));const q=mul(S.Q[i],q0);return{q,p:sub(S.P[i],rot(q,r.slice(0,3)))}});
 return list.map(i=>{let o=[0,0,0];const v=[m.pos[i*3],m.pos[i*3+1],m.pos[i*3+2]];for(let k=0;k<4;k++){const w=m.w[i*4+k];if(w){const b=X[m.j[i*4+k]];o=add(o,add(rot(b.q,v),b.p),w)}}return o})}
export function owner(m,i){let b=0,w=-1;for(let k=0;k<4;k++)if(m.w[i*4+k]>w){w=m.w[i*4+k];b=m.j[i*4+k]}return m.names[b]}
