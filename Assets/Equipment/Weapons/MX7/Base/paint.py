"""What only the MX7 has: light alloy, black steel and blue trigger, the relief drawn by hand (cm) and what is kept from the HD."""
import numpy as np,cv2
MATS=dict(        # linear colour, roughness, metal | under the worn edge. Colours read on the approved HD
    alloy     =((.360,.368,.385),.42,1.,(.62,.62,.63),.30,1.,.55),
    steelblack=((.026,.027,.030),.43,0.,(.30,.30,.31),.33,1.,.60),
    trigger   =((.052,.080,.150),.40,0.,(.30,.33,.38),.36,1.,.45))
SKIN=dict(part=('coverL','coverR'),metal=True,left=(-6.6,8.62,6.2),right=(-.4,8.62,6.2),bands=[(15.2,2.0,'rust'),(17.4,.7,'cream')])
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in lines:f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.12)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def box(x,z,x0,x1,z0,z1,r):
    """distance to a box with round corners: negative inside"""
    u,v=np.abs(x-(x0+x1)/2)-(x1-x0)/2+r,np.abs(z-(z0+z1)/2)-(z1-z0)/2+r;return np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)-r
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];x,y,z=[P[...,i] for i in range(3)];nm=c['name'];ay=np.abs(y)
    part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.split('/')[0].rstrip('LR') in a or n.split('/')[0] in a]);chart=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n in a]);M=c['mats'].index
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');side=np.abs(N[...,1])>.8
    def cut(k,d,deep,shade=.5,soft=.05,dark=0.):
        """sinks what is inside d<0"""
        nonlocal H,ao
        q=ss(soft/2,-soft/2,d)*k;H-=deep*q;ao=ao*(1-shade*q)
        if dark:c['dark']=np.maximum(c['dark'],dark*q);c['mat'][q>.5]=M('rubber')
    def groove(k,d,w,deep,shade=.5):cut(k,np.abs(d)-w/2,deep,shade,min(.05,w))
    def hush(k,v=0.):c['hd']=np.where(k,np.minimum(c['hd'],v),c['hd']);c['hdr']=np.where(k,np.minimum(c['hdr'],v),c['hdr'])
    # ---- from the HD: chips and scratches yes, melted relief no
    mat=c['mat'];alloy=mat==M('alloy');c['hd']=np.where(alloy,.8,.75).astype('f4');c['hdr']=np.where(part('grip','barrel','can0','can1','can2','can3','crown','toprail','siderail','botrail','tip0','tip1'),.1,.4).astype('f4')
    hush(part('frontear','frontsight','rearsight','rearwide','peep','frontpost','tip0','tip1','tipL0','tipL1','tipR0','tipR1','catchA','catchB','catchbar','hood','hoodback','frame','shoulder'),.22);hush(part('can0'));hush(part('can1')&(x<33)&(z>6.8))
    c['fine']=np.where(alloy,.3,1.).astype('f4');c['gloss']=np.where(alloy,-.75*(.045*noise(P,2.6,4)+.03*noise(P,6,2)),0).astype('f4')   # a satin plate, without clouds
    # ---- grip: rubber panels let into the alloy frame
    g=part('grip');xs=np.interp(z,[-6,-4,-2,0,1.4,2.2,3.3],[-2.02,-2.2,-2.25,-2.0,-1.6,-1.55,-1.55]).astype('f4')
    A=np.maximum(box(x,z,-1.24,6.,-5.92,1.33,.14),-box(x,z,.90,9.,-.06,9.,.12))          # side and front, open for the button
    B=np.maximum(np.maximum(x-xs+.10,z-3.7),-5.92-z);C=np.maximum(box(x,z,-3.2,1.68,1.72,3.10,.14),-9);D=np.minimum(A,np.minimum(B,C));rub=g&(D<0);c['mat'][rub]=M('rubber');hush(g&(D<.12));hush(g,.5)
    groove(g,D,.05,.03,.55)
    u=x+.9*ay+.05*noise(P,.9,31);v=z+.05*noise(P,.9,32);row=np.floor(v/.17);t=np.hypot(((u/.36+.5*(row%2))%1-.5)*2/.92,((v/.17)%1-.5)*2/.86);i=ss(-.03,-.10,np.minimum(A,C))*g;bump=ss(1.,.45,t)          # small scales, as the HD
    H+=.030*bump*i;ao=ao*(1-.40*i*(1-bump))
    s=np.abs(((z+.75*x+.30*ay)/.25)%1-.5)*2;j=ss(-.03,-.10,B)*g*(1-ss(0,-.05,C));H-=.034*ss(.45,.85,s)*j;ao=ao*(1-.42*ss(.45,.85,s)*j)
    cut(g&side,box(x,z,-1.80,-1.38,-3.15,-1.70,.15),.07,.85,.05,.9)                        # small window in the frame
    # ---- receiver
    k=part('beam')&side;d=np.hypot(x+3.37,z-4.25);hush(k&(d<.6));cut(k,d-.24,.06,.6,.05);cut(k,d-.12,.06,.6,.04,.8);groove(k,d-.31,.03,.012,.3)
    k=part('side')&side;hush(k&(x>5.5)&(x<7.6)&(z>6.2)&(z<7.4));cut(k,box(x,z,6.05,6.72,6.72,7.00,.05),.10,.9,.04,1.)
    k=part('safety')&side;d=np.hypot(x-.42,z-4.6);hush(k&(d<.55));groove(k,d-.44,.05,.02,.5)
    tx=engrave([('MX7',.80)],2.6,1.0);hh,ww=tx.shape;k=part('beam')&side
    for q,x0 in((-1,-11.6),(1,-9.0)):
        k_=k&(N[...,1]*q>.8);a=(x-x0)/2.6 if q<0 else (x0-x)/2.6;tv=cv2.remap(tx,(a*ww).astype('f4'),((5.32-z)/1.0*hh).astype('f4'),cv2.INTER_AREA,borderValue=0)*k_;H-=.020*tv;ao=ao*(1-.5*tv);c['hd']=np.where(tv>.02,0,c['hd'])
    # ---- cover: the alloy neck shows above it in front
    c['mat'][part('cover')&(z>10.72)&(x>-4.9)]=M('alloy')
    # ---- heads of bolts and screws
    k=part('bolt');d=np.min([np.hypot(x-a,z-b) for a,b in((-13.25,8.4),(-7.46,8.2),(-12.93,5.4))],0);hush(k);face=np.abs(N[...,1])>.8;cut(k&face,d-.19,.10,.85,.05,.9);groove(k&face,d-.34,.04,.02,.4)
    k=part('selector');d=np.hypot(x-.42,z-4.6);hush(k);cut(k&side,box(x,z,.36,.48,4.35,4.85,.05),.05,.7)
    k=part('hinge')&side;d=np.hypot(x+15.55,z-6);hush(k);cut(k,d-.17,.06,.7,.05,.6)
    k=part('railscrew')&side;d=np.minimum(np.hypot(x-11.52,z-6.42),np.hypot(x-19.86,z-6.42));hush(k);cut(k,d-.11,.05,.8,.04,.8)
    k=part('sightscrew')&side;hush(k)
    # ---- rails: the cuts in the middle of two teeth and at both ends
    k=(part('siderail','tip0','tip1','tipL0','tipL1','tipR0','tipR1'))&side
    for a,b in((14.82,15.38),(18.14,18.66)):cut(k,box(x,z,a,b,6.02,6.82,.10),.07,.65,.06)
    for a,b in((10.0,11.1),(20.22,22.)):cut(k,box(x,z,a,b,6.10,6.74,.18),.05,.45,.06)
    k=chart('railtail/skin')&(N[...,2]>.7);cut(k,box(x,y,-12.0,-10.75,-.18,.18,.12),.07,.6,.06)
    # ---- suppressor: slit, small hole and grip points of the release
    k=part('can0');cut(k&(ay>1.5),box(x,z,24.2,25.45,6.50,6.62,.05),.06,.8,.04,.7);d=np.hypot(x-28.,z-5.05);cut(k&(ay>.8),d-.13,.07,.8,.05,.8)
    k=part('pinch')&side;hush(k);f=lambda a:np.abs((a/.21)%1-.5)*2;pt=np.minimum(f(x-25.5+.7*z),f(x-25.5-.7*z));i=ss(-.05,-.12,box(x,z,25.52,27.24,5.93,7.1,.14))*k;H+=.045*ss(.1,.7,pt)*i;ao=ao*(1-.45*i*(1-ss(.1,.6,pt)))
    k=part('can1');r=np.minimum(np.abs(x-28.95),np.abs(x-38.45));groove(k,r,.06,.025,.45)      # two fine turned lines
    # ---- holographic sight
    k=part('knob')&side;d=np.hypot(x-.93,z-12.95);hush(k);cut(k&(d<.95),box(x,z,.85,1.01,12.2,13.7,.05),.08,.75,.05,.5)
    k=part('clampscrew')&side;a=(x+4.66)*.79+(z-12.55)*.61;b=-(x+4.66)*.61+(z-12.55)*.79;hush(k);cut(k,box(a,b,-.52,.52,-.06,.06,.04),.07,.75,.04,.5)
    k=part('hood')&side;d=np.hypot(x+2.0,z-12.28);hush(k&(d<.4));cut(k,d-.12,.08,.85,.05,.9);groove(k,z-14.02,.05,.02,.4)
    # ---- rubber end of the stock: level grooves; magazine: only fine wear, no smeared seams of the HD
    k=part('pad')&(np.abs(N[...,0])>.8);r=np.abs((z/.50)%1-.5)*2;H-=np.where(k,.035*ss(.45,.15,r),0);ao=np.where(k,1-.4*ss(.45,.15,r),ao)
    k=part('mag','magstub','stub');hush(k,.35);hush(k&(z>-10.5))
    for n in('stub/cap1','mag/cap0'):q=chart(n);c['dark']=np.where(q,1,c['dark']);hush(q)
    # ---- marks of use on the big plates: thin scratches, mostly along the weapon, and small dents. Different on each side
    rg=np.random.default_rng(77)
    for names,n_,x0,x1,z0,z1,tilt,pw in((('cover',),9,-12.5,2.5,6.2,9.6,.10,.70),(('beam',),9,-8.5,.8,3.8,5.6,.2,.76),(('side',),12,3.6,19.5,5.2,10.2,.25,.76),(('mag','magstub'),9,-.9,3.6,-15.6,-7.4,1.5,.70),(('hood','mount'),5,-4.6,1.6,11.6,14.0,.3,.68),(('can1',),7,29.5,38.,5.2,7.8,.15,.70),(('arm',),5,-16.9,-15.8,-3.6,6.5,1.5,.70)):
        k0=part(*names)&(np.abs(N[...,1])>.35);b0=(y<0)
        for q in(True,False):
            k=k0&(b0==q);ii=np.where(k)
            if not len(ii[0]):continue
            px_,pz=x[ii],z[ii];L=np.zeros(len(px_),'f4');D=np.zeros(len(px_),'f4')
            for _ in range(n_):
                a=rg.uniform(x0,x1);b=rg.uniform(z0,z1);l=rg.choice([.7,1.4,2.4,3.6],p=[.3,.3,.25,.15]);t=rg.normal(0,tilt);dx,dz=np.cos(t),np.sin(t);u=(px_-a)*dx+(pz-b)*dz;v=-(px_-a)*dz+(pz-b)*dx-.05*u*u/l;w=rg.uniform(.006,.012)
                L=np.maximum(L,ss(w*1.6,w*.4,np.abs(v))*ss(l/2,.05*l,np.abs(u))*rg.uniform(.82,1.)*pw/.75)
            for _ in range(n_//2):
                a=rg.uniform(x0,x1);b=rg.uniform(z0,z1);D=np.maximum(D,ss(1.,.2,np.hypot((px_-a)/rg.uniform(.03,.08),(pz-b)/rg.uniform(.02,.05))))
            c['line'][ii]=np.maximum(c['line'][ii],L);H[ii]-=.006*L+.018*D
    c['wear']=np.where(part('pad','grip'),.6,1.).astype('f4')
    P[part('can1')]+=(0,9,0)        # last: from here the place only feeds the noise of the wear, which had one lone peak on the tube and left a pale mark
    return H,keep,ao
