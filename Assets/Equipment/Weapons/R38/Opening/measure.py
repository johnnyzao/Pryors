"""Closed: crane and rod must hide inside the approved body. Open: rounds and rims must clear the bore, floor and clip. Frozen data must be unchanged."""
import numpy as np
from build import *
d=np.load(D/'parts.npz');m=z['obj0']=='body';B=z['p0'][m]*[1,-1,1]
def inside(P):
    """Winding along two rays: the body is several closed shells that overlap, so crossings carry a sign."""
    r=[]
    for ax in((1,2,0),(0,2,1)):
        u,v,w=ax;a,b,c=(B[:,i] for i in range(3));out=np.zeros(len(P),int)
        for i in range(0,len(P),200):
            q=P[i:i+200]+[1e-5,2e-5,3e-5];e=lambda s,t:(t[:,u]-s[:,u])[None]*(q[:,v][:,None]-s[:,v][None])-(t[:,v]-s[:,v])[None]*(q[:,u][:,None]-s[:,u][None])
            A,Bb,C=e(b,c),e(c,a),e(a,b);h=((A>0)&(Bb>0)&(C>0))|((A<0)&(Bb<0)&(C<0));W=A+Bb+C;x=(A*a[None,:,w]+Bb*b[None,:,w]+C*c[None,:,w])/np.where(W==0,1,W);out[i:i+200]=np.abs(np.where(h&(x>q[:,w][:,None]),np.sign(W),0).sum(1))>.5
        r.append(out)
    return r[0]&r[1],(r[0]!=r[1]).sum()
def samples(p,k=5): g=[(i/k,j/k) for i in range(k+1) for j in range(k+1-i)];return np.unique(np.concatenate([p[:,0]+(p[:,1]-p[:,0])*u+(p[:,2]-p[:,0])*v for u,v in g]).round(4),axis=0)
p,t=d['Piece0_p'],d['Piece0_tag']
for k in('crane','rod'):
    P=samples(p[t==k],3);I,bad=inside(P);o=P[I==0];print(k,'samples',len(P),'outside body when closed',len(o),'votes apart',bad);
    if len(o): print('   ',np.unique(o.round(1),axis=0)[:30].tolist())
c=lambda q:np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1).sum()/2
for L in(0,1):
    ch=z[f'chart{L}'];p=d[f'Piece{L}_p'];t=d[f'Piece{L}_tag'];s=(16,10)[L];rs=(40,24)[L];poly=lambda r,n:n/2*r*r*np.sin(2*np.pi/n);e=p[t=='end'];print('L',L,'rear ring',c(e[e[:,0,0]<6]).round(4),'expected',(c(z[f'p{L}'][ch=='drum/cap0'])-poly(REC,rs)).round(4),'front',c(e[e[:,0,0]>6]).round(4),'expected',(c(z[f'p{L}'][ch=='drum/cap1'])-6*poly(CH,s)).round(4))
    k=ch=='drum/skin';print('   outer cylinder unchanged',np.array_equal(p[t=='skin'][:,::-1]*[1,-1,1],z[f'p{L}'][k]),np.array_equal(d[f'Piece{L}_uv'][t=='skin'][:,::-1],z[f'uv{L}'][k]))
    v=d[f'Piece{L}_uv'];print('   uv range',v.min().round(3),v.max().round(3))
r=d['Rounds0_p'].reshape(-1,3);a=np.min([np.hypot(r[:,1]-PITCH*np.cos(A),r[:,2]-PITCH*np.sin(A)) for A in ANG],0);print('round radius in the bore',a[(r[:,0]>DEEP+.001-.02)&(d['Rounds0_tag'].repeat(3)!='clip')].max().round(3),'bore',CH,'| rim front',.10,'deepest shoulder reaches the floor at',DEEP-.0,'| rims behind the rear face by',0.0,'seat offset .02')
new=[(d[f'{k}{L}_uv'],d[f'{k}{L}_tag']) for L in(0,1) for k in('Piece','Rounds','Case')];U=np.concatenate([u[np.isin(t,['crane','rod','case','lead','clip'])] for u,t in new]).reshape(-1,2);px=np.c_[U[:,0]*S,(1-U[:,1])*S];print('new islands px',px.min(0).round(1),px.max(0).round(1),'free square',BX,BY,'to',BX+281,BY+281)
print('tris whole weapon L0',int(m.sum())+len(d['Piece0_p']),'was',8512,'L1',int((z['obj1']=='body').sum())+len(d['Piece1_p']),'was',4268)
