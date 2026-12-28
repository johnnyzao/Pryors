"""Opening parts of the R-38. The approved body, outer cylinder, UV and lighter levels stay byte for byte; only the two flat ends of the
cylinder are cut open at L0 and L1, inside their own chart. Crane, rod, rounds and case use an empty corner of the same sheet.
Coordinates here are the game's: X forward, Y right, Z up, cm from the palm. levels.npz keeps Blender's Y, so it is negated both ways."""
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent;SRC=D.parent/'Base'
AX=5.603;X0=4.83823529;X1=10.10294118;PITCH=1.5;CH=.48;REC=2.13;DEEP=.15;HY,HZ=-.45,2.35;S=2048
ANG=np.radians(30+60*np.arange(6))
z=np.load(SRC/'levels.npz',allow_pickle=False)
def tri2(outer,holes):
    """Ear clipping of a polygon with holes, each hole joined to the outer line by a bridge."""
    P=[tuple(p) for p in outer]
    for H in sorted(holes,key=lambda h:-max(p[0] for p in h)):
        H=[tuple(p) for p in H][::-1];i=max(range(len(H)),key=lambda k:H[k][0]);h=H[i]
        def clear(q):
            d=np.subtract(q,h)
            for L in [P,*map(lambda k:[tuple(p) for p in k],holes)]:
                for a,b in zip(L,L[1:]+L[:1]):
                    if q in(a,b) or h in(a,b): continue
                    e=np.subtract(b,a);den=d[0]*e[1]-d[1]*e[0]
                    if abs(den)<1e-12: continue
                    w=np.subtract(a,h);t=(w[0]*e[1]-w[1]*e[0])/den;s=(w[0]*d[1]-w[1]*d[0])/den
                    if 1e-9<t<1-1e-9 and -1e-9<s<1+1e-9: return False
            return True
        j=min((k for k in range(len(P)) if clear(P[k])),key=lambda k:np.hypot(*np.subtract(P[k],h)))
        P=P[:j+1]+H[i:]+H[:i+1]+P[j:]
    idx=list(range(len(P)));out=[];c=lambda a,b,d:(b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0])
    while len(idx)>3:
        best=None
        for k in range(len(idx)):
            a,b,d=(P[idx[k-1]],P[idx[k]],P[idx[(k+1)%len(idx)]])
            if c(a,b,d)<=1e-10: continue
            if any(c(a,b,P[m])>1e-10 and c(b,d,P[m])>1e-10 and c(d,a,P[m])>1e-10 for m in idx if P[m] not in(a,b,d)): continue
            q=min(np.hypot(*np.subtract(a,d)),9);
            if best is None or q<best[0]: best=(q,k)
        k=best[1];out.append((P[idx[k-1]],P[idx[k]],P[idx[(k+1)%len(idx)]]));idx.pop(k)
    out.append(tuple(P[i] for i in idx));return out
class Mesh:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.tag=[]
    def tri(s,P,N,U,tag):
        P=np.array(P,float);N=np.array(N,float)
        if np.dot(np.cross(P[1]-P[0],P[2]-P[0]),N.mean(0))<0: P,N,U=P[::-1],N[::-1],list(U)[::-1]
        s.p.append(P);s.n.append(N);s.uv.append(np.array(U,float));s.tag.append(tag)
    def quad(s,P,N,U,tag):
        s.tri([P[0],P[1],P[2]],[N[0],N[1],N[2]],[U[0],U[1],U[2]],tag);s.tri([P[0],P[2],P[3]],[N[0],N[2],N[3]],[U[0],U[2],U[3]],tag)
    def arrays(s): return np.array(s.p),np.array(s.n),np.array(s.uv),np.array(s.tag)
# Frozen planar charts of the two ends (game Y): U from Z, V from Y.
capuv=[lambda y,q:(-.0252701172*q+.774241856,.0252701172*y+.503748626),lambda y,q:(-.0252701172*q+.772193599,-.0252701172*y+.213729504)]
# Empty square of the approved sheet, in pixels from the top left, 8 px from any chart.
BX,BY=993-297+8,1892-297+1+8;PX=46.
def spot(x,y): return ((BX+x)/S,1-(BY+y)/S)
def lathe(m,prof,seg,uvx,uvy,wide,tag,cy=0.,cz=0.,caps=()):
    """Turned part along X. prof: (x, r, smooth group). The chart unrolls: length to the right, turn downwards."""
    a=np.linspace(0,2*np.pi,seg+1);L=[0]
    for (xa,ra,_),(xb,rb,_) in zip(prof,prof[1:]): L.append(L[-1]+np.hypot(xb-xa,rb-ra))
    for k,((xa,ra,g),(xb,rb,_)) in enumerate(zip(prof,prof[1:])):
        t=np.array([xb-xa,rb-ra]);t/=np.linalg.norm(t);nx,nr=-t[1],t[0]
        for i in range(seg):
            c=[(np.cos(a[j]),np.sin(a[j])) for j in(i,i+1)];P=[];N=[];U=[]
            for x,r,l,j in((xa,ra,L[k],0),(xb,rb,L[k+1],0),(xb,rb,L[k+1],1),(xa,ra,L[k],1)):
                P.append((x,cy+r*c[j][0],cz+r*c[j][1]));N.append((nx,nr*c[j][0],nr*c[j][1]));U.append(spot(uvx+l*PX,uvy+(i+j)/seg*wide))
            if ra<1e-6: m.tri([P[0],P[1],P[2]],[N[0],N[1],N[2]],[U[0],U[1],U[2]],tag)
            elif rb<1e-6: m.tri([P[0],P[1],P[3]],[N[0],N[1],N[3]],[U[0],U[1],U[3]],tag)
            else: m.quad(P,N,U,tag)
    return L[-1]*PX
def cylinder(L):
    seg=(16,10)[L];rs=(40,24)[L];m=Mesh();o=z[f'obj{L}']=='cylinder';ch=z[f'chart{L}'];k=o&(ch=='drum/skin')
    p=z[f'p{L}'][k]*[1,-1,1];n=z[f'n{L}'][k]*[1,-1,1];keep=(p[:,::-1],n[:,::-1],z[f'uv{L}'][k][:,::-1])
    a6=np.linspace(0,2*np.pi,seg,endpoint=False);hole=lambda r=CH:[[(PITCH*np.cos(A)+r*np.cos(t),AX+PITCH*np.sin(A)+r*np.sin(t)) for t in a6] for A in ANG]
    mid=(X0+DEEP+X1)/2
    for e,(x,nx) in enumerate(((X0,-1),(X1,1))):
        v=p.reshape(-1,3);v=v[abs(v[:,0]-x)<1e-3];v=np.unique(v.round(6),axis=0);v=v[np.argsort(np.arctan2(v[:,2]-AX,v[:,1]))];out=[(q[1],q[2]) for q in v];uv=capuv[e];N=[(nx,0,0)]*3
        if e==0:
            rim=[(REC*np.cos(t),AX+REC*np.sin(t)) for t in np.linspace(0,2*np.pi,rs,endpoint=False)];fx=X0+DEEP
            for t in tri2(out,[rim]): m.tri([(x,*q) for q in t],N,[uv(*q) for q in t],'end')
            for A,B in zip(rim,rim[1:]+rim[:1]):
                w=lambda q:(0,-(q[0])/REC,-(q[1]-AX)/REC);s=lambda q,f:uv(q[0]*f,AX+(q[1]-AX)*f)
                m.quad([(x,*A),(x,*B),(fx,*B),(fx,*A)],[w(A),w(B),w(B),w(A)],[uv(*A),uv(*B),s(B,.985),s(A,.985)],'recess')
            for t in tri2(rim,hole()): m.tri([(fx,*q) for q in t],N,[uv(q[0]*(.985 if np.hypot(q[0],q[1]-AX)>2.1 else 1),AX+(q[1]-AX)*(.985 if np.hypot(q[0],q[1]-AX)>2.1 else 1)) for q in t],'recess')
        else:
            fx=x
            for t in tri2(out,hole()): m.tri([(x,*q) for q in t],N,[uv(*q) for q in t],'end')
        for A,H in zip(ANG,hole()):
            c=(PITCH*np.cos(A),AX+PITCH*np.sin(A));s=lambda q:uv(c[0]+(q[0]-c[0])*.12,c[1]+(q[1]-c[1])*.12);w=lambda q:(0,(c[0]-q[0])/CH,(c[1]-q[1])/CH)
            for a,b in zip(H,H[1:]+H[:1]): m.quad([(fx,*a),(fx,*b),(mid,*b),(mid,*a)],[w(a),w(b),w(b),w(a)],[uv(*a),uv(*b),s(b),s(a)],'bore')
    q=m.arrays();return keep,q
CRANE=[(HY+.2*np.cos(t),HZ+.2*np.sin(t)) for t in np.radians(np.arange(180,361,30))]+[(.10,2.75),(.42,3.4),(.50,4.6)]+[(.52*np.cos(t),AX+.52*np.sin(t)) for t in np.radians(np.arange(0,181,30))]+[(-.52,4.6),(-.55,3.4),(-.64,2.8)]
CX0,CX1=10.125,10.44
def crane(L):
    m=Mesh();C=CRANE if L==0 else CRANE[::2]
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(C,C[1:]+C[:1]));C=C if area>0 else C[::-1];b=.05;G=[]
    for i in range(len(C)):
        a,c,d=map(np.array,(C[i-1],C[i],C[(i+1)%len(C)]));n=[(v:=q-p,np.array([v[1],-v[0]])/np.hypot(*v))[1] for p,q in((a,c),(c,d))];k=sum(n);G.append(tuple(k/np.hypot(*k)))
    I=[(p[0]-g[0]*b,p[1]-g[1]*b) for p,g in zip(C,G)];face=lambda q:spot(8+(q[1]-1.95)*PX,4+(q[0]+.85)*PX)
    for x,nx in((CX0,-1),(CX1,1)):
        for t in tri2(I,[]): m.tri([(x,*q) for q in t],[(nx,0,0)]*3,[face(q) for q in t],'crane')
        for i in range(len(C)):
            j=(i+1)%len(C);r=[(nx*.7,G[k][0]*.7,G[k][1]*.7) for k in(i,j)]
            m.quad([(x,*I[i]),(x,*I[j]),(x-nx*b,*C[j]),(x-nx*b,*C[i])],[r[0],r[1],r[1],r[0]],[face(I[i]),face(I[j]),face(C[j]),face(C[i])],'crane')
    l=0
    for i in range(len(C)):
        j=(i+1)%len(C);d=np.hypot(*np.subtract(C[j],C[i]));u=lambda t,h:spot(8+t*PX*.55,76+h*14);g=[(0,*G[i]),(0,*G[j])]
        m.quad([(CX0+b,*C[i]),(CX0+b,*C[j]),(CX1-b,*C[j]),(CX1-b,*C[i])],[g[0],g[1],g[1],g[0]],[u(l,0),u(l+d,0),u(l+d,1),u(l,1)],'crane');l+=d
    s=(14,8)[L];lathe(m,[(X1-.0,.30,0),(CX0+.02,.30,0)],s,8,96,20,'rod',0,AX)
    lathe(m,[(CX1-.02,.17,0),(11.95,.17,0),(11.95,.24,0),(12.35,.24,0),(12.40,.19,0),(12.40,0,0)],s,40,96,40,'rod',0,AX);return m.arrays()
# Cartridge along +X, rim face at 0. Shared by the six rounds and the empty case.
RIM=[(0,0,0),(0,.13,0),(.0,.50,0),(.02,.53,0),(.10,.53,0),(.13,.455,0)]
def round_(m,L,y=0,q=0,empty=False):
    s=(14,8)[L];w=78;x=8;v=142
    lathe(m,RIM+[(2.60,.455,0)]+([(2.60,.41,0),(1.5,.40,0),(1.5,0,0)] if empty else []),s,x,v,w,'case',y,q)
    if not empty: lathe(m,[(2.60,.44,0),(2.95,.43,0),(3.30,.36,0),(3.55,.24,0),(3.68,.10,0),(3.70,0,0)][::1 if L==0 else 1],s,x+196,v,w,'lead',y,q)
def rounds(L):
    m=Mesh()
    for A in ANG: round_(m,L,PITCH*np.cos(A),PITCH*np.sin(A))
    # Thin steel clip behind the case heads: it drops into the recess of the cylinder with them.
    s=(24,12)[L];a=np.linspace(0,2*np.pi,s+1);f=lambda y,q:spot(204+(y+1.22)*26,76+(q+1.22)*26)
    for x,nx in((.045,-1),(.085,1)):
        for i in range(s): m.tri([(x,0,0),(x,1.22*np.cos(a[i]),1.22*np.sin(a[i])),(x,1.22*np.cos(a[i+1]),1.22*np.sin(a[i+1]))],[(nx,0,0)]*3,[f(0,0),f(1.22*np.cos(a[i]),1.22*np.sin(a[i])),f(1.22*np.cos(a[i+1]),1.22*np.sin(a[i+1]))],'clip')
    return m.arrays()
def case(L):
    m=Mesh();round_(m,L,empty=True);return m.arrays()
def smooth(p,n,t,crease=50):
    """Average the normals of touching faces that turn less than the crease."""
    out=n.copy();key={}
    for i,q in enumerate(p.reshape(-1,3).round(4)): key.setdefault(tuple(q),[]).append(i)
    f=n.reshape(-1,3);o=out.reshape(-1,3);c=np.cos(np.radians(crease))
    for I in key.values():
        M=f[I];K=M@M.T>c;o[I]=K@M
    return out/(np.linalg.norm(out,axis=2,keepdims=True)+1e-9)
def all_parts():
    P={}
    for L in(0,1):
        keep,(p,n,uv,t)=cylinder(L);c=crane(L);n2=smooth(c[0],c[1],c[3])
        P[f'Piece{L}']=(np.r_[keep[0],p,c[0]],np.r_[keep[1],n,n2],np.r_[keep[2],uv,c[2]],np.r_[np.full(len(keep[0]),'skin'),t,c[3]])
        for k,f in(('Rounds',rounds),('Case',case)): q=f(L);q[0][...,0]+=.02;P[f'{k}{L}']=(q[0],smooth(q[0],q[1],q[3]),q[2],q[3])
    return P
if __name__=='__main__':
    P=all_parts();np.savez_compressed(D/'parts.npz',**{f'{k}_{n}':v for k,q in P.items() for n,v in zip(('p','n','uv','tag'),q)})
    for k,q in P.items():
        g=np.cross(q[0][:,1]-q[0][:,0],q[0][:,2]-q[0][:,0]);A=np.linalg.norm(g,axis=1);print(k,'tris',len(q[0]),'zero area',int((A<1e-7).sum()),'normals off',int((np.einsum('ij,ij->i',g,q[1].mean(1))<0).sum()),'x',q[0][...,0].min().round(3),q[0][...,0].max().round(3))
        # Every edge of a closed part is used once each way.
        e={}
        for t in q[0].round(3):
            for a,b in((0,1),(1,2),(2,0)): e[tuple(t[a]),tuple(t[b])]=e.get((tuple(t[a]),tuple(t[b])),0)+1
        print('   open edges',sum(1 for a,b in e if (b,a) not in e and a!=b))
