// Vectors and quaternions as plain arrays. Unreal component space: cm, X left, Y forward, Z up.
export const mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
export const inv=q=>[-q[0],-q[1],-q[2],q[3]];
export const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const add=(a,b,s=1)=>[a[0]+b[0]*s,a[1]+b[1]*s,a[2]+b[2]*s],sub=(a,b)=>add(a,b,-1),mulv=(a,s)=>[a[0]*s,a[1]*s,a[2]*s];
export const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=a=>Math.hypot(a[0],a[1],a[2]),dist=(a,b)=>len(sub(a,b));
export const unit=a=>{const l=len(a)||1;return[a[0]/l,a[1]/l,a[2]/l]},mix=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t),lerp=(a,b,t)=>a+(b-a)*t;
export const rot=(q,v)=>{const t=cross(q,v).map(x=>2*x),c=cross(q,t);return[v[0]+q[3]*t[0]+c[0],v[1]+q[3]*t[1]+c[1],v[2]+q[3]*t[2]+c[2]]};
export const RAD=Math.PI/180,DEG=180/Math.PI;
export const axis=(a,deg)=>{const h=deg*RAD/2,s=Math.sin(h);return[a[0]*s,a[1]*s,a[2]*s,Math.cos(h)]};
export const norm4=q=>{const l=Math.hypot(...q)||1;return q.map(x=>x/l)};
export const near=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3]<0?b.map(x=>-x):b;
export const slerp=(a,b,t)=>{b=near(a,b);const d=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3];if(d>.9995)return norm4(mix(a,b,t));const o=Math.acos(d),s=Math.sin(o),x=Math.sin((1-t)*o)/s,y=Math.sin(t*o)/s;return a.map((v,i)=>v*x+b[i]*y)};
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),ease=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*x*(x*(6*x-15)+10)};
// Smooth bump: rises over [a,b], holds, falls over [c,d].
export const bump=(a,b,c,d,x)=>ease(a,b,x)*(1-ease(c,d,x));
export const frame3=(X,Y,Z)=>{const m=[[X[0],Y[0],Z[0]],[X[1],Y[1],Z[1]],[X[2],Y[2],Z[2]]],t=m[0][0]+m[1][1]+m[2][2];let q;
 if(t>0){const s=Math.sqrt(t+1)*2;q=[(m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s,s/4]}
 else{const i=m[0][0]>m[1][1]&&m[0][0]>m[2][2]?0:m[1][1]>m[2][2]?1:2,j=(i+1)%3,k=(i+2)%3,s=Math.sqrt(1+m[i][i]-m[j][j]-m[k][k])*2;q=[0,0,0,(m[k][j]-m[j][k])/s];q[i]=s/4;q[j]=(m[j][i]+m[i][j])/s;q[k]=(m[k][i]+m[i][k])/s}return norm4(q)};
// Frame whose Z is `a`, with X as close as possible to `x`.
export const along=(a,x)=>{a=unit(a);let X=sub(x,mulv(a,dot(a,x)));if(len(X)<1e-4)X=sub([.3,.9,.1],mulv(a,dot(a,[.3,.9,.1])));X=unit(X);return frame3(X,cross(a,X),a)};
// Shortest turn from a to b.
export const arc=(a,b)=>{a=unit(a);b=unit(b);const c=cross(a,b);return norm4([...c,1+dot(a,b)])};
export const T=(p,q)=>({p,q}),tmul=(a,b)=>({p:add(a.p,rot(a.q,b.p)),q:norm4(mul(a.q,b.q))}),tinv=a=>{const q=inv(a.q);return{p:rot(q,mulv(a.p,-1)),q}},tpt=(a,v)=>add(a.p,rot(a.q,v));
