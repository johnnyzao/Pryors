"""MX7: only what belongs to this weapon. Sizes in cm read on the approved HD (HD/MX7.blend)."""
import os,sys,math,numpy as np
from kit import *
ANCHORS=dict(body=(.45,.3),handguard=(.8,.8),stock=(.1,.85),grip=(.1,.35),mag=(.95,.25),metal=(.5,1.))
CUT=-6.67                                # height of the magazine cut, same as the game
X,Y,Z=(1,0,0),(0,1,0),(0,0,1);A=6.5      # A = height of the barrel axis
ip=lambda v,a,b:float(np.interp(v,a,b))
mir=lambda h:[(-a,b) for a,b in h]+[(a,b) for a,b in h[::-1]]      # half outline from the top middle down, both sides

def build(k):
    def sides(name,prof,y0,y1,c=.08,ch=None,inner=None,**kw):
        """the same plate on both sides, lying on the body: only the outer face and its rim"""
        for q,n in((-1,'L'),(1,'R')):
            a,b=(-y1,-y0) if q<0 else (y0,y1);k.plate(name+n,prof,a,b,c=(c,0) if q<0 else (0,c),caps=(1,0) if q<0 else (0,1),**kw)
    def knobs(name,prof,x,z,n,share=None,**kw):
        for q,s in((-1,'L'),(1,'R')):k.turn(name+s,prof,(x,0,z),(0,q,0),n=n,caps=(0,1),share=share,capshare=share,**kw)
    # ------------------------------------------------ stock, pushed in
    k.zone='stock';k.mat='rubber'
    zz=[8.86,8.81,8.68,8.46,8.14,7.6,6.9,6.0,4.5,2.5,0.,-1.6,-3.3,-3.95,-4.4,-4.68,-4.77];yy=[.8,1.08,1.32,1.53,1.74,2.06,2.42,2.5,2.33,2.03,1.86,1.84,1.9,1.83,1.62,1.28,.85]
    back=lambda z:ip(z,[-4.8,-3,0,3,5,7,9],[-17.8,-17.93,-18.04,-18.22,-18.34,-18.42,-18.42]);front=lambda z:ip(z,[-4,0,3,5,8.8],[-16.72,-16.85,-17.0,-17.14,-17.2])
    def pad(t,d,s):return [(back(z)*(1-t)+front(z)*t+d,y*(1-s/2.4),2.05+(z-2.05)*(1-s/6.8)) for y,z in mir(list(zip(yy,zz)))]
    H_=lambda q:sorted({a for i in q for a in(i,33-i)}|{34});kp=[None,H_([0,2,4,5,6,7,8,9,10,12,14,16]),H_([0,3,6,7,9,10,12,14,16]),H_([0,6,10,16])]
    k.loft('pad',[pad(0,0,.34),pad(0,.10,.10),pad(0,.34,0),pad(1,-.16,0),pad(1,0,.12)],caps=(1,1),sharp=60,levels=[3,0,1,1,3],keep=kp)
    k.mat='polymer'
    y2=[.78,1.0,1.18,1.34,1.5,1.72,1.98,2.1,2.12,1.95,1.66,1.68,1.78,1.72,1.54,1.24,.85];z2=[8.78,8.73,8.6,8.34,8.0,7.45,6.75,6.1,4.6,2.5,0.,-1.6,-3.2,-3.8,-4.24,-4.52,-4.6]
    fr=lambda z:ip(z,[-4.6,-1,1.5,3.2,4.0,4.6],[-15.62,-15.6,-15.68,-15.78,-15.72,-15.5])
    def arm(t,d,s):return [((front(z)-.1)*(1-t)+fr(z)*t+d,y*(1-s/2.1),2.05+(z-2.05)*(1-s/6.6)) for y,z in mir(list(zip(y2,z2)))]
    k.loft('arm',[arm(0,0,0),arm(1,-.18,0),arm(1,0,.16)],caps=(0,1),sharp=60,levels=[3,1,3],keep=kp)
    k.mat='steel';knobs('hinge',[(1.95,.45),(2.2,.45),(2.27,.38)],-15.55,6.0,12,share='hinge',last=1)
    # ------------------------------------------------ rear plate, cap and charging handle
    k.zone='body';k.mat='alu'
    k.plate('endplate',curve(mir([(.7,8.95),(1.45,8.78),(1.95,8.45),(2.16,7.85),(2.05,6.9),(1.72,5.4),(1.5,4.6),(1.15,4.0),(.6,3.68)])),-15.56,-15.0,ax='x',c=(.1,0),caps=(1,0),last=3)
    k.plate('cap',curve(mir([(.75,9.22),(1.45,8.98),(2.02,8.55),(2.3,7.95),(2.28,7.3),(2.12,6.2),(2.12,5.6)])),-15.06,-13.6,ax='x',c=(.1,0),caps=(1,0),last=3)
    k.plate('capfoot',[(-15.05,6.02),(-15.05,4.95),(-14.22,3.42),(-13.68,3.42),(-13.68,6.02)],-2.29,2.29,c=.08,last=3)
    h=[(-15.0,.65),(-15.16,1.0),(-14.92,2.3),(-14.78,2.68),(-14.44,2.87),(-14.12,2.8),(-14.0,2.52),(-14.2,1.45),(-14.05,1.2),(-13.6,1.16)]
    k.plate('handle',curve(h+[(a,-b) for a,b in h[::-1]]),9.36,10.72,ax='z',c=.12,last=2)
    # ------------------------------------------------ receiver: light alloy
    k.mat='alloy'
    k.zone='body'
    bot=lambda z:(z+.14,z)
    def rear(x):return [(2.27,5.95),(2.27,3.56),(2.13,3.42)]
    for q,n in((-1,'L'),(1,'R')):
        k.loft('beam'+n,[[(x,q*y,z) for y,z in rear(x)] for x in(-13.68,1.0)],closed=False,strength=2)
        S=lambda x,zb,xs=None:[((xs or [x]*5)[i],q*y,z) for i,(y,z) in enumerate([(.88,11.2),(.88,10.05),(2.27,8.7),(2.27,zb+.14),(2.13,zb)])]
        g=[S(1.0,3.42),S(1.85,3.42),S(2.95,4.62),S(9.3,4.62),S(9.8,4.86),S(20.8,4.86,[20.0,20.0,20.85,20.85,20.72])]
        gx=lambda x,i=None:ip(x,[1.0,1.85,2.95,9.3,9.8,20.0],[0,1,2,3,4,5])
        hs=[]
        for x0,x1 in((5.42,13.2),(14.6,17.86)):
            hs.append(dict(pts=[(gx(x),(11.2-z)/1.15) for x,z in rect(x0,10.37,x1,10.75,.15,3)],to=lambda p,m,q=q:np.array((p[0],q*.6,p[2])),floor=True,key='slot'+str(int(x0)),last=1,thin=2))
        gz=lambda z:2+(8.7-z)/(8.7-4.76)
        hs.append(dict(pts=[(gx(x),gz(z)) for x,z in rect(5.68,6.42,7.38,7.24,.16,3)],to=lambda p,m,q=q:np.array((p[0],q*1.84,p[2])),floor=True,key='window',last=1,thin=2))
        hs.append(dict(pts=[(gx(x),gz(z)) for x,z in rect(6.55,4.86,9.12,5.5,.12,2)],to=lambda p,m,q=q:np.array((p[0],q*1.9,p[2])),floor=True,key='catch',last=1,thin=2))
        k.loft('side'+n,g,closed=False,holes=hs,strength=2,levels=[3,3,3,2,2,3],keep=[None,[0,1,2,3,4],[0,1,2,4],[0,1,2,4]])
    k.loft('belly',[[(x,-2.13,z),(x,2.13,z)] for x,z in((-13.68,3.42),(1.85,3.42),(2.95,4.62),(9.3,4.62),(9.8,4.86),(20.72,4.86))],closed=False,strength=2,inward=True,uw=.6)
    k.mat='steel'
    for q,n in((-1,'L'),(1,'R')):
        f=lambda a,b:dict(n0=-b,n1=-a,c=(.07,0),caps=(1,0)) if q<0 else dict(n0=a,n1=b,c=(0,.07),caps=(0,1))
        k.plate('catchA'+n,rect(7.42,4.8,8.22,5.44,.08,2),**f(1.8,2.3),last=1,share='catchA');k.plate('catchB'+n,rect(8.42,4.92,9.04,5.42,.08,2),**f(1.8,2.36),last=1,share='catchB');k.plate('catchbar'+n,rect(6.62,4.98,8.6,5.3),**f(1.8,2.08),last=0,share='catchbar')
    k.mat='alloy'
    sides('safety',curve([(.0,4.9),(.0,4.2),(.32,3.86),(2.3,3.86),(2.95,4.5),(2.95,5.38),(.45,5.38)]),2.2,2.66,.1,last=2)
    sides('lever',rect(2.62,4.6,5.66,5.4,.2,3),2.2,2.95,.17,last=2)
    k.mat='steel';knobs('selector',[(2.6,.40),(2.72,.40),(2.78,.33)],.42,4.6,12,share='selector',last=1)
    # ------------------------------------------------ black side cover
    k.mat='alu'
    hc=[(.86,11.08),(1.16,10.74),(1.92,9.88),(2.5,9.2),(2.7,8.86),(2.83,8.5),(2.88,8.12),(2.83,7.8),(2.68,7.3),(2.46,6.5),(2.27,5.7)]
    fx=lambda z:ip(z,[5.7,7.3,7.45],[1.05,3.5,3.7])
    for q,n in((-1,'L'),(1,'R')):
        def C(x,d=0,s=0):   # x None = front edge
            r=[]
            for i,(y,z) in enumerate(hc):
                xx=(fx(z)+d) if x is None else x
                r.append((xx,q*(y-s*(0 if i==0 else .5 if i==1 else 1)),z-(s*.6 if i<4 else 0)))
            return r
        F=[[(xx,q*max(.8,2.2 if z<8.7 else 2.2-(z-8.7)*1.03),z) for xx,_,z in C(-13.9)],C(-13.88,0,.12),C(-13.76),C(-7.2),C(-3.0),C(None,-.14),C(None,-.02,.10),[(xx,q*(2.2 if z<8.7 else max(.84,2.2-(z-8.7)*1.03)),z) for xx,_,z in C(None,0)]]
        gc=lambda x:ip(x,[-13.76,-7.2,-3.0],[2,3,4]);hz=lambda z:ip(z,[z for _,z in hc][::-1],list(range(len(hc)))[::-1])
        hl=[dict(pts=[(gc(x),hz(z)) for x,z in rect(-12.68,z0,-7.98,z1,min(.2,(z1-z0)/2-.01),4)],to=lambda p,m,q=q:np.array((p[0],q*2.33,p[2])),floor=True,key=f'slot{i}',last=1,thin=2) for i,(z0,z1) in enumerate(((8.64,9.0),(7.26,7.74)))]
        k.loft('cover'+n,F,closed=False,holes=hl,strength=2,sharp=50,levels=[3,0,3,0,0,3,0,3],keep=[None,[0,1,2,3,4,6,8,9,10],[0,1,3,4,6,8,10],[0,3,6,10]])
    k.plate('coverback',mir([(.78,11.),(.84,10.06),(2.19,8.7),(2.19,5.8)]),-13.84,-13.7,ax='x',c=0,caps=(1,0),last=3,rim=.3)
    k.plate('frontback',mir([(.876,11.16),(.876,10.046),(2.255,8.7)]),19.8,19.97,ax='x',c=0,caps=(0,1),last=3,rim=.3)   # closes the receiver under the front sight
    k.mat='steel'
    dome=lambda y:[(y,.62),(y+.28,.62),(y+.44,.52),(y+.5,.34)]
    for i,(x,z,y) in enumerate(((-13.25,8.4,2.76),(-7.46,8.2,2.80),(-12.93,5.4,2.24))):knobs(f'bolt{i}',[(y-.3 if i<2 else y-.05,.62)]+dome(y)[1:],x,z,16,share='bolt',last=2,sharp=50)
    # ------------------------------------------------ front cap and gas tube
    k.zone='handguard';k.mat='polymer'
    def cap(x,h,xs=None):return [((xs or [x]*len(h))[i],-a,b) for i,(a,b) in enumerate(h)]+[((xs or [x]*len(h))[len(h)-1-i],a,b) for i,(a,b) in enumerate(h[::-1])]
    S0=[(.875,9.98),(2.25,8.68),(2.25,7.5),(2.25,6.1),(2.25,5.0),(2.1,4.85)];S1=[(.94,9.86),(2.15,8.66),(2.15,7.6),(1.88,6.1),(1.5,5.42),(1.1,5.14)];S2=[(.94,9.84),(2.12,8.6),(1.96,7.4),(1.62,6.2),(1.32,5.72),(1.0,5.5)]
    in_=lambda h,s:[(a*(1-s/2),6.9+(b-6.9)*(1-s/2.9)) for a,b in h]
    k.loft('nose',[cap(19.98,S0),cap(21.25,S0),cap(22.1,S1),cap(22.64,S2),cap(22.72,in_(S2,.09))],caps=(0,1),sharp=33,levels=[3,2,2,3,1],last=3)
    k.mat='alu';k.turn('gas',[(19.6,.63),(21.98,.63),(22.3,.46),(22.68,.46),(22.76,.38)],(0,0,10.14),X,n=16,caps=(0,1),last=3,levels=[3,0,2,1,3])
    # ------------------------------------------------ rails
    k.zone='body';k.mat='alu'
    T=[(-10.75,-6.5),(-6.14,3.25),(3.65,4.4),(4.76,5.53),(5.9,6.68),(7.05,7.83),(8.17,8.95),(9.3,10.07),(10.42,11.18),(11.53,12.29),(12.64,13.39),(13.74,14.5),(14.92,19.95)]
    k.rail('toprail',T,-10.75,19.95,0,lambda x,s,h:(x,s*.79,11.9+h),bottom=-1.)
    k.loft('railtail',[[(x,-w,zb),(x,-w-.08,zt-.3),(x,-w+.12,zt),(x,w-.12,zt),(x,w+.08,zt-.3),(x,w,zb)] for x,w,zb,zt in((-13.62,.74,10.95,11.12),(-13.4,.78,10.95,11.36),(-12.3,1.0,10.95,11.82),(-10.86,1.0,10.95,11.86))],closed=False,caps=(1,1),sharp=30,last=3)
    k.zone='handguard'
    TS=[(10.95,12.28),(12.63,13.35),(13.67,14.4),(14.7,15.5),(15.84,16.62),(16.96,17.7),(18.03,18.77),(19.09,20.62)]
    fr_=dict(L=lambda x,s,h:(x,-3.13-h,6.42+s*.86),R=lambda x,s,h:(x,3.13+h,6.42-s*.86))
    pr=[(1.07,0),(1.38,-.42),(1.1,-.7),(1.08,-.98)]
    for q,n in((-1,'L'),(1,'R')):
        k.rail('siderail'+n,TS,10.95,20.62,0,fr_[n],bottom=-.95,ends=(0,0))
        for e,(x0,x1) in enumerate(((10.95,10.3),(20.62,21.2))):
            sec=lambda x,sc,dh:[(x,q*(3.13+(h*(1-dh/.98)-dh)),6.42+s*.86*sc) for s,h in pr[::-1]]+[(x,q*(3.13+(h*(1-dh/.98)-dh)),6.42-s*.86*sc) for s,h in pr]
            k.loft(f'tip{n}{e}',[sec(x0,1,0),sec(x0*.12+x1*.88,.5,.24),sec(x1,.42,.36)],caps=(0,1),share='tip'+str(e)+n,closed=False,levels=[3,0,3])
    TB=[(10.62,11.15),(11.5,12.25),(12.6,13.32),(13.67,14.4),(14.76,15.5),(15.86,16.6),(16.97,17.67),(18.06,18.76),(19.14,19.86),(20.14,20.68)]
    k.rail('botrail',TB,10.62,20.68,0,lambda x,s,h:(x,-s*.79,3.79-h),bottom=-1.1)
    k.mat='steel'
    for i,x in enumerate((11.52,19.86)):knobs(f'railscrew{i}',[(3.0,.27),(3.2,.27),(3.24,.22)],x,6.42,10,share='railscrew',last=1)
    # ------------------------------------------------ trigger and guard
    k.zone='body';k.mat='alloy'
    g=[(3.05,1.22),(3.35,1.2),(4.0,.99),(4.8,.79),(6.1,.79),(7.2,.98),(8.75,1.28),(9.25,1.55),(9.52,1.95),(9.52,4.4),(9.62,4.72),(9.85,4.95),(8.3,4.95),(8.4,4.6),(8.72,4.45),(8.88,4.1),(8.9,2.15),(8.78,1.82),(8.5,1.62),(8.1,1.54),(6.1,1.27),(5.0,1.27),(4.0,1.52),(3.5,2.0),(3.05,2.3)]
    k.plate('guard',curve(g),-1.0,1.0,c=.12,last=3,rim=.9)
    k.zone='metal';k.mat='trigger';k.plate('trigger',curve([(3.72,4.8),(3.98,4.1),(3.94,3.8),(3.55,3.22),(3.56,3.05),(4.04,2.93),(4.4,2.3),(5.02,1.62),(5.28,1.58),(5.42,1.78),(4.97,2.5),(4.76,3.2),(4.75,4.0),(5.0,4.8)]),-.29,.29,c=.09,last=2)
    # ------------------------------------------------ grip: alloy frame with raised rubber panels
    k.zone='grip';k.mat='alloy'
    ZB=[-5.95,-5.0,-4.0,-2.4,-1.0,0.,.9,2.0,2.8,3.5];xb=lambda z:ip(z,ZB,[-3.44,-3.53,-3.56,-3.5,-3.3,-3.12,-2.93,-2.86,-3.06,-3.5])
    ZF=[-5.95,-4.8,-4.0,.3,.9,1.6,2.2,3.0,3.7,4.5];xf=lambda z:ip(z,ZF,[3.35,3.05,2.9,2.88,3.0,3.2,3.3,3.08,3.12,3.62])
    xs=lambda z:ip(z,[-6,-4,-2,0,1.4,2.2,3.3],[-2.02,-2.2,-2.25,-2.0,-1.6,-1.55,-1.55])
    def gsec(z):
        side=ip(z,[-6.0,-5.9,1.33,1.45,1.6,1.74],[1.8,2.03,2.03,1.8,1.8,1.9]);fro=ip(z,[-6.0,-5.9,-.14,.02,1.6,1.74],[1.8,2.03,2.03,1.8,1.8,1.9]);b,f=xb(z),xf(z);s=xs(z);u=ip(z,[1.0,1.9],[0,1])
        top=ip(z,[2.5,3.4],[0,1]);bulge=ip(z,[3.2,3.5],[1.9,1.9])
        h=[(b,0),(b+.03,.62),(b+.24,1.12),(b+.58,1.5),((b+.58)*.45+(s-.22)*.55,1.76),(s-.2,1.89),(s,ip(z,[1.6,1.74],[1.79,1.9])),(-1.36,ip(z,[1.6,1.74],[1.79,1.9])),(-1.24,side),(.82,side),(1.0,fro),(1.72,fro),
           (2.18,fro-.17),(2.44,1.5),(ip(z,[.3,1.6],[2.62,2.48]),ip(z,[-1,1.6,2.2],[1.08,1.12,1.1])),(f*.45+2.6*.55 if z<1 else f*.6+2.48*.4,ip(z,[0,2],[.62,.55])),(f,0)]
        return [(x,-y,z) for x,y in h]+[(x,y,z) for x,y in h[-2:0:-1]]
    zs=[-6.0,-5.9,-5.76,-4.9,-4.0,-2.4,-1.0,-.14,.02,.9,1.24,1.33,1.45,1.6,1.74,3.0,3.5]
    rings=[gsec(z) for z in zs]+[[(p[0] if p[0]<2.3 else p[0],p[1],3.5+(0 if p[0]<1.9 else 1.15)) for p in gsec(3.5)]]
    # above the lower edge of the receiver only the front of the grip goes on
    n=len(rings[0]);half=lambda q:sorted(set(q)|{n-i for i in q if i}|{n})
    k.loft('grip',rings,sharp=48,levels=[3,1,0,1,2,2,1,0,1,2,0,1,1,1,1,2,3,3],keep=[None,half([0,1,3,5,6,8,10,12,13,15,16]),half([0,2,4,6,8,11,13,16]),half([0,4,8,11,13,16])],strength=2)
    def fl(q):
        h=[(-3.42,0),(-3.4,.75),(-3.2,1.3),(-2.8,1.7),(-2.35,1.93),(-1.95,1.96),(-1.8,1.82),(1.9,1.82),(2.5,1.68),(3.05,1.35),(3.42,.85),(3.6,.35)]
        return h
    h=fl(0);k.plate('griplip',curve([(a,-b) for a,b in h]+[(a,b) for a,b in h[:0:-1]]),-6.52,-5.96,ax='z',c=.11,last=3)
    k.plate('gripsafety',[(-2.7,2.72),(-3.06,2.66),(-3.5,1.4),(-3.42,1.22),(-2.95,1.0),(-2.6,1.0)],-.8,.8,c=.12,last=2)
    knobs('buttonring',[(1.7,.84),(1.9,.84),(1.97,.76),(1.97,.6),(1.9,.58)],1.9,.82,16,share='buttonring',last=1,sharp=50)
    k.mat='polymer';knobs('button',[(1.85,.57),(2.42,.57),(2.53,.46)],1.9,.82,16,share='button',last=2,sharp=50)
    # ------------------------------------------------ magazine: the stub stays in the weapon, cut at the same height as today
    k.zone='mag';k.mat='steelblack'
    bx=lambda z:ip(z,[-16.2,-15.4,-12,-8,-6.5],[-.6,-.72,-1.35,-1.97,-2.15]);lx=lambda z:ip(z,[-15.6,-12,-8,-6.5],[2.55,2.0,1.32,1.12]);gx_=lambda z:ip(z,[-15.2,-13.4,-12,-8,-7.4,-6.5],[3.88,3.75,3.58,2.93,2.84,2.8])
    def msec(zf,w,wf,ins=0):   # zf(x)->z of the ring: the shoulders are not level
        r=[]
        for i in range(8):
            z=-9.
            for _ in range(6):
                b,l,f=bx(z),lx(z),gx_(z);p=[(b+ins,0),(b+ins,w-.3-ins),(b+.3,w-ins),(l-.16,w-ins),(l,w-.16 if w-.16>wf-ins else wf-ins),(l+.02,wf-ins),(f-.42,wf-ins),(f-ins,wf-.42-ins)][i];z=zf(p[0])
            r.append((p[0],p[1],z))
        r=r[1:];return [(x,-y,z) for x,y,z in r]+[(x,y,z) for x,y,z in r[::-1]]
    flat=lambda z:(lambda x:z);sl=lambda z:(lambda x:z+.165*min(x,1.2));bt=lambda z:(lambda x:z+.2*(x+.6))
    k.loft('stub',[msec(flat(-6.3),1.62,1.62),msec(flat(CUT),1.62,1.62)],caps=(0,1),sharp=52,share='magstub',last=3)
    k.obj='mag'
    k.loft('mag',[msec(flat(CUT),1.62,1.62),msec(sl(-7.2),1.62,1.62),msec(sl(-7.66),2.02,1.63),msec(flat(-10.5),2.02,1.63),msec(flat(-14.0),2.02,1.63),msec(bt(-16.06),2.02,1.63),msec(bt(-16.26),2.02,1.63,.16)],caps=(1,1),sharp=52,levels=[3,2,2,0,0,2,3],keep=[None,None,[0,1,2,4,5,6,7,8,9,11,12,13,14],[0,2,4,6,7,9,11,13,14]])
    k.mat='steel'
    k.plate('magclip',curve([(3.3,-13.5),(3.72,-13.52),(4.0,-13.85),(4.15,-14.15),(4.02,-14.5),(3.96,-14.85),(3.6,-15.0),(3.3,-15.0)]),-1.66,1.66,c=.14,last=2)
    k.plate('magcatch',curve([(1.7,-6.74),(2.95,-6.74),(3.12,-6.92),(3.08,-7.3),(2.8,-7.42),(2.4,-7.27),(1.95,-7.42),(1.64,-7.24),(1.6,-6.92)]),-1.7,1.7,c=.1,last=2)
    k.obj='body'
    # ------------------------------------------------ barrel and suppressor
    k.zone='metal';k.mat='steel'
    k.turn('barrel',[(22.6,.57),(23.7,.57)],(0,0,A),X,n=14,last=2)
    k.zone='handguard';k.mat='alu'
    o=[]                                     # collar with four open notches, like a crown
    for a in(0,90,180,270):
        o+=[(2.05*math.cos(math.radians(a+t)),2.05*math.sin(math.radians(a+t))) for t in(13,28,45,62,77)]
        c,s=math.cos(math.radians(a+90)),math.sin(math.radians(a+90));o+=[(u*c-v*s,u*s+v*c) for u,v in((1.42,-.42),(1.18,-.27),(1.1,0),(1.18,.27),(1.42,.42))]
    k.plate('crown',[(y,A+z) for y,z in o],23.42,24.36,ax='x',c=(.1,.06),last=2,sharp=50)
    k.turn('crownback',[(24.3,1.2),(24.34,1.8),(24.42,1.93)],(0,0,A),X,n=28,last=3,sharp=60,uw=.5,levels=[3,0,3],caps=(0,0))
    k.plate('crowncore',[(1.25*math.cos(t),A+1.25*math.sin(t)) for t in np.radians(np.arange(0,360,30))],23.5,24.4,ax='x',c=0,caps=(1,0),last=3)
    k.mat='alloy'
    k.turn('can0',[(24.36,1.88),(24.42,1.94),(27.2,1.94),(27.22,1.9),(27.27,1.9),(27.3,2.04),(27.38,2.1),(28.52,2.1),(28.62,2.03),(28.66,1.97)],(0,0,A),X,n=28,sharp=50,levels=[3,0,1,9,9,0,2,2,0,3])
    k.mat='alu';k.turn('can1',[(28.62,2.0),(38.7,2.0),(38.95,2.03)],(0,0,A),X,n=28,levels=[3,0,3])
    k.mat='alloy';k.turn('can2',[(38.92,1.98),(38.98,2.08),(39.06,2.12),(39.58,2.12),(39.66,2.06),(39.68,2.0)],(0,0,A),X,n=28,sharp=60,levels=[3,0,1,1,0,3])
    k.mat='alu';k.turn('can3',[(39.66,2.02),(39.7,2.07),(40.14,2.07),(40.27,1.96),(40.29,1.86)],(0,0,A),X,n=28,levels=[3,0,1,0,3],sharp=60)
    ci=lambda r,m=28:[(r*math.cos(t),A+r*math.sin(t)) for t in np.radians(np.arange(0,360,360/m))]
    k.plate('canface',ci(1.86),40.2,40.29,ax='x',c=0,caps=(0,1),holes=[ci(.8,14)],last=3)
    k.mat='steel';k.turn('mouth',[(40.2,.93),(40.42,.93),(40.48,.86),(40.48,.55),(40.4,.5)],(0,0,A),X,n=16,sharp=40,last=2)
    k.turn('bore',[(35.,.5),(40.42,.5)],(0,0,A),X,n=16,inward=True,last=2,uw=.5);k.plate('boreend',ci(.52,16),34.9,35.,ax='x',c=0,caps=(0,1),last=2,capw=.5)
    k.mat='polymer';sides('pinch',rect(25.52,5.93,27.24,7.1,.14,2),1.6,2.2,.08,last=2)
    # ------------------------------------------------ holographic sight
    k.zone='metal';k.mat='alu'
    k.plate('mount',curve([(-6.14,12.72),(-6.14,11.5),(-5.95,11.3),(-5.5,11.22),(-4.9,10.95),(-2.2,10.95),(-1.95,10.82),(1.75,10.82),(2.44,11.5),(2.46,12.6),(2.2,13.2),(1.9,13.6),(-5.2,13.6),(-5.7,13.1)]),-1.72,1.72,c=(.16,.16),last=3)
    k.plate('hood',curve([(-5.0,13.46),(-3.55,13.46),(-3.0,12.8),(-2.12,11.46),(1.7,11.46),(2.05,11.62),(2.4,12.1),(2.5,12.7),(2.42,13.15),(2.05,13.75),(1.6,14.12),(1.2,14.32),(-5.0,14.32)]),-2.68,2.68,c=.16,last=3)
    bs=lambda x,y,a,b:[(x,-y,a),(x,-y,b-.16),(x,-y+.16,b),(x,y-.16,b),(x,y,b-.16),(x,y,a)]
    k.loft('hoodback',[bs(-4.98,2.68,13.46,14.32),bs(-5.45,2.58,13.42,14.1),bs(-5.9,2.24,12.98,13.88),bs(-6.14,1.9,12.72,13.74),bs(-6.2,1.78,12.76,13.66)],caps=(0,1),sharp=45,levels=[3,1,0,3,1],last=3)
    sides('shoulder',curve([(-.1,14.05),(-.2,14.7),(-.34,14.86),(0,14.72),(.7,14.58),(1.15,14.4),(1.5,14.16),(1.5,14.05)]),1.05,2.56,.12,last=1)
    bk=lambda z:ip(z,[14.2,14.5,15.1,16.6],[-5.1,-5.0,-4.72,-4.42]);ft=lambda z:ip(z,[14.2,14.7,15.,16.,16.6],[-.1,-.2,-.42,-.86,-1.12])
    we=lambda p:(bk(p[2])+(ft(p[2])-bk(p[2]))*p[0],p[1],p[2])
    out=[(2.62,14.2),(2.52,14.56),(2.24,14.76),(2.15,15.2),(1.94,16.12),(1.78,16.4),(1.5,16.55),(.9,16.6)];inn=[(1.0,14.34),(1.4,14.72),(1.38,15.2),(1.27,15.75),(1.08,15.95),(.8,16.02)]
    fm=lambda h:[(a,b) for a,b in h]+[(-a,b) for a,b in h[::-1]]
    k.plate('frame',fm(out),0,1,ax='x',c=.025,holes=[fm(inn)],warp=we,last=3,rim=1.,capw=1.)
    knobs('knobbase',[(2.55,1.32),(2.78,1.32),(2.9,1.2),(2.92,1.0)],.93,12.95,20,share='knobbase',last=1,sharp=50)
    k.mat='steel';knobs('knob',[(2.7,1.05),(3.38,1.05),(3.5,.96),(3.53,.86)],.93,12.95,20,share='knob',last=3,sharp=50)
    knobs('clampscrew',[(1.7,.72),(1.92,.72),(2.0,.64)],-4.66,12.55,14,share='clampscrew',last=1,sharp=50)
    sides('sightkey',rect(-1.56,11.15,-.02,12.13,.1,2),2.0,3.0,.08,last=2)
    # ------------------------------------------------ folding sights
    k.mat='alu'
    k.plate('rearsight',curve([(-10.4,12.2),(-10.4,11.2),(-7.25,11.2),(-7.14,11.45),(-7.2,12.05),(-7.6,12.5),(-8.2,12.62),(-9.75,12.62),(-10.2,12.48)]),-1.18,1.18,c=.12,last=3)
    k.plate('rearwide',rect(-8.62,11.2,-7.5,12.05,.12,2),-1.46,1.46,c=.1,last=1)
    a_=[(-.75,12.4),(-.52,12.86)]+[(-.5*math.cos(t),12.87+.5*math.sin(t)) for t in np.radians((25,50,90,130,155))]+[(.52,12.86),(.75,12.4)]
    k.plate('peep',a_,-9.1,-8.35,ax='x',c=.08,holes=[[(.19*math.cos(t),12.9+.19*math.sin(t)) for t in np.radians(np.arange(0,360,36))]],last=2)
    for q,n in((-1,'L'),(1,'R')):
        a,b=(-1.2,-.2) if q<0 else (.2,1.2);k.plate('frontear'+n,curve([(15.4,12.4),(15.4,11.0),(17.4,11.0),(17.4,12.55),(15.62,12.66)]),a,b,c=.09,last=2)
    k.plate('frontsight',curve([(17.2,12.5),(17.2,11.0),(18.46,11.0),(18.56,11.2),(18.5,12.05),(18.2,12.45)]),-1.46,1.46,c=.1,last=3)
    k.mat='steel'
    k.box('frontpost',16.5,16.8,-.13,.13,11.85,12.42,c=.03,last=0)
    k.turn('frontbar',[(-1.83,.35),(-1.75,.43),(1.75,.43),(1.83,.35)],(17.87,0,12.3),Y,n=14,caps=(1,1),last=2,sharp=50);k.turn('rearbar',[(-1.82,.33),(-1.74,.41),(1.74,.41),(1.82,.33)],(-8.08,0,12.32),Y,n=14,caps=(1,1),last=2,sharp=50)
    knobs('frontscrew',[(1.1,.42),(1.6,.42),(1.68,.35)],16.53,11.55,12,share='sightscrew',last=1,sharp=50);knobs('rearscrew',[(1.1,.42),(1.6,.42),(1.68,.35)],-9.36,11.6,12,share='sightscrew',last=1,sharp=50)
