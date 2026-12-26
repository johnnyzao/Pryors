"""R880: only what belongs to this weapon. Sizes in cm read on the approved HD (HD/R880.blend).
The moving part is the fore-end ('fore'): behind it the barrel, the tube and the action bars are whole."""
import os,sys,math,numpy as np
H=os.path.dirname(os.path.abspath(__file__))
from kit import *
from probe import Probe
ASSETS={'':['body','fore'],'_Fixed':['body'],'_Piece':['fore']}
ANCHORS=dict(body=(.45,.45),handguard=(.8,.8),stock=(.2,.85),grip=(.1,.3),mag=(.9,.3),metal=(.5,.05))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
BA,TA=3.43,-.37                          # height of the barrel axis and of the tube axis
_p=None;_r={}
def ring(key,T,B,ang,far=False):
    """section of the HD on the plane that crosses the weapon through the line T-B (x,z)"""
    global _p
    if key not in _r:
        if _p is None:_p=Probe(H+'/src/SM_R880_Body.npz')
        T,B=np.array((T[0],0,T[1]),float),np.array((B[0],0,B[1]),float);ev=(T-B)/np.linalg.norm(T-B)
        r=np.array(_p.ring((T+B)/2,Y,ev,ang,far=far));_r[key]=r
    return _r[key]
def sm(a,b,x):t=min(max((x-a)/(b-a),0),1);return t*t*(3-2*t)
def sym(h):return h+[(-y,z) for y,z in h[::-1] if abs(y)>1e-6]
def ins(sec,s,c=(0,1.8)):return [(c[0]+(y-c[0])*s,c[1]+(z-c[1])*s) for y,z in sec]
at=lambda x,sec:[(x,y,z) for y,z in sec]
A=[90,80,72,66,58,45,25,0,-25,-45,-57,-63,-69,-78,-90];A+=[180-t for t in A[-2:0:-1]]     # 28 points
K1,K2,K3=[0,2,3,5,7,9,11,12,14,16,17,19,21,23,25,26,28],[0,3,5,7,9,12,14,16,19,21,23,25,28],[0,3,7,12,14,16,21,25,28]

def build(k):
    # ------------------------------------------------ stock: one skin from the receiver to the pad, the lines follow the grip
    k.zone='stock';k.mat='wood'
    L_=[((1.42,4.1),(2.75,-2.5),3),((.5,3.6),(1.5,-2.82),0),((-.6,2.95),(.3,-3.0),1),((-1.7,2.25),(-.7,-3.3),0),((-2.7,1.6),(-1.6,-3.85),2),((-3.6,1.1),(-2.3,-4.4),1),((-4.3,.92),(-2.85,-5.2),0),((-4.9,.88),(-3.2,-6.05),1),
        ((-5.4,.92),(-3.45,-7.0),0),((-5.9,1.08),(-3.62,-7.8),0),((-6.2,1.25),(-3.74,-8.22),3),((-6.7,1.65),(-4.7,-8.23),0),((-7.1,1.93),(-6.1,-7.95),2),((-7.6,2.0),(-7.3,-7.63),1),((-8.2,1.97),(-8.1,-7.33),0),((-8.9,1.93),(-8.8,-6.85),3),((-9.8,1.87),(-9.7,-6.95),1),((-11.5,1.74),(-11.4,-7.6),0),((-14.5,1.48),(-14.4,-8.8),1),((-18,1.3),(-17.9,-10.22),0),((-21.5,1.02),(-21.2,-11.85),1),((-24.1,.7),(-23.5,-12.85),3)]
    R=[ring(('s',i),t,b,A) for i,(t,b,_) in enumerate(L_)]
    # the first line lies on the guard on the HD: it takes the shape of the second one
    def own(i):t,b=[np.array((q[0],0,q[1]),float) for q in L_[i][:2]];return t,b
    (t0,b0),(t1,b1)=own(0),own(1);R[0]=np.array([b0+(t0-b0)*((p-b1)@(t1-b1)/((t1-b1)@(t1-b1)))+np.array((0,p[1]*1.02,0)) for p in R[1]])
    for i in range(12,18):   # the thumb rest of the HD is lumpy
        r=R[i];q=(np.roll(r,1,0)+np.roll(r,-1,0))/4+r/2;w=(R[i-1]+R[i+1])/4+r/2;j=[*range(1,8),*range(21,28)];R[i]=r.copy();R[i][j]=(q[j]+w[j])/2+np.array((1,0,0))*(r[j]-(q[j]+w[j])/2)
    for i,w in((9,2.3),(10,2.42),(11,2.42),(12,2.4),(13,2.34),(14,2.28)):   # the end of the grip: flat, with a clean edge all around
        t,b=[np.array((q[0],0,q[1]),float) for q in L_[i][:2]];u=(t-b)/np.linalg.norm(t-b);R[i]=R[i].copy()
        for j,(y,h) in enumerate(((w+.02,.42),(w,.09),(w-.09,0),(w*.55,0),(0,0))):
            for q,sg in((10+j,1),(18-j,-1)):R[i][q]=b+u*h+np.array((0,sg*y,0))
    c=R[0].mean(0);R=[c+(R[0]-c)*.96+np.array((.45,0,0))]+R          # goes into the receiver, no gap
    k.loft('stock',R,caps=(0,0),levels=[3]+[l for *_,l in L_],keep=[None,K1,K2,K3],sharp=75)
    k.mat='rubber'
    f0,f1=((-24.55,.66),(-23.95,-13.35)),((-24.32,.6),(-23.7,-13.1))
    P=[ring('p3',*f0,A,True)]
    def scale(r,s,dx=0):c=(r.max(0)+r.min(0))/2;c=np.array((0,0,c[2]));q=r*(0,1,1)-c;return q*(1,s,1-(1-s)*.35)+c+r*(1,0,0)+(dx,0,0)
    p1=ring('p1',(-26.55,.62),(-26.55,-13.97),A,True);p2=ring('p2',(-25.6,.7),(-25.4,-13.85),A,True)
    pad=[scale(p1,.90)*(0,1,1)+(-27,0,0),scale(p1,.975)*(0,1,1)+(-26.86,0,0),p1,p2,P[0],scale(P[0],.965,.06)]
    zz=p2[:,2];n=len(A)
    def gr(z,side):
        i=list(range(0,15)) if side>0 else list(range(n,13,-1));v=np.array([zz[j%n] for j in i]);o=np.argsort(v);return float(np.interp(z,v[o],np.array(i,float)[o]))
    # position between the pad rings: x of each ring at height z
    def gx(x,z):
        q=[-27,-26.86,-26.55,-25.6+.2*(.7-z)/14.5,-24.55+.6*(.66-z)/14.0];return float(np.interp(x,q,range(5)))
    H_=[]
    for sd in(-1,1):
        for i in range(9):
            z0=-2.36-i*.965;x1=-24.98+i*.055;x0=-26.05-i*.012;t=.30;w=.15      # the slots lean like on the HD
            cap=[(x0+.02,-w*.6),(x0+.14,-w),(x1-.14,-w),(x1,-w*.45),(x1,w*.45),(x1-.14,w),(x0+.14,w),(x0+.02,w*.6)]
            H_.append(dict(pts=[(gx(a,z0+b+t*(a-(x0+x1)/2)),gr(z0+b+t*(a-(x0+x1)/2),sd)) for a,b in cap],to=lambda p,m,s=sd:np.array((p[0],p[1]-s*.55,p[2])),floor=True,key='slot',last=0))
    k.loft('pad',pad,caps=(1,1),levels=[3,1,2,0,3,0],keep=[None,K1,K2,K3],sharp=60,holes=H_)
    k.loft('spacer',[scale(ring('p4',*f1,A),.965,-.3),scale(ring('p4',*f1,A),.965,.35)],last=3,keep=[None,K1,K2,K3])
    k.mat='steel'
    k.plate('swivel',arc(-19.82,-11.62,.8,-90,270,15)[:-1],-.3,.3,c=.1,holes=[arc(-19.82,-11.68,.36,-90,270,11)[:-1]],last=2)
    # ------------------------------------------------ receiver
    k.zone='body';k.mat='blued'
    def dome(x0,lean,zt,zs):
        s=[(1.6,-2.35),(2.05,-2.3),(2.5,-1.9),(2.7,-1.2),(2.72,.9),(2.72,zs),(2.55,zt-1.32),(2.2,zt-.9),(1.72,zt-.45),(1.0,zt-.1),(0,zt)]
        return [(x0+lean*(zt-z),y,z) for y,z in sym(s)]
    dk=[None,[0,2,3,5,7,9,10,11,13,15,17,18,20,21],[0,2,3,5,7,10,13,15,17,18,21],[0,2,5,8,10,12,15,18,21]]
    k.loft('tang',[dome(1.36,.21,4.12,2.15),dome(1.5,.2,4.2,2.25),dome(2.6,.12,4.66,2.65),dome(3.8,.06,5.02,3.1),dome(5.2,0,5.24,3.5)],caps=(1,0),levels=[3,0,1,2,3],keep=dk,sharp=60)
    half=[(1.75,-1.5),(1.8,-1.95),(2.46,-1.95),(2.72,-1.2),(2.73,1.2),(2.73,3.1),(2.66,3.9),(2.46,4.5),(2.1,5.05),(1.55,5.47),(.8,5.65)]
    rs=sym(half);zi=[z for _,z in half]
    gz=lambda z:float(np.interp(z,zi[3:],range(3,11)))
    XR=[5.03,5.1,23.64,23.8];gxr=lambda x:1+(x-5.1)/(23.64-5.1)
    port=rect(12.65,1.65,21.88,4.72,.95,5)
    k.loft('receiver',[at(5.03,ins(rs,.975)),at(5.1,rs),at(23.64,rs),at(23.8,ins(rs,.95))],caps=(1,1),levels=[1,3,3,1],sharp=50,
        keep=[None,None,[0,1,2,3,5,6,8,10,11,13,15,16,18,19,20,21,22],[0,2,3,5,8,10,11,13,16,18,19,22]],holes=[dict(pts=[(gxr(x),gz(z)) for x,z in port],to=lambda p,m:np.array((p[0],.9,p[2])),floor=True,key='port',thin=2)])
    under=lambda zb:[(-2.44,-1.3),(-2.44,-1.85),(-2.05,zb+.02),(-1.6,zb-.03),(1.6,zb-.03),(2.05,zb+.02),(2.44,-1.85),(2.44,-1.3)]
    k.plate('floor',under(-2.3),4.9,14.3,ax='x',c=(0,.06),caps=(0,1))
    k.plate('lug',[(-2.45,-1.3),(-2.45,-2.3),(-1.95,-2.82),(1.95,-2.82),(2.45,-2.3),(2.45,-1.3)],21.45,23.74,ax='x',c=(.12,.14))
    k.plate('lifter',[(14.45,-1.45),(14.45,-1.62),(20.35,-2.28),(20.35,-1.45)],-1.5,1.5,c=.07,last=2)
    side=curve([(3.3,-1.05),(3.42,-1.5),(3.9,-1.68),(4.5,-1.6),(5.3,-1.42),(6.4,-1.2),(8.2,-1.34),(9.15,-1.4),(9.7,-1.15),(9.97,-.6),(9.97,3.05),(9.7,3.6),(9.15,3.86),(6.15,3.86),(5.45,3.55),(4.95,3.05),(4.62,2.2),(4.47,.9),(4.3,-.05),(3.7,-.55)])
    for sd,nm in((-1,'L'),(1,'R')):
        def boss(name,prof,y0,y1,c=.08,**kw):
            a,b=(-y1,-y0) if sd<0 else (y0,y1);k.plate(name+nm,prof,a,b,c=(c,0) if sd<0 else (0,c),caps=(1,0) if sd<0 else (0,1),**kw)
        k.mat='blued';boss('side',side,2.55,2.88,.07,last=2)
        k.mat='steel'
        for i,(cx,cz,r) in enumerate(((5.74,2.65,.6),(3.84,-1.08,.6),(9.24,-.55,.52))):boss(f'pin{i}',arc(cx,cz,r,0,337.5,16),2.62,3.17,.1,last=2 if i<2 else 1,share=f'pin{i}')
    # bolt seen through the port
    k.mat='steel';t=np.radians(np.linspace(-62,62,9))
    k.loft('bolt',[[(x,1.8*math.cos(a),3.12+1.8*math.sin(a)) for a in t] for x in(12.6,20.95)],closed=False,last=1,strength=2)
    k.box('boltface',20.9,20.96,.9,1.8,1.7,4.6,ax='x',c=0,caps=(0,1),last=0)
    k.plate('extractor',[(19.9,3.42),(20.2,3.72),(21.86,3.72),(21.86,3.02),(20.7,3.02),(20.05,3.2)],1.55,1.9,c=(0,.05),caps=(0,1),last=0)
    # ------------------------------------------------ rail: two rows of blocks on a long base
    k.mat='alu';top=6.67 if k.level==3 else 6.37
    wg=1.32 if k.level==3 else 1.5
    rl=[(-1.45,5.35),(-1.5,5.6),(-1.8,6.06),(-wg,top),(wg,top),(1.8,6.06),(1.5,5.6),(1.45,5.35)]
    k.loft('rail',[at(6.45,rl),at(23.28,rl)],caps=(1,1),sharp=30)
    for i,(a,b) in enumerate([(6.5+1.322*i,7.34+1.322*i) for i in range(12)]):
        for q,nm in((-1,'L'),(1,'R')):
            y=(.24,1.42);y0,y1=(-y[1],-y[0]) if q<0 else y
            k.box(f'tooth{i}{nm}',a,b,y0,y1,6.3,6.67,ax='z',c=(0,.06),caps=(0,1),last=2,share='tooth')
    k.box('railend',22.36,23.28,-1.42,1.42,6.3,6.62,ax='z',c=(0,.06),caps=(0,1),last=1)
    # ------------------------------------------------ trigger and guard
    k.mat='alu'
    out=[(2.62,-1.9),(2.6,-2.45),(2.66,-3.2),(2.62,-4.2),(2.82,-5.0),(3.3,-5.68),(4.05,-6.17),(5.0,-6.42),(6.0,-6.42),(7.0,-6.2),(8.0,-5.75),(9.0,-5.08),(9.9,-4.32),(10.5,-3.68),(11.25,-3.08),(12.2,-2.6),(13.4,-2.28),(13.4,-1.9)]
    hol=[(4.35,-2.36),(3.75,-2.95),(3.4,-3.6),(3.27,-4.35),(3.48,-4.98),(4.0,-5.48),(4.75,-5.76),(5.6,-5.8),(6.5,-5.64),(7.45,-5.28),(8.2,-4.75),(8.7,-4.05),(8.87,-3.45),(8.72,-3.02),(8.2,-2.74),(7.4,-2.56),(6.3,-2.36)]
    k.plate('guard',curve(out),-1.06,1.06,c=.14,holes=[curve(hol)],rim=.9)
    if k.level==3:pass
    k.mat='steel'
    k.plate('trigger',curve([(4.55,-2.2),(4.52,-3.1),(4.41,-3.7),(4.46,-4.3),(4.75,-4.85),(5.13,-5.2),(5.42,-5.22),(5.53,-5.02),(5.2,-4.66),(4.95,-4.2),(4.9,-3.6),(5.1,-3.1),(5.6,-2.7),(6.1,-2.2)]),-.42,.42,c=.12,last=2)
    # ------------------------------------------------ barrel, tube and clamp: whole behind the fore-end
    k.zone='metal'
    k.turn('ring',[(23.7,1.97),(25.36,1.97),(25.5,1.86),(25.52,1.6)],(0,0,BA),X,n=24,sharp=45,last=2)
    k.turn('barrel',[(23.7,1.73),(32.0,1.70),(36.0,1.52),(59.6,1.50),(62.0,1.57),(69.86,1.57),(70.0,1.45),(70.0,.84),(69.93,.78),(66.1,.78)],(0,0,BA),X,n=24,sharp=40,levels=[3,2,2,2,2,1,3,3,0,3])
    disc=lambda z,r:[(r*math.cos(a),z+r*math.sin(a)) for a in np.radians(np.arange(0,360,30))]
    k.plate('boreend',disc(BA,.8),66.0,66.12,ax='x',c=0,caps=(0,1));k.plate('capend',disc(TA,.58),63.6,63.72,ax='x',c=0,caps=(0,1))
    k.turn('tube',[(23.7,1.52),(62.0,1.52)],(0,0,TA),X,n=24)
    k.plate('bars',[(23.7,1.8),(23.7,.76),(26,.72),(28,.55),(29.6,.38),(30.6,.05),(31.6,-.2),(32.62,-.34),(32.62,1.8)],-1.88,1.88,c=.08,last=3)
    k.turn('cap',[(61.9,1.7),(63.28,1.7),(63.34,1.6),(63.5,1.6),(63.56,1.67),(64.15,1.4),(64.6,1.3),(64.72,1.18),(64.72,.56),(63.7,.56)],(0,0,TA),X,n=20,sharp=40,levels=[3,1,0,0,2,2,1,3,3,3])
    k.plate('clamp',arc(0,BA,1.82,-32,212,15)+arc(0,-.42,1.9,144.7,395.3,15),59.62,61.98,ax='x',c=.1)
    k.turn('screwR',[(1.4,.52),(1.62,.52),(1.7,.42)],(60.82,0,1.58),(0,1,0),n=12,caps=(0,1),last=1,share='cscrew',capshare='cscrew',sharp=50)
    k.turn('screwL',[(1.4,.52),(1.62,.52),(1.7,.42)],(60.82,0,1.58),(0,-1,0),n=12,caps=(0,1),last=1,share='cscrew',capshare='cscrew',sharp=50)
    k.plate('stud',rect(59.72,-3.4,61.78,-1.9,.22,3),-.67,.67,c=.12,last=2)
    k.plate('sight',curve([(66.1,4.75),(66.12,4.96),(66.65,5.28),(67.02,5.8),(67.2,6.4),(67.26,6.93),(67.42,7.02),(67.85,6.86),(68.35,6.35),(68.75,5.65),(69.03,4.96),(69.03,4.75)]),-.33,.33,c=.07,warp=lambda p:(p[0],p[1]*(1.18-.2*(p[2]-4.9)/2.1),p[2]))
    k.mat='alu';k.turn('collar',[(50.36,1.45),(50.36,2.14),(50.48,2.27),(50.98,2.27),(51.1,2.14),(52.58,2.14),(52.7,2.02),(52.7,1.45)],(0,0,TA),X,n=24,sharp=40,levels=[2,3,0,2,2,3,1,2])
    # ------------------------------------------------ fore-end: wood, slides back 6.6 cm
    k.obj='fore';k.zone='handguard';k.mat='wood'
    lo=[(3.5,-.2),(3.46,-.8),(3.3,-1.4),(2.98,-2.05),(2.45,-2.65),(1.7,-3.12),(.85,-3.35),(0,-3.4)]
    E_=[(1.33,3.02),(2.3,3.02),(2.62,2.65),(2.85,2.22),(3.05,1.82),(3.2,1.4),(3.34,.95),(3.45,.45)]+lo
    S_=[(1.33,3.02),(2.3,3.02),(2.45,2.65),(2.42,2.25),(2.2,1.84),(2.25,1.4),(2.66,.98),(3.24,.48)]+lo
    def fsec(x,g=0.,s=1.,flat=0.):
        r=[]
        for (a,z),(b,_) in zip(E_,S_):
            d=1.32-math.hypot(max(0,35.25-x),z-1.62);w=sm(-.12,.42,d) if x<35.25 else 1.;w*=1-flat
            y=a+(b-a)*w
            if g:q=g*sm(.75,.3,z);v=np.array((y,z+.2));l=np.linalg.norm(v);y,zz_=v*(1-q/l);z=zz_-.2
            r.append((y*s,.1+(z-.1)*s if s!=1 and z<2.9 else z-(1-s)*2))
        r=[(-y,z) for y,z in r[::-1][:0]]+r
        return [(x,y,z) for y,z in r]+[(x,-y,z) for y,z in r[::-1] if y>1e-6]
    F=[(fsec(32.5,s=.955),2),(fsec(32.68),3),(fsec(33.8),1),(fsec(34.15),0),(fsec(34.55),1),(fsec(35.25),2)]
    for c in(37.03,38.2,39.42,40.6,41.8,42.95,44.13,45.3,46.47):F+=[(fsec(c-.3),1),(fsec(c-.1,.32),0),(fsec(c+.1,.32),1),(fsec(c+.3),1 if c<46.4 else 2)]
    F+=[(fsec(49.0),1),(fsec(49.9,flat=.15),0),(fsec(50.2,s=.985,flat=.2),3),(fsec(50.4,s=.94,flat=.2),2)]
    N=len(F[0][0]);m1=[0,1,2,4,5,7,8,10,12,13,15];mir=lambda q:sorted(set(q)|{N-i for i in q if i})
    k.loft('fore',[a for a,_ in F],caps=(1,1),levels=[b for _,b in F],keep=[None,mir([0,1,2,4,5,7,9,11,13,15]),mir([0,1,4,7,10,13,15]),mir([0,1,4,8,12,15])],sharp=62)
    k.obj='body'
