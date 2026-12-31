"""What only the VX9 has: grey upper half, black lower half, black trigger, the scales of the grip, pins, words, chips and scratches (cm)."""
import numpy as np,cv2
MATS=dict(        # read on the approved sheets of the game: bare gunmetal above, satin black below, black steel trigger
    alu     =((.040,.040,.045),.45,0.,(.44,.44,.45),.34,1.,.75),
    steel   =((.056,.057,.063),.33,1.,(.42,.42,.43),.26,1.,.80),
    polymer =((.029,.0288,.033),.53,0.,(.075,.075,.080),.44,0.,.55),
    rubber  =((.0165,.0163,.018),.78,0.,(.034,.034,.036),.70,0.,.35),
    gunmetal=((.215,.226,.260),.38,1.,(.52,.52,.54),.25,1.,.60))
SKIN=dict(part=('upperL','upperR'),left=(4.0,13.27,7.5),right=(11.5,13.27,7.5),bands=[(27.0,1.6,'rust'),(29.2,.6,'cream')])
GREY=('upperL','upperR','bumpL','bumpR','stripL','stripR','stripendL','stripendR','railA','railB','rail','guard_L','guard_R','hgL','hgR','earL','earR','ear','mouthL','mouthR','mouth','stripend','clampL','clampR','clamp','floor','brow','guardback','sill','sillL','sillR','linerL','linerR','liner')
TRIGGER=('trigger',)
PANEL=[(.5,2.5),(2.2,2.05),(2.75,1.3),(2.6,0),(1.95,-2),(1.15,-4.2),(0,-4.8),(-1.8,-4.05),(-2.15,-3.4),(-1.7,-1.5),(-.9,.2),(0,2.0)]
SEAM=[(.34,12.9),(.42,12.2),(.62,11.55),(.98,10.85),(1.45,10.2),(2.0,9.72),(2.7,9.32)]
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in lines:
        f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.14)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def dpoly(u,v,pts,closed=True):
    """distance to an outline; inside is positive when it is closed"""
    p=np.array(pts,'f4');q=np.roll(p,-1,0);best=np.full(u.shape,1e9,'f4');ins=np.zeros(u.shape,bool)
    for (a,b),(c,e) in list(zip(p,q))[:None if closed else -1]:
        dx,dy=c-a,e-b;t=np.clip(((u-a)*dx+(v-b)*dy)/(dx*dx+dy*dy),0,1);best=np.minimum(best,np.hypot(u-a-t*dx,v-b-t*dy))
        if closed:ins^=((b>v)!=(e>v))&(u<(c-a)*(v-b)/((e-b) or 1e-9)+a)
    return np.where(ins,best,-best) if closed else best
def scales(u,v,w=.40,h=.27):
    """overlapping scales, the upper row over the lower one: height 0..1 and how close to a border"""
    H=np.zeros(u.shape,'f4');E=np.ones(u.shape,'f4');r0=np.floor(v/h);got=np.zeros(u.shape,bool)
    for k in(1,0,-1):
        r=r0+k;cx=(np.floor(u/w-.5*(r%2))+.5+.5*(r%2))*w;cv_=r*h+h*.9;d=np.hypot((u-cx)/(w*.56),(v-cv_)/(h*1.55));q=(d<1)&(v<cv_+.001)&~got
        H=np.where(q,.35+.65*d**1.5,H);E=np.where(q,1-d,E);got|=q
    return H,np.where(got,E,0)
def paint(c):
    P,N,ss,noise,px,S_=c['P'],c['N'],c['ss'],c['noise'],c['px'],c['S'];x,y,z=[P[...,i] for i in range(3)];rng=np.random.default_rng(9)
    pn=[n.split('/')[0] for n in c['name']];part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(pn) if n in a]);print('parts without colour group:',sorted(set(pn)-set(GREY)-set(TRIGGER)))
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');ny=np.abs(N[...,1]);m=c['id']>=0
    # colours
    t=np.ones((S_,S_,3),'f4');q=part(*GREY,*TRIGGER)&(c['mat']==c['mats'].index('alu'))|part(*TRIGGER);c['mat'][q]=c['mats'].index('gunmetal');t[part(*TRIGGER)]=(.26,.25,.23);c['gloss']=np.where(part('railA','railB','rail'),.10,0).astype('f4');t[part('liner','linerL','linerR','roof')]*=.45;c['tint']=t
    c['grain']=np.where(q,.22,1.).astype('f4')
    c['fine']=np.where(q,.62,1.).astype('f4')
    # the generated picture: only its fine part, and little of it, since the shapes were redrawn
    L=np.log(c['paint']+.004);v=((c['paint']>1e-4)&m).astype('f4');B=lambda a,s:cv2.GaussianBlur(a.astype('f4'),(0,0),s);d=L-B(L*v,.5*px)/np.maximum(B(v,.5*px),1e-3);d=np.clip(d,-1,1)*v
    w=np.full(x.shape,.45,'f4');w[part(*GREY)]=.30;w[part('mag','magstub','stub')]=.55;w[part('can','cone','nut','barrel')]=.5;w[part('frame','tube','pad','web','brace','strut','neck')]=.55;c['hdr']=np.where(part(*GREY)|part('can','nut','barrel','lower'),.12,.4).astype('f4')
    # grip: raised panel with scales, ridges front and back
    g=part('grip');side=g&(ny>.35);dp=dpoly(x,z,PANEL);ax,az=-.36,-.933;al=x*ax+z*az;ac=x*az-z*ax;h,e=scales(ac,-al);i=ss(.05,.11,dp)
    H+=np.where(side,.055*ss(-.035,.05,dp)+.070*h*i-.030*ss(.07,.02,np.abs(dp+.05)),0);ao=np.where(side,(1-.6*i*ss(.20,.02,e))*(1-.45*ss(.08,.02,np.abs(dp+.05))),ao)
    fr=g&~(side&(dp>-.12))&(z<1.7)&(z>-5.0)&(ny<.75);r=np.abs((al/.36)%1-.5)*2;i2=ss(.75,.55,ny)*ss(1.7,1.4,z)*ss(-5.0,-4.7,z);H+=np.where(fr,.035*ss(.15,.5,r)*i2,0);ao=np.where(fr,1-.4*i2*ss(.4,.1,r),ao);w[g]=.1
    # magazine: two long channels, the round-count holes in a clean line, a line over the base
    mg=part('mag');k=mg&(ny>.8);b0=np.array((9.79,-1.62));bd=np.array((-1.44,-8.7));bd/=np.linalg.norm(bd);al=(x-b0[0])*bd[0]+(z-b0[1])*bd[1];ac=(x-b0[0])*-bd[1]+(z-b0[1])*bd[0]
    for a_,w_ in((3.6,.27),):q=ss(w_,w_-.10,np.abs(ac-a_))*ss(.55,.75,al)*ss(8.2,8.0,al);H-=np.where(k,.09*q,0);ao=np.where(k,ao*(1-.55*q),ao)
    for n in range(5):r=np.hypot(ac-.95,al-(1.35+1.55*n));q=ss(.20,.16,r);H+=np.where(k,-.07*q+.012*ss(.06,.02,np.abs(r-.25)),0);ao=np.where(k,ao*(1-.75*q),ao);c['line']=np.where(k,np.maximum(c['line'],.55*ss(.035,.01,np.abs(r-.205))),c['line'])
    up=k&(al<-.2)|part('stub','magstub')&(ny>.8);q=ss(.27,.17,np.abs(ac-3.6))*ss(-.25,-.4,al);H-=np.where(up,.09*q,0);ao=np.where(up,ao*(1-.55*q),ao)
    r=np.abs(((x/.30)%1)-.5)*2;q=part('mag')&(z<-9.4)&(ny>.8)&(al>9.35);H-=np.where(q,.022*ss(.5,.85,r),0);ao=np.where(q,ao*(1-.3*ss(.5,.85,r)),ao)
    # pins and screws: a turned ring, some with a socket
    for names,cx,cz,R,sock in((('pinA','pinAL','pinAR'),3.5,8.5,.32,0),(('pinB','pinBL','pinBR'),5.9,7.55,.32,0),(('pinC','pinCL','pinCR'),7.25,6.35,.38,1),(('pinD','pinDL','pinDR'),2.12,7.36,.28,0),(('pinE','pinEL'),8.94,7.5,.32,0),(('takedown','takedownL','takedownR'),1.5,8.48,.7,0),(('pivot',),17.32,8.36,.56,1),(('bolt',),18.62,8.82,.42,1),(('sknob','sknobAL','sknobAR'),4.72,14.36,.86,0),(('qd','qdL','qdR'),-1.35,8.62,.42,1)):
        k=part(*names)&(ny>.9);r=np.hypot(x-cx,z-cz)
        if names[0] in('sknob','bolt'):r=np.minimum(r,np.hypot(x-cx-(36.42 if names[0]=='sknob' else 1.8),z-cz))   # the drawing is shared
        so=ss(R*.44,R*.38,r)*sock;ri=ss(.035,.012,np.abs(r-R*.74));H+=np.where(k,-.07*so-.02*ri,0);ao=np.where(k,(1-.7*so)*(1-.35*ri),ao);w=np.where(k,.05,w)
        if 'sknob' in names:H-=np.where(k,.06*ss(.09,.06,np.abs((z-cz)*.8+(x-cx-np.where(x>20,36.42,0))*.6))*ss(.6,.52,r),0)
    lo=part('lower')&(ny>.9);near=np.full(x.shape,9.,'f4')
    for cx,cz,R in((3.5,8.5,.5),(5.9,7.55,.5),(7.25,6.35,.55),(2.12,7.36,.45),(8.94,7.5,.5),(1.5,8.48,.95),(4.1,7.05,1.6),(10.1,7.35,.75)):near=np.minimum(near,np.hypot(x-cx,z-cz)-R)
    w=np.where(lo,.45*ss(0,.3,near),w)
    # words, on the flat of the magazine well, left side
    tx=engrave([('VX9',.74),('CAL 9 MM',.36)],2.9,1.5);hh,ww=tx.shape;k=part('lower')&(N[...,1]<-.9);tv=cv2.remap(tx,((x-13.42)*160*1.15).astype('f4'),((8.55-z)*160*1.15).astype('f4'),cv2.INTER_LINEAR,borderValue=0);H-=np.where(k,.034*tv,0);ao=np.where(k,1-.65*tv,ao);w=np.where(k&(x>13.2)&(x<16.2)&(z>6.9)&(z<8.8),0,w)
    # upper receiver: the seam beside the black yoke; the small door on the right
    u=part('upperL','upperR');d_=dpoly(x,z,SEAM,False);q=ss(.05,.015,d_);H-=np.where(u,.035*q,0);ao=np.where(u,ao*(1-.55*q),ao)
    k=part('bumpR')&(ny>.6);q=np.maximum(ss(.035,.012,np.abs(x-14.1)),ss(.04,.012,np.abs(np.maximum(np.abs(x-14.05)-.85,np.abs(z-12.62)-.42))));H-=np.where(k,.03*q,0);ao=np.where(k,ao*(1-.5*q),ao)
    # rubber pad: fine level grooves on the face that meets the shoulder
    k=part('pad')&(N[...,0]<-.55);r=np.abs((z/.62)%1-.5)*2;q=ss(-1.9,-1.6,z)*ss(10.6,10.3,z);H-=np.where(k,.03*ss(.72,.9,r)*q,0);ao=np.where(k,ao*(1-.4*ss(.72,.9,r)*q),ao)
    # suppressor: two rings turned in the tube
    k=part('can')
    for cx in(49.1,57.5):q=ss(.05,.02,np.abs(x-cx));H-=np.where(k,.03*q,0);ao=np.where(k,ao*(1-.45*q),ao)
    # chips and scratches drawn by hand: few and small, more where hands and cloth pass
    ids_=c['id'];bd=np.zeros((S_,S_),'u1');bd[:,1:]|=(ids_[:,1:]!=ids_[:,:-1]);bd[1:]|=(ids_[1:]!=ids_[:-1]);rim=np.exp(-cv2.distanceTransform(1-bd,cv2.DIST_L2,5)/(.22*px))
    use=ss(-.4,1.3,noise(P,4.2,11));chip=ss(2.5,2.75,noise(P,.13,12)+(.25+1.15*rim)*use+.25*noise(P,.5,13));sc=np.zeros((S_,S_),'f4');ids=np.flatnonzero(m.ravel()[::37])*37
    for s0 in rng.choice(ids,1700,replace=False):
        y0,x0=divmod(int(s0),S_);l=px*min(2.6,.25+rng.exponential(.55));a=rng.uniform(0,np.pi);dx,dy=l*np.cos(a)/2,l*np.sin(a)/2;bow=rng.normal(0,.04)*l;pt=np.array([(x0-dx,y0-dy),(x0-dy/l*bow*2,y0+dx/l*bow*2),(x0+dx,y0+dy)])*16
        if use[y0,x0]>rng.uniform(0,.9):cv2.polylines(sc,[pt.astype('i4')],False,float(rng.uniform(.35,1)),1,cv2.LINE_AA,4)
    soft=part('grip','pad');mark=np.where(soft,0,(.95*chip+.55*sc)*np.where(part(*GREY),.6,1));w=np.where(m,w,0)
    c['paint']=np.where(m,np.exp(np.log(.05)+w*d+mark),0).astype('f4');c['hd']=np.ones(x.shape,'f4')
    # borders that sink into another piece are not real edges
    c['wear']=np.where(part('yoke','yk')&(x>.05)|part('neck','bumpL','bumpR','sillL','sillR','sill'),0,1).astype('f4')*np.where(part(*TRIGGER),.35,np.where(part(*GREY),.85,1.1))
    return H,keep,ao
