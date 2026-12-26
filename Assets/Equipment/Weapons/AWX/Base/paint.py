"""What only the AWX has: the relief drawn by hand (cm), where the generated detail is not wanted, and extra corner shade."""
import numpy as np,cv2
# linear colour, roughness, metal | under the worn edge: colour, roughness, metal, amount. The green is the median painted on the HD (hdcol.py), the steel is dark as on the HD
MATS=dict(alu=((.021,.022,.0245),.45,0.,(.44,.44,.45),.34,1.,.75),green=((.071,.078,.053),.60,0.,(.15,.157,.125),.50,0.,.6),glass=((.085,.105,.19),.10,1.,(.085,.105,.19),.10,1.,0.),steel=((.075,.077,.082),.38,1.,(.42,.42,.43),.28,1.,.75))
SKIN=dict(part='chassis',left=(23.5,8.1,19.),right=(43.5,8.1,19.),bands=[(-17.0,2.6,'rust'),(-13.9,.9,'cream'),(46.5,2.6,'rust'),(49.6,.9,'cream')])
def paint(c):
    P,N,ss=c['P'],c['N'],c['ss'];x,y,z=[P[...,i] for i in range(3)];part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(c['name']) if n.split('/')[0] in a])
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');side=np.abs(N[...,1])>.9;W=lambda a,b,t,e=.05:ss(a-e,a+e,t)*ss(b+e,b-e,t)
    def off(q):c['hd']=np.where(q,0,c['hd'])
    def soft(q,v):c['hdr']=np.where(q,v,c['hdr'])
    # zones: one mesh chart holds the grip, the middle and the front of the green stock
    Z=c['zones'].index;ch=part('chassis');zn=c['zone'];zn[ch&(x>27)]=Z('handguard');zn[ch&(z<2.6-.0*x)&(x<1.2)]=Z('grip');zn[ch&(z<1.0)&(x>=1.2)&(x<9.6)]=Z('body')
    green=part('chassis','rear','hook');gs=green&side
    # the generated writing on the receiver and on the left of the bipod goes
    off(part('receiver')&(z<10.2)&(x>12)&(x<26));soft(part('receiver','barrel','chamber','tube','collar'),.25);soft(part('barrel'),0)
    soft(part('muzzleclamp','brake','brakeC','brk'),.4)
    # screws in the green: a sunk ring, a head and a hexagon
    def screw(sd,cx,cz,R,hexa=True,clear=1.5):
        k=gs&(N[...,1]*sd>.7);dx,dz=x-cx,z-cz;r=np.hypot(dx,dz);q=k&(r<R*clear);t=np.arctan2(dz,dx);c['hd'][:]=np.where(k&(r<R*1.9),c['hd']*ss(R*clear,R*1.9,r),c['hd'])
        hx=r*np.cos((t+np.pi/6)%(np.pi/3)-np.pi/6);so=ss(R*.46,R*.38,hx) if hexa else 0*r;ri=ss(.05,.015,np.abs(r-R*1.04))
        H[:]=np.where(q,-.05*ss(R*1.35,R*1.12,r)-.05*ri-.07*so,H);ao[:]=np.where(q,(1-.5*ri)*(1-.65*so),ao);c['line'][:]=np.where(q,np.maximum(c['line'],.75*ss(.05,.015,np.abs(r-R*.9))+.55*ss(.04,.012,np.abs(r-R*1.35))),c['line'])
        c['mat'][q&(r<R)]=c['mats'].index('steel')
    for a in((1,23.3,4.25,.52),(1,10.0,4.4,.5),(1,35.1,5.15,.52),(1,45.6,5.2,.52),(1,-3.3,-5.6,.55),(-1,-3.3,-5.6,.55),(1,-24.4,-.8,.4)):screw(*a)
    screw(1,3.9,5.0,.24,False);screw(1,-3.3,5.6,.34)
    # eyepiece: ribs of the zoom ring and the fine knurl of the rear edge
    rz=z-15.7;ang=np.arctan2(rz,y)/(2*np.pi);k=part('eyepiece')
    def ribs(q,n,w,h,a=ang,duty=.32):
        t=np.abs((a*n)%1-.5)*2;f=ss(duty-.14,duty+.14,t);H[:]+=np.where(q,-h*(1-f)*w,0);ao[:]=np.where(q,ao*(1-.55*(1-f)*w),ao);c['line'][:]=np.where(q,np.maximum(c['line'],.62*ss(.18,.05,np.abs(t-duty-.12))*w),c['line'])
    w=W(4.35,6.05,x);off(k&(x>3.6)&(x<6.6));ribs(k&(x>4),24,w,.10)
    w=W(-3.5,-2.62,x,.04)*(np.hypot(y,rz)>2.55);off(k&(x<-1.9));ribs(k&(x<-2.4),44,w,.05,duty=.4)
    for cx in(1.05,):q=k&(np.abs(x-cx)<.2);H-=np.where(q,.03*ss(.05,.02,np.abs(x-cx)),0);ao=np.where(q,ao*(1-.4*ss(.05,.02,np.abs(x-cx))),ao)
    # turrets: knurled edge, turned ring round the dimple
    kt=part('turretT');at=np.arctan2(y,x-15.85)/(2*np.pi);off(kt|part('turretL','turretR'));ribs(kt&(z>18),40,W(19.12,19.95,z,.04),.045,at,.4)
    ks=part('turretL','turretR');as_=np.arctan2(rz,x-15.85)/(2*np.pi);ribs(ks,40,W(4.25,5.05,np.abs(y),.04)*(np.hypot(x-15.85,rz)>2),.045,as_,.4)
    for q,r in((ks&(np.abs(y)>5.2),np.hypot(x-15.85,rz)),(kt&(z>20.6),np.hypot(x-15.85,y))):ri=ss(.05,.015,np.abs(r-1.5));H-=np.where(q,.035*ri,0);ao=np.where(q,ao*(1-.45*ri),ao)
    # the white scale: even ticks, no numbers. Turrets, and both legs of the bipod as on the HD
    tk=np.zeros(x.shape,'f4');t=np.abs((as_*50)%1-.5)*2;tk=np.maximum(tk,ks*ss(.80,.92,t)*W(3.35,3.75,np.abs(y),.02));t=np.abs((at*50)%1-.5)*2
    sl=part('sleeveL','sleeveR');out=ss(.72,.80,np.abs(N[...,1])*np.sign(N[...,1]*y));t=np.abs(((x-46.6)/.27)%1-.5)*2;lg=np.abs(((x-46.6)/1.35)%1-.5)*2;tk=np.maximum(tk,sl*out*ss(.66,.80,t)*W(46.6,53.0,x,.02)*np.where(lg>.8,1,ss(.93,.97,np.abs(N[...,1]))))
    off(sl);soft(sl,0);c['tick']=tk
    # mounts: the split of the ring, and the two halves
    mt=part('mount0','mount1');q=mt&(np.abs(y)>2.3)&(z>14.6)&(z<16.7);s=ss(.09,.045,np.abs(z-15.62));H-=np.where(q,.16*s,0);ao=np.where(q,ao*(1-.8*s),ao);c['line']=np.where(q,np.maximum(c['line'],.7*ss(.05,.015,np.abs(np.abs(z-15.62)-.12))),c['line']);c['dark']=np.where(q,.8*s,c['dark']);off(mt)
    for cx in(10.22,21.5):
        for sd in(-1,1):   # screw of the ring, from above
            q=mt&(N[...,2]>.9)&(np.abs(y)>2.6);r=np.hypot(x-cx,y-sd*3.35);R=.42;hx=ss(.19,.15,r);H-=np.where(q&(r<.7),.06*ss(.05,.015,np.abs(r-R))+.09*hx,0);ao=np.where(q&(r<.7),ao*(1-.5*ss(.05,.015,np.abs(r-R)))*(1-.7*hx),ao);c['mat'][q&(r<R)]=c['mats'].index('steel')
    for nm,R in(('mknob',1.1),('mscrew',.62)):
        q=part(*[nm+i for i in'01'])
        off(q)
        for cx in(10.22,21.5):
            r=np.hypot(x-cx,z-11.95);k_=q&(r<1.5);a=np.arctan2(z-11.95,x-cx)/(2*np.pi)
            if nm=='mknob':ribs(k_&(np.abs(N[...,1])<.5),22,1.,.05,a,.4)
            else:s=ss(.07,.04,np.abs(z-11.95))*(np.abs(N[...,1])>.8);H-=np.where(k_,.07*s,0);ao=np.where(k_,ao*(1-.6*s),ao)
    # receiver: the long step under the rail, drawn straight
    q=part('receiver')&side;s=ss(.045,.015,np.abs(z-9.62));H-=np.where(q&(x<26),.03*s,0);ao=np.where(q,ao*(1-.4*s),ao)
    # cheek piece: the two half-moon cuts are dark
    c['dark']=np.where(part('moonL-23','moonL-14','moonR-23','moonR-14'),1,c['dark']);off(part('moonL-23','moonL-14','moonR-23','moonR-14','cheek'))
    # hinge pin, bipod plates
    q=part('bsideL','bsideR')&side;soft(q,.35);off(q)
    for cx,cz,R in((46.2,.75,.62),(45.5,-1.25,.2),(47.0,-1.25,.2)):r=np.hypot(x-cx,z-cz);H+=np.where(q,.05*ss(R,R*.8,r)-.04*ss(.06,.02,np.abs(r-R*1.1))-(.07*ss(R*.4,R*.3,r)),0);ao=np.where(q,ao*(1-.45*ss(.07,.02,np.abs(r-R*1.1)))*(1-.5*ss(R*.4,R*.3,r)),ao)
    off(part('strapL','strapR','bitop','roller','foot','centre','fin','bclampL','bclampR','bpinL','bpinR','studL','studR','clampL','clampR','stub','stubtop','brakebore'))
    # rings on the end of the feet, as on the HD
    q=part('foot')&(np.abs(N[...,0])>.9)&(x>62.5);r=np.hypot(y+3.77,z-1.35);H-=np.where(q,.10*ss(.8,.6,r)*ss(.42,.55,r)+.03*ss(.05,.02,np.abs(r-1.3)),0);ao=np.where(q,ao*(1-.45*ss(.85,.6,r)*ss(.35,.55,r)),ao)
    # butt: level grooves on the rubber
    q=part('pad')&(N[...,0]<-.8);t=np.abs((z/.6)%1-.5)*2;w=W(-6.0,7.7,z,.1)*ss(.82,.97,-N[...,0]);H+=np.where(q,.045*(ss(.14,.42,t)-1)*w,0);ao=np.where(q,ao*(1-.45*(1-ss(.1,.4,t))*w),ao)
    # push button of the stock
    q=part('button')&side;r=np.hypot(x+20.1,z-5.2);off(q);H-=np.where(q,.08*ss(.45,.35,r)+.02*ss(.05,.02,np.abs(r-.7)),0);ao=np.where(q,ao*(1-.5*ss(.45,.35,r)),ao)
    # the piece of the magazine that stays in the weapon: plain walls, dark inside
    q=part('stub','stubtop');inn=q&((np.abs(y)<1.6)&(x>11.02)&(x<21.08));c['ao'][q]=np.where(inn,.25,.8)[q];c['g'][q]=0
    q=part(*['brk'+w+s+o for w in'01' for s in'tb' for o in'lr']);ao=np.where(q&(np.hypot(y,z-9.25)<1.5),ao*.45,ao)
    # melted waves of the generated model on the nuts of the rings and round the turrets
    q=part('mknob0','mknob1','mscrew0','mscrew1','saddle');c['g'][q]*=.15;keep=np.where(q,.4,keep)
    # soft bends of the scope and of the receiver do not wear like an edge
    c['wear']=np.where(part('tube','eyepiece'),np.where((x>31)&(x<33),.80,np.where((x>-1.9)&(x<4.0)|(x>23)&(x<26),0,.92)),np.where(part('receiver'),.88,np.where(part('mag','padL','padR'),.90,1.))).astype('f4')
    # glass is clean
    gl=part('glassF','glassR');off(gl);c['wear']=np.where(gl,0,c['wear']);keep[gl]=0
    # details of the green that only the HD relief knows stay: ovals, recess of the clamp
    keep=np.where(gs&(N[...,1]<0)&(x<-18)&(z>3)&(z<7),.8,keep)
    # white paint of the scale
    tint=np.ones(x.shape+(3,),'f4');tint*=(1+14*tk*(.75+.25*np.clip(c['noise'](P,.25,3),-1,1)))[...,None];c['tint']=tint
    return H,keep,ao
