"""What only the KA-47 has: enamelled steel, walnut and bakelite, the relief drawn by hand (cm) and what is kept from the original."""
import numpy as np,cv2
MATS=dict(        # linear colour, roughness, metal | under the worn edge
    enamel  =((.0100,.0105,.0122),.41,0.,(.47,.47,.48),.32,1.,.75),
    wood    =((.094,.0385,.0205),.48,0.,(.300,.165,.088),.64,0.,.50),
    bakelite=((.062,.0255,.0165),.45,0.,(.170,.075,.048),.52,0.,.40))
SKIN=dict(part='stock',left=(-23.2,4.1,8.4),right=(-14.8,4.1,8.4),bands=[(33.,2.4,'rust'),(36.2,.9,'cream')])
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in lines:f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.14)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def seg(x,z,a,b):
    u,v=b[0]-a[0],b[1]-a[1];t=np.clip(((x-a[0])*u+(z-a[1])*v)/(u*u+v*v),0,1);return np.hypot(x-a[0]-t*u,z-a[1]-t*v)
def poly(x,z,p,r=0.):
    """signed distance to an outline, negative inside"""
    d=np.full(x.shape,99.,'f4');s=np.zeros(x.shape,bool);n=len(p)
    for i in range(n):
        a,b=p[i],p[(i+1)%n];d=np.minimum(d,seg(x,z,a,b));s^=((a[1]>z)!=(b[1]>z))&(x<(b[0]-a[0])*(z-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
    return np.where(s,-d,d)-r
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];x,y,z=[P[...,i] for i in range(3)];y=y-.09;nm=c['name']
    part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.split('/')[0] in a]);side=lambda s,lim=.9:N[...,1]*s>lim
    c['mat'][part('grip')]=c['mats'].index('bakelite');mat=lambda n:c['mat']==c['mats'].index(n)
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');tint=np.ones(x.shape+(3,),'f4');gloss=np.zeros(x.shape,'f4')
    def sink(k,d,deep,soft,shade,flat=.45):
        """pocket: d<0 inside; soft = width of its wall"""
        nonlocal H,ao
        i=ss(0,-soft,d);H-=np.where(k,deep*i,0);ao*=np.where(k,1-shade*ss(.02,-.06,d)*(.45+.55*ss(-soft*2.2,-soft*.2,d)),1);c['hd']=np.where(k&(d<flat),0,c['hd'])
    def cut(k,d,w,deep,shade=.5):
        nonlocal H,ao
        q=ss(w,w*.35,d)*k;H-=deep*q;ao*=1-shade*q
    wood,bak,en=mat('wood'),mat('bakelite'),mat('enamel')
    # ---- from the original: chips, scratches and stains yes, melted relief no
    starts=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.startswith(a)])
    c['hd']=np.where(wood,.22,np.where(bak,.45,.22)).astype('f4');c['hd']=np.where(part('receiver','sightbase','butt'),.40,c['hd']);c['hd']=np.where(part('trunnion','leverbed','catchblock','lever')|starts('magrib','magbar','crib','rib','rail','bed'),.05,c['hd']).astype('f4')   # most of what the original painted is light
    c['hdr']=np.where(wood|bak,.25,np.where(c['zone']==c['zones'].index('metal'),0,.35)).astype('f4')
    # ---- wood: long grain that opens in arches, dark veins and pores. It follows the slope of the stock and has no seam, because it lives in the weapon
    st=part('stock');sl=np.where(st,.12*np.clip(-x-5,0,22),0);u=np.where(st,x,x+37.);q=np.stack([u*.06,y,z+sl],-1)
    broad=noise(q,1.7,21);vein=noise(q,.5,22);fine=noise(q*(1.6,1,1),.17,23);pore=ss(1.1,1.9,noise(q*(3.4,1,1),.12,24))
    zz=z+sl-np.where(st,2.4,np.where(z>8,9.9,5.2))+.30*broad;arch=np.sqrt((zz*np.where(st,1.,1.15))**2+(np.where(st,x+29.,x-41.)*.17)**2+.04)+.22*np.abs(y)+.34*broad;ring=np.sin(arch*6.2+.8*vein);late=ss(.25,.97,ring)   # arches: the board is cut along the trunk
    g=.20*broad+.14*vein+.11*fine-.46*late-.34*pore+.15;t=np.exp(np.clip(g,-1.05,.7));red=np.clip(.09*broad-.10*late,-.25,.25)
    tint[wood]=np.stack([t,t*(1+.5*red),t*(1+.8*red)],-1)[wood];gloss+=np.where(wood,.035*fine+.10*pore+.03*vein+.03*late,0);H-=np.where(wood,.006*pore+.0018*np.clip(-fine,0,2),0)
    # ---- grip: smooth bakelite with a panel of points on each side
    m=np.exp(.10*noise(P,1.5,31)+.07*noise(P*(1,1,.35),.45,32));tint[bak]=np.stack([m,m,m],-1)[bak]
    d=poly(x,z,[(-1.30,-.95),(.62,-1.10),(-1.98,-8.42),(-3.80,-7.62)],.22);k=part('grip')&(np.abs(N[...,1])>.5);i=ss(-.12,-.18,d);a,b=x*.95+z*.31,z*.95-x*.31;f=lambda q:np.abs((q/.21)%1-.5)*2;pt=np.minimum(f(a+.58*b),f(a-.58*b))
    H+=np.where(k,.032*ss(.05,.75,pt)*i-.045*ss(.07,.02,np.abs(d+.05)),0);ao*=np.where(k,(1-.40*i*(1-ss(0,.6,pt)))*(1-.5*ss(.09,.02,np.abs(d+.05))),1);c['hd']=np.where(k&(d<.15),0,c['hd']);gloss+=np.where(k,.12*i,0)
    # ---- receiver: the pressed dimple over the magazine on both sides, the small slot on the right
    rc=part('receiver');fl=rc&(np.abs(N[...,1])>.9);sink(fl,seg(x,z,(13.25,3.95),(14.95,3.95))-.50,.13,.24,.55);sink(fl&(y<0),seg(x,z,(11.35,5.35),(12.05,5.35))-.21,.07,.08,.75)
    c['hd']=np.where(fl&(z<3.7)&(x>7.6)&(x<11.6),0,c['hd']);sink(part('catchblock')&(np.abs(N[...,1])>.9),seg(x,z,(9.95,.55),(10.65,.55))-.19,-.07,.10,.45)
    tx=engrave([('KA-47',.62),('CAL 7.62 MM',.40)],3.2,1.32);hh,ww=tx.shape;tv=cv2.remap(tx,((19.55-x)/3.0*ww).astype('f4'),((6.30-z)/1.24*hh).astype('f4'),cv2.INTER_LINEAR,borderValue=0);k=rc&side(1);H-=np.where(k,.022*tv,0);ao*=np.where(k,1-.45*tv,1)
    k=part('axisR','axisL')&(np.abs(N[...,1])>.9);r=np.hypot(x-4.42,z-np.where(y<0,2.95,2.9));cut(k,np.maximum(r-.40,0),.10,.10,.6);c['hd']=np.where(k,0,c['hd'])
    k=part('leveraxis')&side(1);r=np.hypot(x-1.08,z-4.7);cut(k,np.abs(r-.36),.05,.03,.4);c['hd']=np.where(k,0,c['hd'])
    k=part('knobR')&side(-1);r=np.hypot(x-15.48,z-7.12);cut(k,np.maximum(np.abs(z-7.12),np.abs(x-15.48)-.36),.09,.06,.65);c['hd']=np.where(k,0,c['hd'])
    k=part('hinge')&(np.abs(N[...,1])>.9);cut(k,np.maximum(np.abs((x-26.36)*.7+(z-11.27)*.7),np.hypot(x-26.36,z-11.27)-.30),.08,.05,.65)
    # ---- bolt carrier in the port: bare steel with its long groove
    k=part('carrier');cut(k,np.abs(z-9.42),.07,.05,.6);cut(k,np.abs(x-12.35),.05,.03,.5);gloss-=np.where(k,.06,0)
    # ---- latch, gas tube, muzzle
    k=part('latch')&(np.abs(N[...,1])>.9);sink(k,seg(x,z,(40.95,9.05),(41.75,9.05))-.15,.08,.09,.8)
    k=part('gas')&(x>40.4)&(x<42.3);cut(k,np.abs(x-40.62),.05,.03,.4);k=part('muzzle')&(x>58.4)&(x<59.93);r=np.abs((x/.22)%1-.5)*2;H+=np.where(k,.018*ss(.1,.9,r),0);ao*=np.where(k,1-.3*(1-ss(0,.6,r)),1)
    # ---- butt plate: fine level grooves against the shoulder
    k=part('butt')&(N[...,0]<-.9);r=np.abs((z/.36)%1-.5)*2;w=ss(.25,.45,2.35-np.abs(y))*ss(6.35,6.1,z)*ss(-4.2,-3.95,z);H-=np.where(k,.022*ss(.55,.85,r)*w,0);ao*=np.where(k,1-.35*ss(.5,.85,r)*w,1);c['hd']=np.where(k,.4,c['hd'])
    # ---- the magazine and its well where they part: a dark mouth with a rim, seen only while reloading
    k=part('mag')&(N[...,2]>.9)&(z>2.2);d=poly(x,y,[(12.4,-1.25),(17.55,-1.25),(17.55,1.25),(12.4,1.25)]);q=k*ss(.02,-.05,d);c['dark']=np.maximum(c['dark'],q);ao*=1-.75*q;H-=np.where(k,.12*ss(0,-.12,d),0)
    k=part('stub')&(N[...,2]<-.9);d=poly(x,y,[(12.0,-1.5),(17.9,-1.5),(17.9,1.5),(12.0,1.5)]);q=k*ss(.02,-.05,d);c['dark']=np.maximum(c['dark'],q);ao*=1-.8*q
    # ---- scratches and small knocks, drawn here because the original has almost none that are not painted light
    def lines(k,n,lo,hi,w,seed,along=None):
        r=np.random.default_rng(seed);S=c['S'];px=c['px'];o=np.zeros((S,S),'u1');f=np.flatnonzero(k[::8,::8]);f=r.choice(f,n);W=k[::8,::8].shape[1]
        for i in f:
            a,b=(i%W)*8+4,(i//W)*8+4;L=r.uniform(lo,hi)*px*r.uniform(.5,1);t=r.uniform(0,np.pi) if r.random()<.35 else r.normal(.5,.22)*np.pi;j=c['id'][b,a];h=r.normal(0,.05)*L;u,v=np.cos(t),np.sin(t);T=np.linspace(-.5,.5,9);q=np.stack([a+u*T*L-v*h*(1-4*T*T),b+v*T*L+u*h*(1-4*T*T)],1);z_=np.zeros((1,),'u1')
            x0,y0=np.maximum(q.min(0).astype(int)-6,0);x1,y1=np.minimum(q.max(0).astype(int)+7,S);m=np.zeros((y1-y0,x1-x0),'u1');cv2.polylines(m,[np.round((q-(x0,y0))*16).astype('i4')],False,int(r.uniform(110,255)),max(1,int(round(w*px))),cv2.LINE_AA,4);g_=o[y0:y1,x0:x1];g_[:]=np.maximum(g_,m*(c['id'][y0:y1,x0:x1]==j))
        return o.astype('f4')/255
    hard=en&part('receiver','cover','mag','sightbase','butt','gasring','sightring','tower','catchblock','guard')|starts('rail');deep=lines(hard,150,.25,1.5,.018,41);thin=lines(hard,700,.3,2.4,.012,42);st_=lines(mat('steel')&(c['zone']==c['zones'].index('metal')),160,.2,1.6,.014,43);nick=lines(wood|bak,110,.15,1.3,.02,44)
    H-=.004*deep+.0015*thin+.005*nick;c['line']=np.maximum(c['line'],.95*deep*ss(-.6,.6,noise(P,.5,45)));gloss+=-.10*thin+.07*st_;tint*=(1+.30*thin*en+.25*nick*wood-.25*nick*bak)[...,None]
    c['ao'][part('handle','handlefoot')]=.92;c['ao'][part('borecap')]=.05;c['dark'][part('borecap')]=1
    # the panel edges of the wood are worn a little less than the steel, and what touches other parts is not worn
    c['tint']=tint;c['gloss']=gloss;c['wear']=np.where(part('trunnion','sightcore','carrier'),.3,np.where(wood,.8,1.)).astype('f4')
    return H,keep,ao
