"""What only the GR-12 has: the light alloy of the receiver, the black trigger, the relief drawn by hand (cm) and what is kept from the HD."""
import numpy as np,cv2
MATS=dict(        # linear colour, roughness, metal | under the worn edge. Colours read on the HD
    alu   =((.0245,.0245,.0285),.46,0.,(.46,.46,.47),.36,1.,.75),
    polymer=((.0145,.0148,.0172),.60,0.,(.062,.062,.066),.50,0.,.65),
    rubber=((.0115,.0115,.0125),.84,0.,(.028,.028,.029),.78,0.,.35),
    silver=((.290,.305,.335),.37,.58,(.50,.51,.53),.24,1.,.70),
    blue  =((.030,.030,.032),.42,0.,(.30,.30,.31),.36,.6,.45))
SKIN=dict(part=('sideL','sideR'),metal=True,left=(2.0,12.18,5.4),right=(7.4,12.18,5.4),bands=[(43.,2.6,'rust'),(46.6,1.,'cream')])
T=np.radians(8.6);DA=np.array((np.cos(T),0,np.sin(T)),'f4');DU=np.array((-np.sin(T),0,np.cos(T)),'f4')
PANEL=[(.35,1.05),(2.95,.15),(2.35,-1.6),(.35,-6.95),(-3.25,-6.0),(-2.3,-3.6)]
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in lines:f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.14)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def poly(x,z,p,r):
    """signed distance to a convex outline (inside positive) with corners rounded by r"""
    p=np.array(p,'f4');c=p.mean(0);d=np.full(x.shape,-9.,'f4');o=np.zeros(x.shape,'f4')
    A=[]
    for a,b in zip(p,np.roll(p,-1,0)):
        n=np.array((b[1]-a[1],a[0]-b[0]));n=n/np.linalg.norm(n);n=n if n@(c-a)<0 else -n;A.append((x-a[0])*n[0]+(z-a[1])*n[1]+r)
    A=np.stack(A);out=np.sqrt((np.maximum(A,0)**2).sum(0));return r-(out+np.minimum(A.max(0),0))
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];x,y,z=[P[...,i] for i in range(3)];nm=c['name']
    part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.split('/')[0] in a]);chart=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n in a]);mat=lambda n:c['mat']==c['mats'].index(n)
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');flat=np.abs(N[...,1])>.9
    silver=mat('silver')
    # ---- what the HD gives: chips and scratches yes, melted relief no
    c['hd']=np.where(silver,.75,np.where(c['zone']==c['zones'].index('handguard'),.5,.8)).astype('f4');c['hdr']=np.where(silver,.25,np.where(part('barrel','gastube','muzzle','gasplug','barrelnut'),0,.4)).astype('f4');c['hd'][part('muzzle')]=.15
    px=c['px'];pt=c['paint'];have=pt>1e-4;wrong=(have&((silver&(pt<.16))|(~silver&(pt>.16)))).astype('u1');wrong=cv2.morphologyEx(wrong,cv2.MORPH_OPEN,np.ones((3,3)))   # where the HD shows the neighbour's colour
    wrong=cv2.dilate(wrong,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.24*px)|1,)*2)).astype(bool);c['hd']=np.where(wrong,0,c['hd'])
    def cut(k,d,w,deep,shade=.5,line=0.):
        nonlocal H,ao
        q=ss(w,w*.35,d)*k;H-=deep*q;ao=ao*(1-shade*q)
        if line:c['line']=np.maximum(c['line'],line*ss(w*1.9,w*1.25,d)*ss(w*.8,w*1.1,d)*k)
    # ---- receiver: brushed along the weapon, a long line on each side, two small screws
    q=np.stack([x*.05,y,z],-1);br=noise(q,.10,21)*.6+noise(q,.26,22)*.5;t=np.exp(np.clip(.045*br,-.2,.2));tint=np.ones(x.shape+(3,),'f4');tint[silver]=np.repeat(t[silver][:,None],3,1);c['tint']=tint;c['gloss']=np.where(silver,.014*br,0).astype('f4');H-=np.where(silver,.0005*br,0)
    k=chart('top/skin');cut(k&(x>-1.2)&(x<33.4)&((y<0)|(x<21.6)),np.abs(z-13.38),.05,.035,.45,.5)
    k=part('sideL','sideR')&(z<9.8)
    for sd,cx in((-1,1.6),(1,1.75)):
        e=np.hypot(x-cx,z-9.1);q_=k&(N[...,1]*sd>.6);so=ss(.12,.08,e);H+=np.where(q_,.02*ss(.24,.20,e)-.05*so-.03*ss(.05,.015,np.abs(e-.29)),0);ao=np.where(q_,(1-.7*so)*(1-.5*ss(.07,.015,np.abs(e-.29))),ao);c['hd']=np.where(q_&(e<.5),.2,c['hd'])
    tx=engrave([('GR-12',.74),('CAL 12',.42)],3.4,1.5);h_,w_=tx.shape;L=part('sideL')&flat;u,v=(x-15.0)/3.4,(12.2-z)/1.5
    tv=cv2.remap(tx,(u*w_).astype('f4'),(v*h_).astype('f4'),cv2.INTER_LINEAR,borderValue=0)*L;H-=.022*tv;ao=ao*(1-.45*tv);c['tint']*=(1-.55*tv)[...,None]
    c['tint']=np.where((i:=ss(.0,.13,poly(x,z,PANEL,.55))*part('grip')*(np.abs(N[...,1])>.55))[...,None]>0,1-.30*i[...,None],c['tint'])
    # use: thin scratches along and across the bare alloy, few and uneven, the same on no two sides
    rg=np.random.default_rng(12);bx,by,bz=[np.where(silver,q_,99.) for q_ in(x,y,z)];bare=silver&(np.abs(N[...,1])>.6)
    for j in range(64):
        cx,cz=rg.uniform(-1.5,33.5),rg.choice([rg.uniform(8.6,12.5),rg.uniform(12.7,14.6)]);a_=rg.normal(0,.35) if j%4 else rg.uniform(-1.3,1.3);l_=rg.gamma(2.,.55)+.25;sd=1 if j%2 else -1
        ix=np.nonzero((np.abs(bx-cx)<l_+.1)&(np.abs(bz-cz)<l_+.1)&(by*sd>0)&(by<90));dx,dz=x[ix]-cx,z[ix]-cz;t_=dx*np.cos(a_)+dz*np.sin(a_);n_=np.abs(-dx*np.sin(a_)+dz*np.cos(a_)+.03*np.sin(t_*2.+j));w_=rg.uniform(.012,.024);m_=ss(w_*1.8,w_*.5,n_)*ss(l_,l_*.55,np.abs(t_))*bare[ix]*rg.uniform(.35,1.)
        H[ix]-=.006*m_;c['tint'][ix]*=(1+(.55 if j%3 else -.45)*m_)[...,None];c['gloss'][ix]+=(.10*m_).astype('f4')
    # inside the port and the track: the dark bolt, not the light alloy
    c['mat'][chart('sideR/port','top/track')]=c['mats'].index('alu');c['mat'][chart('sideR/portf','top/trackf')]=c['mats'].index('steel');k=chart('sideR/portf');cut(k,np.abs(z-11.3)+9*((x<15.2)|(x>20.4)),.05,.03);cut(k,np.abs(x-15.1),.05,.03)
    k=chart('top/trackf');tint[k]*=.55
    # ---- grip: the rounded panel of the HD with its scales, clean and even; ridges behind
    g=part('grip');side=g&(np.abs(N[...,1])>.55);d=poly(x,z,PANEL,.55)
    a=np.radians(22.);uu=(x*np.cos(a)-z*np.sin(a));vv=(x*np.sin(a)+z*np.cos(a));tw,th=.42,.20;row=np.floor(vv/th);best=np.full(x.shape,-1.,'f4')
    for r in(0,1,2):   # each scale lies over the one below it
        rw=row+r;cx=(np.floor(uu/tw-.5*(rw%2))+.5+.5*(rw%2))*tw;e=np.hypot(uu-cx,(vv-(rw+.0)*th-.0)*1.0)/(tw*.60);inn=e<1;best=np.where(inn&(best<0),e,best)
    sc=np.clip(best,0,1);i=ss(.06,.13,d)*side;H+=i*(.055*(1-sc**3)+.015*sc)-.035*ss(.075,.02,np.abs(d-.02))*side;ao=ao*(1-.65*i*ss(.62,1.,sc))*(1-.5*ss(.10,.02,np.abs(d-.02))*side)
    c['hd']=np.where(side&(d>-.15),.12,c['hd']);c['hdr']=np.where(g,.2,c['hdr'])
    k=g&(N[...,0]<-.45)&(np.abs(y)<1.75);s=x*np.sin(a)+z*np.cos(a);f=np.abs((s/.33)%1-.5)*2;w=ss(1.0,.8,z)*ss(-6.3,-6.1,z)*ss(1.7,1.5,np.abs(y))*k;H-=.045*ss(.35,.75,f)*w;ao=ao*(1-.45*ss(.4,.85,f)*w);c['hd']=np.where(k,.25,c['hd'])
    k=g&flat;cut(k,np.maximum(np.abs((z+7.35)+.36*(x+1.9))-.10,np.abs(x+1.9)-.75).clip(0),.05,.06,.6)
    # ---- rubber end of the stock: the grooves of the HD, level and clean
    k=chart('butt/cap0');gr=np.zeros(x.shape,'f4')
    for z0,w in((12.5,1.25),(9.6,1.85),(8.05,1.85),(5.85,2.15),(3.7,2.05),(2.4,2.15),(-.8,1.35)):gr=np.maximum(gr,ss(.05,-.05,np.hypot(np.maximum(np.abs(y)-w+.12,0),z-z0)-.16))
    gr=np.maximum(gr,ss(.05,-.05,np.hypot(np.maximum(np.abs(np.abs(y)-2.0)-.38,0),z-11.1)-.13));H-=.10*gr*k;ao=ao*(1-.65*gr*k);c['hd']=np.where(part('butt'),.35,c['hd']);c['hdr']=np.where(part('butt'),.15,c['hdr'])
    # ---- end plate: the slot for the sling
    k=chart('endplate/cap0');e=np.hypot(np.abs(y)-1.75,np.maximum(np.abs(z-8.9)-1.05,0));i=ss(.2,.13,e)*k;H-=.10*i;ao=ao*(1-.75*i);c['dark']=np.maximum(c['dark'],.8*i).astype('f4');c['line']=np.maximum(c['line'],.7*ss(.05,.015,np.abs(e-.24))*k)
    # ---- pins and screws: a turned ring and a socket
    def head(names,cx,cz,R,so=.45,hex_=True,deep=.06):
        nonlocal H,ao
        k=part(*names)&(np.abs(N[...,1])>.8);dx,dz=x-cx,z-cz;e=np.hypot(dx,dz);h=e
        if hex_:t=np.arctan2(dz,dx);h=e*np.cos((t+np.pi/6)%(np.pi/3)-np.pi/6)
        i=ss(R*so,R*so-.05,h) if so else 0*e;ri=ss(.04,.012,np.abs(e-R*.76));H+=np.where(k,-deep*i-.02*ri,0);ao=np.where(k,(1-.75*i)*(1-.4*ri),ao);c['hd']=np.where(k,.2,c['hd'])
        s_=part('sideL','sideR','well','lower','guardshell','tab')&flat;ao=ao*np.where(s_,1-.5*ss(R+.13,R,e),1)
    head(('rivetL','rivetR','rivet0L','rivet0R','rivet'),22.18,11.7,.46);head(('rivet1L','rivet1R'),23.12,9.3,.46)
    head(('tabpinL','tabpinR','rivet2'),-.88,11.35,.47);head(('takedownL','takedownR','takedown'),10.66,5.28,.6,.42);head(('guardboltL','guardboltR','guardbolt'),26.1,10.45,.36,.62);head(('guardpinL','guardpinR','rivet3'),48.22,10.55,.52)
    head(('pin0R',),1.4,7.45,.55,.45);head(('pin1R',),7.08,5.4,.35,.45);head(('pin2R',),3.55,7.32,.28,0,False);head(('leverpin',),-14.85,7.95,.52,.5)
    k=part('selectorL','selectorR')&flat;e=np.hypot(x-3.97,z-6.05);cut(k,np.abs(e-.55),.04,.025,.45);c['hd']=np.where(part('selectorL','selectorR','selectorbarL','selectorbarR'),.35,c['hd'])
    k=part('selectorbarL','selectorbarR')&flat;cut(k,np.abs(np.abs(x-1.75)-.0)+9*(np.abs(z-6.04)>.2),.05,.03)
    # ---- grooves for the finger on the bolt release
    k=part('relup')&flat;f=np.abs((z/.24)%1-.5)*2;w=ss(9.0,9.06,z)*ss(9.9,9.84,z)*ss(10.55,10.62,x)*ss(11.78,11.7,x)*k;H-=.03*ss(.45,.8,f)*w;ao=ao*(1-.4*ss(.45,.8,f)*w)
    # ---- drum: a ring on the lid and three holes for the key
    p=P@DA;u=P@DU+5.15;r=np.hypot(y,u);k=chart('hubcap/cap1');cut(k,np.abs(r-1.35),.05,.03)
    for t in(90,210,330):e=np.hypot(y-.8*np.cos(np.radians(t)),u-.8*np.sin(np.radians(t)));i=ss(.19,.13,e)*k;H-=.07*i;ao=ao*(1-.75*i)
    c['hd']=np.where(k,.3,c['hd'])
    k=part('muzzle');cut(k&(r>-1),np.abs(x-52.0),.05,.03,.4)
    c['dark'][part('bore','gasbore')]=.85
    c['gloss']=c['gloss']-np.where(c['zone']==c['zones'].index('mag'),.12,0).astype('f4')          # the drum shines more than the grip, as on the HD
    k=part('guardinner','barrel','gastube')&(x<48.8);c['tint'][k]*=.38;c['gloss'][k]+=.25;c['hd'][k]=0                       # inside the handguard: in shade, or the slots look lit
    c['wear']=np.where(part('guardshell')&(x<25.2)&(z>11.6),0,np.where(part('drumband','rib','starfront','starrear','hub','hubcross','frame','buttframe'),1.25,1.))   # the corner under the receiver is hidden
    return H,keep,ao.astype('f4')

