"""AWX: only what belongs to this weapon. Sizes in cm read on the approved HD (src/AWX_HD.blend)."""
import os,sys,math,numpy as np
from mathutils.geometry import delaunay_2d_cdt
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(os.path.dirname(H),'method'))
import kit;kit.TOL=(0,.035,.15,.8)   # the far level may move more: this weapon has twice the parts
from kit import *
from probe import Probe
CY=.02                                   # the HD stands 0.2 mm off centre
ASSETS={'':['body','mag','bolt'],'_Fixed':['body'],'_Piece':['mag'],'_Bolt':['bolt']}
ANCHORS=dict(body=(.4,.3),handguard=(.7,.6),stock=(.25,.8),grip=(.1,.35),mag=(.95,.3),metal=(.5,1.))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1);BZ=9.25;SZ=15.7   # heights of the barrel and of the scope
CUT=lambda x:-.32+.095*(x-10.8)          # slope of the magazine cut, same as the game
_p=None
def P():
    global _p
    if _p is None:_p=Probe(H+'/src/SM_AWX_Body.npz')
    return _p
_r={}
def ring(key,*a,**k):
    if key not in _r:
        r=np.array(P().ring(*a,**k));r[:,1]-=CY;_r[key]=r
    return _r[key]
# ---- half width of the green stock, read on the HD (hfield.py)
_h=np.load(H+'/src/h.npz');_hh,_ho,_hk=_h['h'].astype(float),_h['o'],float(_h['k'])
def field(p):
    p=np.asarray(p,float);u=np.clip((p[...,0]-_ho[0])*_hk-.5,0,_hh.shape[1]-1.001);v=np.clip((p[...,1]-_ho[2])*_hk-.5,0,_hh.shape[0]-1.001);i=u.astype(int);j=v.astype(int);a=u-i;b=v-j
    return _hh[j,i]*(1-a)*(1-b)+_hh[j,i+1]*a*(1-b)+_hh[j+1,i]*(1-a)*b+_hh[j+1,i+1]*a*b
def grad(p,e=.12):
    p=np.asarray(p,float);return np.stack([field(p+(e,0))-field(p-(e,0)),field(p+(0,e))-field(p-(0,e))],-1)/2/e
FT=(.035,.12,.32,1.3)
def inpoly(q,loops):
    r=np.zeros(len(q),bool)
    for l in loops:
        a=np.asarray(l);b=np.roll(a,-1,0)
        for (x0,y0),(x1,y1) in zip(a,b):
            if y0!=y1:r^=((y0>q[:,1])!=(y1>q[:,1]))&(q[:,0]<(x1-x0)*(q[:,1]-y0)/(y1-y0)+x0)
    return r
def surf(loops,pocket,tol):
    """kept on disk: it only depends on what comes in"""
    import hashlib,pickle
    f=H+'/src/surf_'+hashlib.md5(pickle.dumps([np.round(np.concatenate(loops+pocket),4).tobytes(),[len(l) for l in loops+pocket],tol,_hh.tobytes(),4])).hexdigest()[:12]+'.npz'
    if not os.path.exists(f):v,t=surf_(loops,pocket,tol);np.savez(f,v=v,t=t)
    z=np.load(f);return z['v'],z['t']
def surf_(loops,pocket,tol):
    """flat triangles that follow the width field: points are added where it is furthest away"""
    lp=[np.asarray(l) for l in loops+pocket];pts=[];pl=np.concatenate(lp);lo,hi=pl.min(0),pl.max(0);gx,gy=np.meshgrid(np.arange(lo[0]+.1,hi[0],.22),np.arange(lo[1]+.1,hi[1],.22));C=np.stack([gx.ravel(),gy.ravel()],1);C=C[inpoly(C,lp)]
    for l in lp:   # not too near an edge
        for a,b in zip(l,np.roll(l,-1,0)):
            d=b-a;t=np.clip(((C-a)@d)/max(d@d,1e-9),0,1);C=C[np.linalg.norm(C-a-t[:,None]*d,axis=1)>.3]
    if tol<.2:   # the line where the flat side ends stays on the mesh, so the flat part shades flat
        for q in np.split(_h['c'],np.cumsum(_h['cn'])[:-1]):
            q=np.stack([_ho[0]+(q[:,0]+.5)/_hk,_ho[2]+(q[:,1]+.5)/_hk],1);q=q[dp(q,.05 if tol<.08 else .12,True)];r=[]
            for u,v in zip(q,np.roll(q,-1,0)):
                m=max(1,int(np.linalg.norm(v-u)/(2.5 if tol<.08 else 6)));r+=[u+(v-u)*i/m for i in range(m)]
            r=np.array(r);r=r[inpoly(r,lp)];ok=np.ones(len(r),bool)
            for l in lp:
                for a,b in zip(l,np.roll(l,-1,0)):
                    d=b-a;t=np.clip(((r-a)@d)/max(d@d,1e-9),0,1);ok&=np.linalg.norm(r-a-t[:,None]*d,axis=1)>.25
            pts+=[tuple(x) for x in r[ok]]
    hc=field(C)
    for it in range(9):
        V=[];E=[]
        for l in lp:n=len(V);V+=[Vector(p) for p in l];E+=[(n+i,n+(i+1)%len(l)) for i in range(len(l))]
        V+=[Vector(p) for p in pts];nv,_,nf,*_=delaunay_2d_cdt(V,E,[],0,1e-5);nv=np.array([tuple(v) for v in nv]);nf=np.array(nf);cen=nv[nf].mean(1);nf=nf[inpoly(cen,lp)]
        if it==8:break
        hv=field(nv);best=[]
        for t in nf:
            a,b,c=nv[t];d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(d)<.05:continue
            lo,hi=nv[t].min(0),nv[t].max(0);q=((C>=lo)&(C<=hi)).all(1);p=C[q]
            if not len(p):continue
            u=((p[:,0]-a[0])*(c[1]-a[1])-(p[:,1]-a[1])*(c[0]-a[0]))/d;v=((b[0]-a[0])*(p[:,1]-a[1])-(b[1]-a[1])*(p[:,0]-a[0]))/d;m=(u>0)&(v>0)&(u+v<1)
            if not m.any():continue
            e=np.abs(hv[t[0]]*(1-u-v)+hv[t[1]]*u+hv[t[2]]*v-hc[q])[m];i=e.argmax()
            if e[i]>tol:best.append(tuple(p[m][i]))
        if not best:break
        pts+=best
    return nv,nf
_s={}
def slab(k,name,prof,holes=(),pockets=(),opened=None,bev=.3,force=(),last=3):
    """Two faces that follow the width field, rounded edge, and the strip around. pockets=(side,outline,floor y,last level). opened=(x0,x1,half): the magazine passes there."""
    if not k.begin(name,last):return
    L=k.level;loops=[np.asarray(prof,float)]+[np.asarray(h,float) for h in holes]
    if area(loops[0])<0:loops[0]=loops[0][::-1]
    loops=[loops[0]]+[l[::-1] if area(l)>0 else l for l in loops[1:]]
    if L>=3:loops=loops[:1]+[l for l in loops[1:] if abs(area(l))>6]
    es=[];ins=[]
    for li,l in enumerate(loops):
        n=len(l);d=np.roll(l,-1,0)-l;ln=np.linalg.norm(d,axis=1);a=np.degrees(np.arctan2(d[:,1],d[:,0]));tn=np.abs((a-np.roll(a,1)+180)%360-180);u=np.concatenate([[0],np.cumsum(ln)])
        fx=[i for i in range(n) if any(np.hypot(*(l[i]-f))<.02 for f in force)];ix=dp(l,TOL[L],True)
        if li==0:ix=sorted(set(ix)|set(fx))
        cut=[0]
        for i in ix[1:]:
            if u[i]-u[cut[-1]]>16 and (tn[i]>28) and u[n]-u[i]>8:cut.append(i)
        cut=[0]+[i for i in cut[1:]] if L==0 else _s[name,li]
        if L==0:_s[name,li]=cut
        ix=sorted(set(ix)|set(cut));q=l[ix];m=len(ix);I=inset(q,bev) if L<2 else q
        o=np.stack([d[:,1],-d[:,0]],1)/ln[:,None];hI=field(inset(q,.35));hE=hI-(bev*.9 if L<2 else .1);es.append((q,hE));ins.append((I,field(I) if L<2 else hE))
        for j in range(m):
            jj=(j+1)%m;a0=ix[j];a1=ix[jj] if jj else n;p0,p1=q[j],q[jj];e0,e1=hE[j],hE[jj];sg=max(i for i in range(len(cut)) if cut[i]<=a0);ch=k.chart(f'rim{li}_{sg}',.8)
            f0=(p1-p0)/max(np.linalg.norm(p1-p0),1e-9);fn=np.array((f0[1],-f0[0]))
            def nr(i,p):   # smooth along gentle bends, sharp at corners
                b=(o[i%n]+o[i-1]) if tn[i%n]<40 else fn;b=b/np.linalg.norm(b);return np.array((b[0],0,b[1]))
            n0,n1=nr(a0,p0),nr(a1,p1);out=(fn[0],0,fn[1]);strips=[(-e0,-e1,e0,e1)]
            if opened and li==0 and p0[1]<3 and min(p0[0],p1[0])>opened[0]-.02 and max(p0[0],p1[0])<opened[1]+.02:strips=[(-e0,-e1,-opened[2],-opened[2]),(opened[2],opened[2],e0,e1)]
            for y0,y1,y2,y3 in strips:k.emit(ch,[((p0[0],y0,p0[1]),(u[a0],y0),n0),((p1[0],y1,p1[1]),(u[a1],y1),n1),((p1[0],y3,p1[1]),(u[a1],y3),n1),((p0[0],y2,p0[1]),(u[a0],y2),n0)],out)
            if L<2:
                G0,G1=grad(I[[j]])[0],grad(I[[jj]])[0]
                for s in(-1,1):
                    c0,c1=[np.array((-g[0],s,-g[1]))/math.sqrt(1+g@g) for g in(G0,G1)]
                    k.emit(k.chart('LR'[s>0]),[((p0[0],s*e0,p0[1]),p0,n0),((p1[0],s*e1,p1[1]),p1,n1),((I[jj][0],s*ins[-1][1][jj],I[jj][1]),I[jj],c1),((I[j][0],s*ins[-1][1][j],I[j][1]),I[j],c0)],np.array(out)+(0,s,0))
    eb=np.concatenate([i for i,_ in ins]);hb=np.concatenate([h for _,h in ins])
    for s in(-1,1):
        pk=[] if L>1 else [np.asarray(p[1],float) for p in pockets if p[0]==s and p[3]>=L];key=(name,L,bool(pk) and s)
        if key not in _s:_s[key]=surf([i for i,_ in ins],pk,FT[L])
        nv,nf=_s[key];h=field(nv)
        for i,p in enumerate(nv):   # the edge keeps the width of the rounded border
            d=np.abs(eb-p).sum(1);j=d.argmin()
            if d[j]<1e-4:h[i]=hb[j]
        g=grad(nv);N=np.stack([-g[:,0],np.full(len(nv),float(s)),-g[:,1]],1);N/=np.linalg.norm(N,axis=1)[:,None];ch=k.chart('LR'[s>0])
        for t in nf:
            p=[np.array((nv[i][0],s*h[i],nv[i][1])) for i in t];f=np.cross(p[1]-p[0],p[2]-p[0]);f=f/max(np.linalg.norm(f),1e-9);f=f*np.sign(f[1]*s)
            k.emit(ch,[(q,nv[i],N[i] if N[i]@f>.25 else f) for q,i in zip(p,t)],(0,s,0))
        for pi,(ps,pp,fl,pl) in enumerate(pockets):
            if ps!=s or pl<L or L>1:continue
            pp=np.asarray(pp,float);pp=pp if area(pp)>0 else pp[::-1];c=pp.mean(0);h=field(pp);w=k.chart(f'pw{pi}',.7);u=0;fc=k.chart(f'pf{pi}',.9)
            for i in range(len(pp)):
                j=(i+1)%len(pp);a,b=pp[i],pp[j];l=np.linalg.norm(b-a);nn=np.array((-(b-a)[1],0,(b-a)[0]))
                k.emit(w,[((a[0],s*h[i],a[1]),(u,0),None),((b[0],s*h[j],b[1]),(u+l,0),None),((b[0],s*fl,b[1]),(u+l,h[j]-fl),None),((a[0],s*fl,a[1]),(u,h[i]-fl),None)],nn);u+=l
            for t in tessellate_polygon([[Vector((*p,0)) for p in pp]]):k.emit(fc,[((pp[i][0],s*fl,pp[i][1]),pp[i],None) for i in t],(0,s,0))
def mir(h):return [(a,b) for a,b in h]+[(-a,b) for a,b in h[::-1]]
def rnd(x0,z0,x1,z1,r,n=3):return rect(x0,z0,x1,z1,r,n)

THUMB=[(-9.1,-1.5),(-9.6,-.6),(-9.7,.35),(-9.5,1.45),(-9.0,2.1),(-8.0,2.62),(-7.0,2.78)]
# hidden or barely seen faces take less of the sheet
WEIGHT={'spacer/cap0':.3,'mag/cap0':.35,'stubtop/a':.35,'stubtop/rim0':.3,'bitop/rim0':.35,'bitop/a':.4,'bitop/b':.4,'hinge/rim0':.6,'receiver/a':.4,'receiver/b':.4,'shroud/cap1':.3,'chamber/a':.3,'collar/a':.5,'luglow/rim0':.6,'mount0/a':.8,'mount0/b':.8,'mount1/a':.8,'mount1/b':.8,'stub/skin':.6,'saddle/skin':.8,'centre/skin':.8,'pad/skin':.85,'spacer/skin':.85,'hook/a':.85,'hook/b':.85,'hook/rim0':.7,'bsideL/a':.7,'bsideL/b':.7,'bsideR/a':.7,'bsideR/b':.7,'glassF/skin':.6,'glassR/cap1':.6,'cheek/rim0':.85}
STUB=True   # the skin folds over itself, so its outer side is told by hand
def build(k):
    k.cy=CY
    # ------------------------------------------------ butt
    k.zone='stock';k.mat='rubber'
    a=[90,78,66,54,42,28,10,-10,-28,-44,-56,-66,-78,-90];a+=[180-q for q in a[-2:0:-1]];n=len(a)
    b1=ring('spacer',(-28.1,CY,1.1),Y,Z,a);b0=ring('pad0',(-29.9,CY,1.1),Y,Z,a);b2=ring('pad',(-31.25,CY,1.1),Y,Z,a);b2=[(p[0],p[1],p[2]*1.025 if p[2]<-3 else p[2]) for p in b2]
    back=lambda z:float(np.interp(z,[-6.9,-6.2,-4,-2,1,3,6,8,8.8],[-32.5,-32.7,-32.6,-32,-31.5,-31.75,-32.55,-32.6,-32.4]))
    at=lambda r,x,s=1.:[(x,p[1]*s,1.1+(p[2]-1.1)*(1-(1-s)*.5)) for p in r]
    kp=[None,list(range(0,n+1,2)),[0,2,4,7,9,11,13,15,17,19,22,24,26],[0,4,9,13,17,22,26]]
    k.loft('spacer',[at(b1,-26.55,.96),at(b1,-26.75),at(b1,-29.4),at(b1,-29.55,.965)],caps=(1,0),keep=kp,levels=[3,1,1,3],sharp=60)
    k.loft('pad',[at(b0,-29.5,.965),at(b0,-29.7),[(back(p[2])+.55,p[1],p[2]) for p in b2],[(back(p[2])+.16,p[1]*.95,1.1+(p[2]-1.1)*.975) for p in b2],[(back(p[2]),p[1]*.8,1.1+(p[2]-1.1)*.91) for p in b2]],caps=(0,1),keep=kp,levels=[3,1,2,0,3],sharp=70)
    # ------------------------------------------------ rear stock
    k.mat='green'
    rear=[(-26.6,-2.75),(-16.1,-2.75),(-15.6,-2.95),(-11.6,-6.12),(-11.25,-6.3),(-10.85,-6.2),(-9.33,-2.7)]+THUMB+[(-7.0,7.4),(-26.6,7.4)]
    slab(k,'rear',rear,pockets=[(-1,rnd(-26.2,3.4,-24.3,6.7,.15,2),2.6,1),(1,rnd(-26.2,3.35,-23.25,6.6,.15,2),2.6,1),(-1,rnd(-21.5,4.55,-20.4,6.1,.5,3),2.7,0),(-1,rnd(-19.6,4.55,-18.3,6.1,.55,3),2.7,0)])
    k.plate('hook',curve([(-26.6,-2.6),(-26.6,-5.95),(-23.2,-5.95),(-22.9,-6.5),(-22.45,-6.8),(-21.9,-6.75),(-21.4,-6.2),(-21.0,-5.4),(-21.05,-4.85),(-21.25,-4.6),(-21.35,-3.6),(-21.2,-3.1),(-20.6,-2.75),(-20.6,-2.6)]),-1.5,1.6,c=.2)
    k.mat='steel'
    k.box('clampL',-26.1,-24.75,-3.05,-2.5,4.1,6.0,c=(.15,0),caps=(1,0),last=0);k.box('clampR',-26.1,-24.45,2.5,3.3,4.1,6.0,c=(0,.15),caps=(0,1),last=0)
    k.turn('button',[(2.9,1.0),(3.45,1.0),(3.55,.88)],(-20.1,0,5.2),Y,n=14,caps=(0,1),last=1,sharp=40)
    k.mat='alu'
    moon=lambda c:arc(c,7.45,.62,0,180,7,.52)
    k.plate('cheek',[(-26.6,7.3),(-26.6,8.6),(-25.65,9.4),(-13.4,9.4),(-11.85,7.95),(-11.85,7.3)]+[],-2.42,2.45,c=.22)
    for q,s in((-1,'L'),(1,'R')):
        for c in(-23.2,-14.0):k.plate(f'moon{s}{int(c)}',moon(c),*((-2.46,-2.4) if q<0 else (2.43,2.49)),c=0,caps=(q<0,q>0),last=0,share='moon')
    # ------------------------------------------------ folding hinge
    k.plate('hinge',mir([(1.6,2.8),(1.62,4.1),(1.47,4.3),(1.47,7.5)][:]),-7.05,-4.95,ax='x',c=0,caps=(0,0))
    k.plate('hingeL',rnd(-7.2,-4.5,-5.2,-1.2,.6,4),4.0,6.55,ax='z',c=.12);k.plate('hingeR',rnd(-7.2,1.2,-4.9,4.7,.6,4),4.0,6.55,ax='z',c=.12)
    # ------------------------------------------------ chassis with the grip
    k.zone='body';k.mat='green'
    front=[(-5.0,2.85),(-4.6,2.8),(-3.85,2.45),(-3.45,1.6),(-3.6,.6),(-4.1,-.35),(-4.9,-1.25),(-6.0,-2.05),(-7.0,-2.38),(-8.0,-2.2),(-9.1,-1.5),(-9.33,-2.7),(-10.72,-6.15),(-10.3,-6.85),(-9.2,-6.95),(-7.0,-8.05),(-5.0,-8.6),(-3.5,-8.8),(-2.0,-8.65),(-1.3,-8.25),(-1.0,-7.0),(-.6,-4.4),(-.05,-2.2),(.25,-1.15),(.6,-.78),(1.3,-.8),(2.5,-1.6),(3.3,-1.97),(7.7,-1.97),(8.4,-1.75),(9.0,-1.05),(9.4,-.42),(9.8,-.18),(10.9,-.05),(13.0,.2),(13.5,.5),(14.0,1.2),(14.65,1.75),(15.4,1.95),(16.15,1.8),(16.75,1.3),(17.15,.68),(17.5,.6),(21.2,.85),(22.0,.95),(29.6,3.35),(30.0,3.42),(49.8,3.42),(50.7,3.8),(51.05,4.7),(51.05,7.8),(50.7,8.6),(49.8,9.0),(11.5,8.9),(11.15,8.75),(11.0,8.4),(11.0,7.95),(10.8,7.8),(5.1,7.8),(4.75,7.95),(4.45,8.28),(4.0,8.36),(3.1,8.32),(1.9,7.95),(.7,7.52),(0.1,7.45),(-5.0,7.45)]
    trig=[(2.35,1.85),(1.95,1.7),(1.8,1.3),(1.85,.55),(2.15,0),(2.75,-.55),(3.35,-.92),(3.8,-1.0),(7.5,-1.0),(8.05,-.75),(8.5,-.2),(8.65,.3),(8.65,1.35),(8.5,1.7),(8.1,1.85)]
    pk=[(s,rnd(28.5,6.8,47.3,7.45,.3,3),2.92,1) for s in(-1,1)]+[(s,rnd(47.75,5.25,49.8,7.4,.35,3),1.75,1) for s in(-1,1)]
    slab(k,'chassis',curve(front),holes=[curve(trig)],pockets=pk,opened=(10.9,21.2,1.74),force=[(10.9,-.05),(21.2,.85)])
    k.mat='steel'
    k.plate('trigger',curve([(3.9,2.1),(3.72,1.4),(3.75,.75),(4.05,.05),(4.55,-.5),(5.05,-.8),(5.5,-.72),(5.65,-.45),(5.5,-.2),(5.05,.05),(4.72,.5),(4.65,1.05),(4.85,1.6),(5.3,2.1)]),-.62,.62,c=.16,last=2)
    k.zone='handguard'
    for s in(-1,1):k.turn('studL' if s<0 else 'studR',[(1.6,.5),(2.4,.5),(2.5,.4)],(49.05,0,6.65),(0,s,0),n=10,caps=(0,1),last=0,share='stud',capshare='stud')
    # ------------------------------------------------ receiver, rail
    k.zone='body';k.mat='alu'
    k.plate('receiver',mir([(2.6,7.5),(2.6,8.3),(2.36,8.6),(2.36,10.05),(1.25,11.0),(1.22,11.4)]),5.12,26.4,ax='x',c=(.05,.05))
    sh=lambda x,i:[(x,y,z) for y,z in mir([(2.3-i,7.2),(2.3-i,9.95-i*.4),(1.35-i*.6,10.65-i*.5)])]
    k.loft('shroud',[sh(1.38,.5),sh(1.55,.28),sh(2.0,0),sh(4.95,0)],caps=(1,1),levels=[3,0,1,3],sharp=24)
    pad=curve([(6.15,8.62),(6.3,8.36),(6.6,8.3),(7.6,8.0),(8.4,7.86),(9.7,7.86),(10.15,8.0),(10.4,8.4),(10.4,8.7),(10.15,9.1),(9.7,9.25),(8.4,9.22),(7.4,9.05),(6.5,8.92),(6.25,8.85)])
    for q,s in((-1,'L'),(1,'R')):k.plate('pad'+s,pad,*((-3.08,-2.2) if q<0 else (2.2,3.08)),c=(.25,0) if q<0 else (0,.25),caps=(q<0,q>0),last=2 if q<0 else 2)
    T=[(5.17,6.45),(6.85,7.8),(8.2,9.2),(11.3,11.65),(12.05,12.95),(13.35,14.25),(14.65,15.55),(15.95,16.85),(17.2,18.1),(18.5,19.35),(19.75,20.6),(22.6,23.45),(23.85,24.75),(25.1,26.9)]
    k.rail('rail',T,5.17,26.9,0,lambda x,s,h:(x,s,11.97+h),bottom=-.95)
    # ------------------------------------------------ scope mounts
    mt=curve([(2.0,10.95),(2.0,12.95),(1.75,13.25),(1.8,13.6),(2.3,14.25),(2.7,14.72),(4.0,14.78),(4.0,16.5),(2.6,16.58),(2.25,17.1),(1.6,17.8),(.8,18.2),(0,18.35),(-.8,18.2),(-1.6,17.8),(-2.25,17.1),(-2.6,16.58),(-4.0,16.5),(-4.0,14.78),(-2.7,14.72),(-2.3,14.25),(-1.8,13.6),(-1.75,13.25),(-2.0,12.95),(-2.0,10.95)],hi=48)
    for i,(x0,x1) in enumerate(((8.8,11.65),(20.05,22.95))):
        k.plate(f'mount{i}',mt,x0,x1,ax='x',c=.1);xc=(x0+x1)/2
        k.turn(f'mknob{i}',[(1.9,1.1),(2.9,1.1),(3.05,.95),(3.05,.42),(3.25,.38)],(xc,0,11.95),Y,n=14,caps=(0,1),last=1,share='mknob',capshare='mknob',sharp=40)
        k.turn(f'mscrew{i}',[(1.9,.62),(2.12,.62),(2.18,.52)],(xc,0,11.95),(0,-1,0),n=10,caps=(0,1),last=0,share='mscrew',capshare='mscrew',sharp=40)
    # ------------------------------------------------ scope
    k.zone='metal'
    k.turn('eyepiece',[(-2.45,1.95),(-3.7,2.38),(-3.82,2.5),(-3.72,2.64),(-2.6,2.9),(-2.3,2.88),(-1.8,2.8),(1.5,2.75),(3.7,2.42),(3.95,2.44),(4.1,2.68),(6.2,2.68),(6.32,2.58),(7.3,1.94)],(0,0,SZ),X,n=24,sharp=40,levels=[3,1,3,1,3,2,1,3,2,1,3,3,1,3])
    k.turn('tube',[(7.2,1.95),(24.5,1.95),(32.0,3.96),(35.55,3.97),(35.62,3.88),(35.85,3.88),(35.92,3.97),(37.5,3.97),(37.65,3.86),(37.65,3.2),(37.55,3.12),(35.05,3.1)],(0,0,SZ),X,n=24,sharp=40,levels=[3,3,3,1,1,1,1,2,3,3,1,3])
    k.mat='glass';k.turn('glassR',[(-2.1,1.97),(-2.42,1.97)],(0,0,SZ),X,n=24,caps=(0,1),last=2);k.mat='alu'
    k.mat='glass';k.turn('glassF',[(35.0,3.12),(35.1,3.1),(35.65,2.3),(36.02,1.2),(36.12,.4)],(0,0,SZ),X,n=24,caps=(0,1),levels=[3,2,1,2,3],sharp=80);k.mat='alu'
    k.turn('saddle',[(13.05,1.9),(13.2,2.25),(13.75,2.68),(17.95,2.68),(18.5,2.25),(18.65,1.9)],(0,0,SZ),X,n=20,last=3,levels=[3,0,2,2,0,3])
    for q,s in((-1,'L'),(1,'R')):k.turn('turret'+s,[(1.5,1.75),(2.75,1.8),(2.8,2.1),(2.9,2.2),(5.15,2.2),(5.33,2.05),(5.35,1.0),(5.12,.85)],(15.85,0,SZ),(0,q,0),n=24,caps=(0,1),last=3,share='turret',capshare='turret',sharp=40,levels=[3,1,2,2,3,2,1,3])
    k.turn('turretT',[(1.5,2.0),(3.2,2.0),(3.28,2.15),(3.38,2.25),(4.3,2.25),(4.38,2.12),(4.4,1.95),(4.95,1.95),(5.07,1.83),(5.07,.85),(4.72,.78)],(15.85,0,SZ),Z,n=24,caps=(0,1),last=3,sharp=40,levels=[3,1,2,2,2,1,1,3,2,1,3])
    # ------------------------------------------------ barrel
    k.mat='steel'
    dome=lambda w,t:mir([(w,8.6),(w,9.35),(w*.93,9.9),(w*.72,t-.3),(w*.4,t-.04)])
    k.plate('collar',dome(2.25,11.1),26.75,29.5,ax='x',c=.12,caps=(1,1))
    k.plate('chamber',dome(2.0,10.72),26.3,33.1,ax='x',c=(0,.12),caps=(0,1))
    k.plate('luglow',curve([(27.8,10.9),(28.05,11.3),(28.15,11.75),(28.5,11.95),(29.1,11.95),(29.45,11.75),(29.55,11.3),(29.6,10.6),(27.8,10.6)]),-.42,.42,c=.12,last=2)
    k.turn('barrel',[(32.9,1.5),(77.4,1.47)],(0,0,BZ),X,n=20,sharp=40)
    k.plate('muzzleclamp',mir([(.75,6.4),(1.1,7.0),(2.2,8.3),(2.2,10.25),(1.0,11.62)]),77.2,80.1,ax='x',c=.1,last=3)
    ci=lambda r,m,s=0:[(r*math.cos(t),BZ+r*math.sin(t)) for t in np.radians(np.arange(m)*360/m+s)];bo=[ci(.85,10)]
    k.plate('brakeA',ci(2.05,20),80.05,81.25,ax='x',c=(0,.05),holes=bo,caps=(0,1),share='brake')
    k.plate('brakeB',ci(1.98,20),82.4,83.0,ax='x',c=.04,holes=bo,share='brake',last=2)
    k.plate('brakeC',ci(1.9,20),84.25,85.2,ax='x',c=(.04,.1),holes=bo)
    sg=[(1.95*math.sin(t),BZ+1.95*math.cos(t)) for t in np.radians(np.linspace(-54,54,7))]
    for w,(x0,x1) in enumerate(((81.2,82.45),(82.95,84.3))):
        for q,s in((1,'t'),(-1,'b')):
            for g,o in((0,'l'),(1,'r')):
                p=[(1.95*math.sin(t),BZ+q*1.95*math.cos(t)) for t in np.radians((8,24,40,56))]+[(.95,BZ+q*1.06),(.27,BZ+q*1.06)]
                k.plate(f'brk{w}{s}{o}',[(-y,z) if g else (y,z) for y,z in p],x0,x1,ax='x',c=0,caps=(0,0),last=2,share='brk')
    k.plate('brakebore',ci(.86,10),80.4,80.45,ax='x',c=0,caps=(0,1),last=2)
    # ------------------------------------------------ bipod
    k.zone='handguard';k.mat='alu'
    k.box('bitop',40.6,50.0,-2.9,2.9,2.75,3.5,c=.08,last=3)
    for q,s in((-1,'L'),(1,'R')):
        k.mat='steel'
        k.turn('sleeve'+s,[(43.3,.75),(43.4,.9),(53.55,.9),(53.7,.75)],(0,q*3.6,2.7),X,n=12,caps=(1,1),levels=[3,1,1,3],sharp=40)
        k.mat='alu'
        a,b=(-3.0,-2.4) if q<0 else (2.4,3.0)
        k.plate('bside'+s,curve([(42.3,3.0),(42.3,1.9),(42.9,1.3),(44.0,.1),(44.2,-.5),(44.3,-1.7),(44.7,-1.98),(47.7,-1.98),(48.15,-1.7),(48.2,-.5),(48.45,.4),(49.4,1.8),(49.4,3.0)]),a,b,c=.08)
        k.box('bclamp'+s,44.7,46.1,*((-4.62,-2.6) if q<0 else (2.6,4.62)),1.7,3.75,c=.12,last=2)
        k.turn('bpin'+s,[(3.0,.42),(4.38,.42),(4.47,.32)],(43.95,0,2.7),(0,q,0),n=8,caps=(0,1),last=0,share='bpin',capshare='bpin')
        st=np.array([(53.3,3.6,2.65),(54.4,3.5,2.55),(55.15,2.65,1.7),(56.3,1.05,.9),(57.5,.35,.8)]);d=np.gradient(st[:,:2],axis=0);d/=np.linalg.norm(d,axis=1)[:,None];d[0]=(1,0)
        k.loft('strap'+s,[[(x-u[1]*f,q*(y+u[0]*f),z+g) for f,g in((-.24,-.5),(.24,-.5),(.24,.5),(-.24,.5))] for (x,y,z),u in zip(st,d)],caps=(0,1),last=2,sharp=40)
    k.mat='steel'
    k.turn('roller',[(-2.45,.72),(2.45,.72)],(46.45,0,-1.25),Y,n=12,last=2)
    k.turn('centre',[(42.0,.9),(42.1,1.15),(47.0,1.15),(47.1,.87),(57.4,.87),(57.42,1.18),(57.55,1.3),(59.8,1.3),(59.9,1.15),(59.92,.85),(61.6,.85),(62.45,1.25),(62.6,1.4),(64.15,1.4),(64.2,1.9),(64.35,2.05),(65.25,2.05),(65.4,1.9)],(0,.03,.8),X,n=14,caps=(1,1),levels=[3,1,2,2,2,1,2,2,1,2,3,1,2,2,3,2,2,3],sharp=40)
    k.plate('fin',[(57.6,1.6),(59.7,1.6),(59.7,2.35),(59.4,2.7),(57.9,2.7),(57.6,2.4)],-.35,.42,c=.08,last=1)
    k.turn('foot',[(53.6,.55),(58.65,.55),(58.68,1.0),(58.8,1.15),(59.3,1.15),(59.4,1.0),(59.42,.75),(61.65,.75),(61.7,1.75),(61.85,1.9),(62.85,1.9),(63.0,1.75)],(0,0,0),X,n=14,caps=(1,1),levels=[3,2,1,2,2,1,2,2,2,2,2,2],last=2,sharp=40)
    # the foot is loose in the HD: the rod goes from the right sleeve down to it
    nm=k.names.index('foot') if 'foot' in k.names else -1
    for i,f in enumerate(k.faces):
        if f[0]==nm:
            def mv(c):
                x,y,z=c[0];t=min(max((x-53.6)/(58.65-53.6),0),1);return ((x,y-3.6-.17*t,z+2.7-1.35*t),c[1],c[2])
            k.faces[i]=(f[0],f[1],tuple(mv(c) for c in f[2]),f[3],f[4])
    # ------------------------------------------------ magazine: the stub stays in the weapon, as today
    k.zone='mag';k.mat='alu'
    def sec(zf,hw=1.72,x0=10.9,x1=21.2,g1=.28,g2=.26,r=.22):
        h=[(x0,hw-r-.1),(x0+.06,hw-r),(x0+r+.04,hw),(12.62,hw),(12.85,hw-g1),(13.25,hw-g1),(13.5,hw),(17.7,hw),(17.95,hw-g2),(18.45,hw-g2),(18.72,hw),(x1-r-.04,hw),(x1-.06,hw-r),(x1,hw-r-.1)]
        return [(x,-y,zf(x)) for x,y in h]+[(x,y,zf(x)) for x,y in h[::-1]]
    kp=[None,[0,2,3,4,5,6,7,8,9,10,11,13,14,16,17,18,19,20,21,22,23,24,25,27,28],[0,2,11,13,14,16,25,27,28],[0,1,12,13,14,15,26,27,28]]
    z=lambda d:(lambda x:CUT(x)+d)
    k.loft('stub',[sec(lambda x:2.6),sec(z(0)),sec(z(0),1.57,11.05,21.05),sec(lambda x:3.0,1.57,11.05,21.05)],caps=(0,0),keep=kp,sharp=33,inward=STUB)
    k.plate('stubtop',rect(11.0,-1.6,21.1,1.6),3.0,3.05,ax='z',c=0,caps=(1,0),last=2)
    k.obj='mag'
    zb=lambda x:-3.95+.13*(x-11);zl=lambda x:zb(x)+.85
    k.loft('mag',[sec(z(2.0),1.6,11.02,21.08),sec(z(0)),sec(z(-1.55)),sec(z(-1.85),g2=.0),sec(lambda x:zl(x)+.25,g2=0),sec(lambda x:zl(x),1.9,10.86,21.32,g1=.06,g2=0),sec(lambda x:zb(x)+.12,1.9,10.86,21.32,g1=0,g2=0),sec(zb,1.78,10.98,21.2,g1=0,g2=0)],caps=(1,1),keep=kp,levels=[3,3,1,0,3,2,3,2],sharp=33)
    # ------------------------------------------------ side lever: same piece, same measures
    k.obj='bolt';k.zone='metal';k.mat='steel';D=-CY
    k.turn('bolt',[(.2,.77),(.38,.95),(13.2,.95)],(0,D,9.1),X,n=20,caps=(1,1),sharp=40)
    A=np.array((8.2,D,9.1));B=np.array((7.48,-6.52+D,6.52));u=B-A;l=np.linalg.norm(u)
    k.turn('handle',[(.5,.55),(l-.75,.42)],A,u,n=12)
    k.turn('ball',[(l+math.cos(t)*-1,max(math.sin(t),.12)) for t in np.radians((22,45,68,90,112,136,160,176))],A,u,n=16,caps=(0,1),sharp=80,levels=[3,1,2,3,1,2,3,3]);k.obj='body'
    if not k.fixed:
        for n,v in WEIGHT.items():
            if n in k.charts:k.charts[n]['w']*=v
            else:print('no chart',n)
