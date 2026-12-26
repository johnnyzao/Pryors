"""PX9-S: only what belongs to this weapon. Sizes in cm read on the approved HD (HD/PX9S.blend)."""
import os,math,numpy as np
from kit import *
from probe import Probe
H=os.path.dirname(os.path.abspath(__file__))
ANCHORS=dict(body=(.3,.35),handguard=(.5,.85),suppressor=(.85,.3),grip=(.1,.2),mag=(.6,.1),metal=(.95,.95))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1);A=6.37;CUT=-6.8     # A = height of the barrel axis, CUT = where the magazine base comes off
_p=None;_r={}
def ring(key,*a,**k):
    global _p
    if key not in _r:
        if _p is None:_p=Probe(H+'/src/SM_PX9S_Body.npz',H+'/src/SM_PX9S_Mag.npz')
        _r[key]=np.array(_p.ring(*a,**k))
    return _r[key]
lerp=lambda x,xs,ys:float(np.interp(x,xs,ys))
def two(h):return [(-a,b) for a,b in h][::-1]+list(h)          # half section (y,z) from the top to the bottom, both sides
GA=[0,14,30,42,50,58,72,90,108,122,132,144,154,162,170,180];GA=GA+[-t for t in GA[-2:0:-1]]
_g={}
def grip():
    """sections of the grip and the rear of the frame, from the magazine cut up to the slide"""
    if 'g' in _g:return _g['g']
    zs=[-6.95,-6.3,-5.75,-5.4,-4.6,-3.5,-2.4,-1.3,-.6,.2,.9,1.5,1.95,2.3,2.62,2.87,3.05,3.25,3.6,4.1,4.58]
    cx=lambda z:lerp(z,[-7,-3.5,0,1.5,2.3,3.05,4.6],[.4,1.1,2.1,2.4,2.5,2.3,2.0])
    front=lambda z:lerp(z,[-7,-6,-5.5,-4.6,-3.5,-2,-1,0,1,1.95,2.3,2.62,2.87,3.05,3.25,3.6,4.6],[3.58,3.58,3.70,3.92,4.18,4.56,4.83,5.08,5.32,5.52,5.63,5.83,6.12,6.5,6.5,6.0,6.0])
    side=lambda z:lerp(z,[-7,-6.5,-6,-5.4,1.5,2.3,2.87,3.1],[1.69,1.73,1.80,1.82,1.82,1.76,1.66,1.60])
    R=[]
    for z in zs:
        c=cx(z);r=ring(('grip',z),(c,0,z),X,Y,GA,sym=False);r=(r+r[[0]+list(range(len(GA)-1,0,-1))]*(1,-1,1))/2
        q=[]
        for a,p in zip(GA,r):
            x,y=p[0],p[1];t=abs(a);f=front(z)-max(0,abs(y)-.5)**2*.32
            if t<60:k=min(1,(f-c)/max(x-c,1e-6));x,y=c+(x-c)*k,y*k
            s=side(z);y=max(-s,min(s,y))
            if z<-5.6 and 50<=t<=122:y=math.copysign(s if t>50 else max(abs(y),s*.97),y)
            if z<-6.5 and 50<=t<=132:y=math.copysign(s,y)      # the ring by the seam met the gap of the HD: keep the side flat
            q.append((x,y))
        R.append(q)
    R=np.array(R);zs=np.array(zs);lo=zs<=.95                     # ribs and waves of the HD go: one smooth curve along the grip
    for i in range(len(GA)):
        if abs(GA[i])<=30 or abs(GA[i])>=140:
            for c in(0,1):
                if abs(GA[i]) in(0,180) and c==1:R[:,i,1]=0;continue
                R[lo,i,c]=np.polyval(np.polyfit(zs[lo],R[lo,i,c],4),zs[lo])
    zs[0]=CUT;_g['g']=np.concatenate([R,np.repeat(zs[:,None,None],len(GA),1)],2);return _g['g']
def where(G,z,coord,val,idx):
    """grid position on the skin G at height z where the coordinate has this value, looked for along the points idx"""
    r=lerp(z,G[:,0,2],range(len(G)));a=min(int(r),len(G)-2);n=G.shape[1];w=r-a;v=[(1-w)*G[a,i%n,coord]+w*G[a+1,i%n,coord] for i in idx];o=np.argsort(v);return r,float(np.interp(val,np.array(v)[o],np.array(idx,float)[o]))

def build(k):
    sd=lambda q,a,b:(q*b,q*a) if q<0 else (a,b);SIDES=((-1,'L'),(1,'R'))
    # ================================================= slide
    k.zone='handguard';k.mat='alu'
    TOP,B=8.02,4.6;ch=lambda z:1.98-(z-6.79)*.715                # slope from the flat top to the side
    ZB=[B,4.98,6.79,TOP];xe=lambda z:lerp(z,ZB,[-1.80,-1.72,-1.36,-.92]);xb=lambda z:lerp(z,ZB,[-2.08,-1.98,-1.55,-1.06])
    hr=[(ch(TOP),TOP),(1.98,6.79),(1.98,4.98),(1.72,B),(1.5,B)]
    def rr(f,ins=0):return [(f(z),math.copysign(max(abs(y)-ins,.3),y),z) for y,z in two(hr)]
    XF=7.22;rear=[rr(xb,.27),rr(xe),[(XF,y,z) for y,z in two(hr)]]
    # grooves for the fingers: real, cut in the side
    holes=[];gr=[(-1.,-.62),(-.28,.07),(.38,.75),(1.10,1.45),(1.80,2.10),(2.35,2.62),(2.87,3.20)]
    for q,_ in SIDES:
        sp=lambda z,q=q:(lambda t:5+t if q>0 else 4-t)(lerp(-z,[-TOP,-6.79,-4.98,-B],[0,1,2,3]))
        def gp(x,z,q=q):e=xe(z);return (1+(x-e)/(XF-e),sp(z))
        for a,b in gr:
            s=lambda z:.255*(z-4.9);z0,z1=4.86,6.95
            c=[(a+s(z0)+.05,z0),(b+s(z0)-.05,z0),(b+s(4.98),4.98),(b+s(6.79),6.79),(b+s(z1),z1),(a+s(z1),z1),(a+s(6.79),6.79),(a+s(4.98),4.98)]
            holes.append(dict(pts=[gp(*p) for p in c],to=lambda p,m,q=q:np.array((p[0],q*min(abs(p[1]),1.85),p[2])),floor=True,key='groove%d'%(q>0),last=0))
    k.loft('sliderear',rear,closed=False,holes=holes,keep=[None]+[list(range(10))]*3,sharp=30)
    XS=[XF,7.42,7.7,8.05,8.45,17.1,18.12,18.4,18.72];YI=[1.98,1.90,1.79,1.71,1.67,1.67,1.67,1.67,1.36]
    def fr(x,yi):
        zb=max(B,B+(x-17.1)*.342);t=TOP if x<18.45 else 7.80;lim=9 if x<=18.12 else 1.68 if x<18.5 else 1.36
        h=[(ch(TOP) if x<18.45 else .98,t),(yi,6.79+(1.98-min(yi,1.98))/.715 if x<18.5 else 7.24),(yi,5.9),(1.98,5.9-(1.98-min(yi,1.67) if x>8 else 1.98-yi)*.95),(1.98,max(4.98,zb+.02)),(1.72+max(0,zb-B)*.6,zb),(1.3,zb)]
        return [(x,math.copysign(min(abs(y),lim),y),z) for y,z in two(h)]
    ringx=lambda x:lerp(x,XS,range(len(XS)));p1=lambda x:lerp(x,XS,[6.79+(1.98-y)/.715 for y in YI])
    slope=lambda x,z:7+(TOP-z)/(TOP-p1(x));top=lambda x,y:6+(y+ch(TOP))/(2*ch(TOP))
    yp=ch(TOP);port=[(7.45,-.55),(7.52,-.62),(10.35,-.62),(10.42,-.55),(10.42,yp)];pt=[(ringx(x),top(x,y)) for x,y in port]+[(ringx(10.42),slope(10.42,7.52)),(ringx(10.35),slope(10.35,7.46)),(ringx(7.52),slope(7.52,7.46)),(ringx(7.45),slope(7.45,7.52)),(ringx(7.45),7.)]
    fh=[dict(pts=pt,to=lambda p,m:np.array((p[0],min(p[1],1.2),7.8 if p[2]>8 else p[2]-.05)),key='port',last=1)]
    for q,_ in SIDES:     # dovetail cuts of the front sight
        f=(lambda i:i) if q>0 else (lambda i:13-i)
        c=[(17.38,.6),(17.92,.6),(17.92,yp),(17.98,None),(17.32,None),(17.38,yp)]
        fh.append(dict(pts=[(ringx(x),f(top(x,y)) if y else f(slope(x,7.80))) for x,y in c],to=lambda p,m:np.array((p[0],p[1],7.79)),floor=True,key='dove',last=0))
    k.loft('slidefront',[fr(x,y) for x,y in zip(XS,YI)],closed=False,holes=fh,caps=(0,0),keep=[None,list(range(14)),list(range(14)),[0,1,2,4,5,6,7,8,9,11,12,13]],levels=[3,0,1,0,2,3,2,1,3],sharp=30)
    k.plate('slidenose',[(p[1],p[2]) for p in fr(18.72,1.36)][1:-1],18.68,18.72,ax='x',c=0,caps=(0,1),rim=.5)
    k.zone='metal';k.mat='steel';k.loft('hood',[[(x,-.7,7.7),(x,-.7,7.83),(x,.98,7.83),(x,1.2,7.52),(x,1.2,7.35)] for x in(7.35,10.5)],closed=False,last=1,sharp=20);k.zone='handguard';k.mat='alu'
    # back of the slide, open in the middle for the hammer
    HS=.6;yb=lambda z:lerp(z,ZB,[1.45,1.71,1.71,.83])
    for q,nm in SIDES:k.loft('back'+nm,[[(xb(z),q*HS,z),(xb(z),q*yb(z),z)] for z in(B,4.98,6.79,7.45,TOP)],closed=False,levels=[3,1,3,2,3],sharp=60,inward=q<0)
    k.loft('backT',[[(xb(z),-HS,z),(xb(z),HS,z)] for z in(7.45,TOP)],closed=False)
    k.w=.6;k.loft('slot',[[(xb(z)+.0,-HS,z),(-1.0,-HS,z),(-1.0,HS,z),(xb(z),HS,z)] for z in(B-.05,4.98,6.79,7.45)],closed=False,inward=True,sharp=30);k.w=1.
    k.box('slottop',-1.27,-1.0,-HS,HS,7.45,7.47,ax='z',c=0,caps=(1,0),last=1)
    # ------------------------------------------------- hammer
    k.zone='metal';k.mat='steel'
    ham=[(-1.0,3.65),(-1.55,3.62),(-1.68,4.3),(-1.88,5.2),(-2.02,5.8),(-2.12,6.2),(-2.32,6.55),(-2.46,6.8),(-2.46,7.0),(-2.36,7.24),(-2.18,7.36),(-1.98,7.40),(-1.75,7.33),(-1.55,7.18),(-1.46,7.0),(-1.55,6.6),(-1.3,5.2),(-1.0,4.6)]
    k.plate('hammer',curve(ham),-.55,.55,c=.07,sharp=50)
    # ================================================= sights
    k.zone='metal'
    wedge=[(-.7,7.98),(-.7,8.68),(-.25,8.70),(1.60,8.42),(1.80,8.32),(1.98,8.12),(2.02,7.98)]
    for q,nm in SIDES:
        k.plate('sight'+nm,wedge,*sd(q,.30,1.07),c=.05);k.box('sightblock'+nm,-.72,-.21,*sd(q,.95,1.21),7.98,8.58,c=(.05,0) if q<0 else (0,.05),caps=(1,0) if q<0 else (0,1),last=1)
        sc=[(.12,7.50),(1.05,7.50),(1.05,7.62)]+arc(.585,7.60,.47,20,160,7)+[(.12,7.62)];k.plate('sightscrew'+nm,sc,*sd(q,.95,1.42),c=(.06,0) if q<0 else (0,.06),caps=(1,0) if q<0 else (0,1),last=2)
    k.box('sightfloor',-.7,2.0,-.32,.32,7.98,8.09,ax='z',c=0,caps=(0,1),last=2)
    bl=[(-1.17,8.0),(1.17,8.0),(1.25,8.07),(1.25,8.86),(1.15,8.96),(.30,8.96),(.24,8.90),(.24,8.46),(-.24,8.46),(-.24,8.90),(-.30,8.96),(-1.15,8.96),(-1.25,8.86),(-1.25,8.07)]
    k.plate('blade',bl,-1.09,-.67,ax='x',c=.05,sharp=30)
    k.plate('post',curve([(16.76,7.98),(17.12,8.74),(17.24,8.84),(18.02,8.80),(18.26,8.68),(18.39,8.42),(18.39,7.98)]),-.30,.30,c=.05)
    # ================================================= grip and rear of the frame: one skin from the magazine to the slide
    k.zone='grip';k.mat='polymer';G=grip();n=len(GA);h=[]
    for q,_ in SIDES:     # half-round thumb cuts above the magazine base
        s=list(range(3,13)) if q>0 else list(range(n-3,n-13,-1));c=[(.85+.98*math.cos(t),-6.74+.98*math.sin(t)) for t in np.radians(np.linspace(0,180,13))]
        h.append(dict(pts=[where(G,z,0,x,s) for x,z in c],to=lambda p,m,q=q:np.array((p[0]*.94+.05,q*(1.50 if p[2]<-6.4 else 1.60),p[2]-(.06 if p[2]>-6.4 else 0))),floor=True,key='thumb',last=1))
    ri=[10,11,12,13,14,15,16,17,18,19,20];c=[(-.58,3.62),(.58,3.62),(.58,4.56),(.58,4.58),(-.58,4.58),(-.58,4.56)]     # opening of the hammer
    h.append(dict(pts=[where(G,z,1,y,ri) for y,z in c],to=lambda p,m:np.array((-1.1 if p[2]<4.57 else p[0],p[1],p[2])),key='hammerslot',last=1))
    k.loft('frame',G,holes=h,caps=(0,0),keep=[None,[0,2,3,5,7,9,11,13,15,17,19,21,23,25,27,28,30],[0,3,5,7,9,12,15,18,21,23,25,27,30],[0,5,9,13,17,21,25,30]],levels=[3,0,1,0,1,2,0,2,0,1,2,3,2,0,1,2,0,3,1,0,3],sharp=70,capshare=None)
    ck=[(3.85,4.62),(3.85,3.62),(3.98,3.47),(4.7,3.36),(5.95,3.19),(5.7,2.85),(5.1,2.5),(4.,2.3),(1.,2.1),(-.1,2.24),(.45,2.55),(.95,2.95),(1.28,3.35),(1.52,3.8),(1.65,4.25),(1.68,4.62)]
    k.plate('cheek',ck,-1.765,1.765,c=.035,sharp=50,last=2,warp=lambda p:(p[0],p[1]*(1-.055*max(0,min(1,(p[0]-4.6)/1.3))),p[2]))
    # well of the magazine: closed and dark, seen when the base comes off
    k.w=.5;ow=G[0][:,:2];iw=rect(-1.25,-1.15,2.75,1.15,.35,3);k.plate('wellrim',[tuple(p) for p in ow],CUT,CUT+.02,ax='z',c=0,caps=(1,0),holes=[iw],last=2)
    wl=lambda z:[(x+.26*(z-CUT),y,z) for x,y in iw];k.loft('well',[wl(CUT),wl(CUT+3.2)],inward=True,last=2,sharp=50);k.plate('wellend',[(x+.26*3.2,y) for x,y in iw],CUT+3.18,CUT+3.2,ax='z',c=0,caps=(1,0),last=2);k.w=1.
    for q,nm in SIDES:
        bar=[(3.12,-4.02),(.02,-4.02)]+arc(.22,-4.66,.64,100,260,11)+[(.42,-5.30),(2.80,-5.30)];k.plate('plate'+nm,bar,*sd(q,1.70,1.92),c=(.05,0) if q<0 else (0,.05),caps=(1,0) if q<0 else (0,1),last=2)
        k.zone='metal';k.mat='steel';k.turn('gripin'+nm,[(1.6,.24),(1.81,.24),(1.87,.17)],(-1.49,0,-6.62),(0,q,0),n=12,caps=(0,1),last=1,share='gripin',capshare='gripin',sharp=60);k.zone='grip';k.mat='polymer'
    # ================================================= frame in front of the grip
    k.zone='body'
    k.plate('panel',[(3.0,4.62),(3.0,3.25),(5.9,3.09),(10.02,3.09),(10.30,4.20),(10.30,4.62)],-1.635,1.635,c=.05,caps=(1,1))
    XD=[9.8,12.62,13.05,17.1,18.35,18.6,18.72];hx=lambda x:lerp(x,XD,range(7))
    def du(x,ins=0,c=.21,b=3.17,t=4.62):y=1.41-ins;h=max(3.38,b+c*.9);return [(x,-y,t),(x,-y,h),(x,-y+c,b),(x,y-c,b),(x,y,h),(x,y,t)]
    D=[du(9.8,0,.08,3.09),du(12.62,0,.08,3.09),du(13.05),du(17.1),du(18.35,0,.21,3.17,5.03),du(18.6,.04,.22,3.24,5.11),du(18.72,.16,.2,3.38,5.15)]
    sl=[]                                         # long slot of the accessory rail, both sides
    for q,_ in SIDES:
        def sg(x,z,q=q):
            r=hx(x);a=min(int(r),5);w=r-a;row=np.array(D[a])*(1-w)+np.array(D[a+1])*w;t=(row[0][2]-z)/(row[0][2]-row[1][2]);return (r,t if q<0 else 5-t)
        sl.append(dict(pts=[sg(*p) for p in((11.26,3.74),(17.1,3.74),(17.46,3.74),(17.46,4.12),(17.1,4.12),(11.26,4.12))],to=lambda p,m,q=q:np.array((p[0],q*1.05,p[2])),floor=True,key='railslot%d'%(q>0),last=1))
    k.loft('dust',D,closed=False,holes=sl,keep=[None,None,[0,1,2,3,4,5],[0,1,2,3,4,5]],levels=[3,2,2,3,2,0,3],sharp=40)
    f=du(18.72,.16,.2,3.38,5.15);k.plate('dustnose',[(p[1],p[2]) for p in f],18.68,18.72,ax='x',c=0,caps=(0,1),rim=.5)
    for q,nm in SIDES:k.plate('rib'+nm,[(10.1,4.17),(17.18,4.17),(17.30,4.30),(17.30,4.62),(10.1,4.62)],*sd(q,1.35,1.63),c=(.05,0) if q<0 else (0,.05),caps=(1,0) if q<0 else (0,1),last=2)
    # trigger guard
    out=[(12.95,3.2),(12.75,2.98),(12.40,2.66),(12.20,2.2),(12.02,1.5),(11.80,.6),(11.62,.0),(11.42,-.42),(11.12,-.68),(10.70,-.78),(9.9,-.84),(9.0,-.88),(8.0,-.86),(7.2,-.74),(6.5,-.46),(5.9,-.08),(5.3,.38),(4.6,.6)]
    inn=[(5.2,3.2),(6.75,3.2),(6.65,3.02),(6.15,2.78),(5.80,2.38),(5.64,1.9),(5.66,1.3),(5.84,.68),(6.18,.16),(6.68,-.18),(7.25,-.36),(7.75,-.36),(8.2,-.25),(8.6,-.20),(9.0,-.26),(9.5,-.36),(10.2,-.35),(10.68,-.26),(10.95,-.02),(11.08,.38),(11.30,1.2),(11.52,2.0),(11.50,2.42),(11.28,2.78),(10.9,3.0),(10.75,3.2)]
    k.plate('guard',curve(out+inn),-.81,.81,c=.09,sharp=45)
    k.zone='metal';k.mat='steel'
    tr=[(7.42,3.2),(7.24,2.45),(7.18,1.8),(7.26,1.15),(7.50,.60),(7.88,.18),(8.35,-.01),(8.76,-.04),(8.78,.16),(8.44,.32),(8.10,.68),(7.82,1.2),(7.70,1.78),(7.76,2.38),(8.02,2.88),(8.3,3.2)]
    k.plate('trigger',curve(tr),-.42,.42,c=.10,sharp=50)
    k.plate('catch',[(4.85,.02),(5.22,.26),(5.50,.22),(6.02,-.05),(6.02,-.48),(5.25,-.60),(4.75,-.50)],-1.08,1.08,c=.09,last=2)
    # controls
    k.turn('pinA',[(1.5,.43),(1.68,.43),(1.735,.37)],(-.44,0,4.04),(0,-1,0),n=16,caps=(0,1),last=1,sharp=60)
    k.turn('pinB',[(1.5,.39),(1.67,.39),(1.72,.33)],(8.89,0,4.01),(0,-1,0),n=16,caps=(0,1),last=1,sharp=60)
    st=[(6.6,3.36)]+arc(8.93,3.95,.72,-95,95,9)+[(7.3,4.60),(6.6,4.52)]
    k.plate('stop',st,1.58,1.835,c=(0,.05),caps=(0,1),last=2)
    lv=lambda x,y,a,b,c:[(x,1.55,b),(x,y-c,b),(x,y,b-c),(x,y,a+c),(x,y-c,a),(x,1.55,a)]
    k.loft('stoplever',[lv(7.35,1.80,3.32,4.56,.1),lv(6.62,2.19,3.36,4.52,.16),lv(4.32,2.10,3.52,4.44,.16),lv(3.95,1.92,3.58,4.36,.1)],closed=False,caps=(0,1),sharp=30,last=3,keep=[None,None,[0,1,2,3,4,5],[0,2,3,5]])
    k.turn('stoppin',[(1.8,.41),(2.0,.41),(2.055,.35)],(8.9,0,4.01),(0,1,0),n=16,caps=(0,1),last=1,sharp=60)
    sf=arc(-.46,4.08,.62,90,270,9)+[(.6,3.50),(1.45,3.62),(2.0,3.85),(2.0,4.35),(1.5,4.55),(.6,4.70)]
    k.plate('safety',sf,1.55,2.07,c=(0,.05),caps=(0,1),last=2)
    k.loft('safetywing',[lv(-.02,2.06,3.60,4.50,.03),lv(.80,2.56,3.68,4.46,.14),lv(2.20,2.56,3.88,4.30,.11),lv(2.56,2.02,3.88,4.28,.06)],closed=False,caps=(1,1),sharp=30,keep=[None,None,[0,1,2,3,4,5],[0,2,3,5]])
    # ================================================= barrel and suppressor
    c0=(0,0,A)
    k.turn('barrel',[(18.62,1.04),(19.02,1.04),(19.04,.85),(19.17,.85),(19.19,1.0),(19.31,1.0),(19.34,1.12),(19.88,1.12)],c0,X,n=20,sharp=45)
    KX=[19.84,19.86,19.94,22.22,22.27];N=32;kx=lambda x:lerp(x,KX,range(5));an=lambda t:((t)%360)/360*N
    fl=[]
    def flute(t,x0,x1,w,key):
        r=1.81;da=math.degrees(w/r)/1;c=[(x0+.18,-1),(x1-.18,-1),(x1,-.55),(x1,.55),(x1-.18,1),(x0+.18,1),(x0,.55),(x0,-.55)]
        def to(p,m):d=p-np.array((p[0],0,A));return np.array((p[0],0,A))+d*(1.68/np.linalg.norm(d))
        b=an(t);return dict(pts=[(kx(x),b+u*da/360*N) for x,u in c],to=to,floor=True,key=key,last=0)
    # angles of turn(): 0 = -Y side for +X axis, 90 = top
    for t in(90,52,128,270,232,308):fl.append(flute(t,20.02,22.12,.29,'flute'))
    for t in(20,160,340,200):fl.append(flute(t if t!=340 else 340,20.02,20.66,.25,'fluteS'))
    k.turn('knob',[(KX[0],1.0),(KX[1],1.70),(KX[2],1.81),(KX[3],1.81),(KX[4],1.72)],c0,X,n=N,holes=fl,sharp=60,start=0)
    for q,nm in SIDES:
        k.box('pad'+nm,20.72,22.22,*sd(q,1.6,1.985),5.95,6.79,c=(.08,0) if q<0 else (0,.08),caps=(1,0) if q<0 else (0,1),last=2)
        k.turn('ringpin'+nm,[(1.8,.19),(1.955,.19),(1.99,.13)],(22.79,0,6.22),(0,q,0),n=10,caps=(0,1),last=0,share='ringpin',capshare='ringpin',sharp=60)
    k.turn('collar',[(22.24,1.60),(22.25,1.86),(22.31,1.92),(23.34,1.92),(23.40,1.86),(23.41,1.6)],c0,X,n=N,sharp=60,levels=[1,2,3,3,1,3])
    k.zone='suppressor';k.mat='alu'
    k.turn('tube',[(23.30,1.80),(33.92,1.80),(33.98,1.745),(34.06,1.745),(34.12,1.80),(34.28,1.80),(34.41,1.70),(34.46,1.52)],c0,X,n=N,sharp=62,levels=[3,1,0,0,1,2,3,3])
    t_=np.radians(np.arange(N)*360/N)
    k.loft('tubeface',[[(x,r*math.cos(a),A+r*math.sin(a)) for a in t_] for x,r in((34.46,1.52),(34.46,.95),(34.36,.76),(34.22,.67))],sharp=80,inward=True,keep=[None,list(range(0,33,2)),list(range(0,33,4)),list(range(0,33,8))],levels=[3,3,1,3])
    k.w=.5;k.loft('bore',[[(x,.67*math.cos(a),A+.67*math.sin(a)) for a in t_[::2]] for x in(34.22,30.9)],inward=True,keep=[None,list(range(0,17,2)),list(range(0,17,2)),list(range(0,17,4))],last=3)
    k.plate('borend',[(.68*math.cos(a),A+.68*math.sin(a)) for a in t_[::4]],30.85,30.9,ax='x',c=0,caps=(0,1),rim=.3,last=3);k.w=1.
    # ================================================= magazine base: the only part that moves
    k.obj='mag';k.zone='mag';k.mat='polymer'
    g0=G[0][:,:2];zb=lambda x:-7.40-.178*(x+2.66)
    def mg(t,dx,ins=0,dz=0):
        r=[]
        for x,y in g0:
            w=max(0,(x-2.2)/1.38);y1=math.copysign(max(0,abs(y)-ins-.03*t),y);x1=x+dx*min(1,w*1.15)-(ins if x>1 else -ins)*min(1,abs(x-.5)/2);r.append((x1,y1,(1-t)*CUT+t*(zb(x1)+dz)))
        return r
    k.loft('mag',[mg(0,0),mg(.3,.02),mg(.50,.12),mg(.66,.38),mg(.74,.48),mg(.93,.50),mg(1.,.44,.05,.0)],caps=(1,1),keep=[None,[0,2,4,5,7,9,11,13,15,17,19,21,23,25,26,28,30],[0,2,5,7,9,12,15,18,21,23,25,28,30],[0,4,9,12,15,18,21,26,30]],levels=[3,0,1,2,0,1,3],sharp=62);k.obj='body'
