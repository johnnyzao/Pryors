"""What only the R880 has: walnut and blued steel, the relief drawn by hand (cm) and what is kept from the HD."""
import numpy as np,cv2
MATS=dict(        # linear colour, roughness, metal | under the worn edge. Colours read on the HD
    blued=((.058,.060,.067),.36,.80,(.42,.42,.43),.30,.95,.70),
    wood =((.088,.0300,.0165),.40,0.,(.230,.115,.056),.60,0.,.42))
SKIN=dict(part='receiver',left=(11.3,2.75,7.4),right=(21.2,1.2,5.0),bands=[(41.,3.2,'rust'),(45.,1.1,'cream')])
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in lines:f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.14)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def line(x,z,p):
    d=np.full(x.shape,9.,'f4')
    for (a,b),(c,e) in zip(p,p[1:]):
        u,v=c-a,e-b;t=np.clip(((x-a)*u+(z-b)*v)/(u*u+v*v),0,1);d=np.minimum(d,np.hypot(x-a-t*u,z-b-t*v))
    return d
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];x,y,z=[P[...,i] for i in range(3)];nm=c['name']
    part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.split('/')[0] in a]);chart=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n in a]);mat=lambda n:c['mat']==c['mats'].index(n)
    H=np.zeros(x.shape,'f4');keep=np.zeros(x.shape,'f4');ao=np.ones(x.shape,'f4');flat=np.abs(N[...,1])>.9
    def cut(k,d,w,deep,shade=.5):
        nonlocal H,ao
        q=ss(w,w*.35,d)*k;H-=deep*q;ao=ao*(1-shade*q)
    # ---- what the HD gives: chips and scratches yes, melted relief no
    wood=mat('wood');c['hd']=np.where(wood,.35,np.where(part('barrel','tube','ring','cap'),.45,np.where(mat('blued'),.8,.8)));c['hdr']=np.where(wood,.25,np.where(part('barrel','tube','ring','bars','cap','collar'),0,.45))
    # ---- walnut: long grain, dark veins and fine pores along the weapon, varnish a little worn
    q=np.stack([x*.055+.02*z,y,z+.055*x+.10*np.sin(x*.21)],-1)          # the grain follows the slope of the stock
    broad=noise(q,1.5,11);vein=noise(q,.55,12);fine=noise(q*(1.8,1,1),.20,13);pore=ss(1.15,2.0,noise(q*(3.2,1,1),.13,14))
    ring_=np.sin((z+.5*np.abs(y)+.055*x+.42*broad)*5.2+1.3*vein);g=.20*broad+.17*vein+.12*fine+.13*ring_-.42*pore
    t=np.exp(np.clip(g,-1.,.75));tint=np.ones(x.shape+(3,),'f4');red=np.clip(broad*.10+.05*vein,-.25,.25)
    tint[wood]=np.stack([t,t*(1+.45*red),t*(1+.7*red)],-1)[wood];c['gloss']=np.where(wood,.035*fine+.10*pore+.03*vein,0).astype('f4');H-=np.where(wood,.006*pore+.0016*np.clip(-fine,0,2),0)
    # inlaid block of the stock beside the receiver
    k=part('stock')&(np.abs(N[...,1])>.55);cut(k,line(x,z,[(1.85,2.2),(-.12,1.68),(.48,-2.35)]),.075,.05,.55)
    # ---- receiver
    r=part('receiver','tang')&flat;L,R=r&(y<0),r&(y>0)
    cut(R,line(x,z,[(17.55,1.62),(17.05,.36),(15.45,.32),(14.62,-1.15)]),.05,.03);cut(L,line(x,z,[(15.9,1.85),(17.35,1.85),(17.62,1.5),(17.62,.55),(17.3,.2),(15.5,.25),(14.75,-.95)]),.05,.03)
    cut(r,line(x,z,[(10.6,-.58),(12.1,-.55),(12.1,-1.1)]),.04,.022)
    tx=engrave([('R880',.80),('CAL 12',.44)],3.3,1.6);h_,w_=tx.shape;u,v=(x-18.9)/3.3,(3.05-z)/1.6
    tv=cv2.remap(tx,(u*w_).astype('f4'),(v*h_).astype('f4'),cv2.INTER_LINEAR,borderValue=0)*L;H-=.022*tv;ao=ao*(1-.45*tv);c['hd']=np.where(L&(u>-.05)&(u<1.05)&(v>-.05)&(v<1.05),.4,c['hd'])
    # raised frame around the ejection port
    k=chart('receiver/skin')&(y>0);a,b=np.abs(x-17.265)-(4.615-.95),np.abs(z-3.185)-(1.535-.95);d=np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-.95
    f=ss(.27,.21,d)*k;H+=.045*f;ao=ao*(1-.4*ss(.09,.02,np.abs(d-.30))*k);c['line']=np.maximum(c['line'],.75*ss(.05,.015,np.abs(d-.20))*k)
    c['dark'][chart('receiver/portf','receiver/port')|part('boltface')]=.75
    # bolt: screw of the extractor and the slot at the back
    k=part('bolt');e=np.hypot(x-19.45,z-3.42);H+=np.where(k,-.05*ss(.12,.09,e)-.03*ss(.05,.015,np.abs(e-.27)),0);ao=np.where(k,(1-.7*ss(.12,.09,e))*(1-.5*ss(.05,.015,np.abs(e-.27))),ao)
    s=np.maximum(np.abs(x-13.6)-.45,np.abs(z-3.2)-.14);i=ss(.03,-.02,s)*k;H-=.06*i;ao=ao*(1-.75*i);cut(k,np.abs(z-2.3)+9*((x<13.9)|(x>20.6)),.05,.03)
    # ---- pins: a turned rim and a round socket
    for i,(cx,cz,rr) in enumerate(((5.74,2.65,.6),(3.84,-1.08,.6),(9.24,-.55,.52))):
        k=part(f'pin{i}')&flat;e=np.hypot(x-cx,z-cz);so=ss(rr*.60,rr*.50,e);H-=np.where(k,.06*so-.03*ss(rr*.30,rr*.05,e),0);ao=np.where(k,(1-.45*ss(rr*.62,rr*.5,e)*ss(rr*.30,rr*.48,e))*(1-.2*so),ao);c['hd']=np.where(k,.25,c['hd']);c['line']=np.maximum(c['line'],.8*ss(.05,.015,np.abs(e-rr*.64))*k)
        k=part('side'+'LR'[0],'sideR')&flat;ao=ao*np.where(k,1-.5*ss(rr+.12,rr,e),1)
    k=part('cscrew')&flat;e=np.hypot(x-60.82,z-1.58);sl=ss(.085,.055,np.abs(x-60.82))*ss(.36,.32,e);H-=np.where(k,.06*sl,0);ao=np.where(k,1-.7*sl,ao);c['hd']=np.where(k,.2,c['hd'])
    # ---- tube: ridges of the nut, key slot, hole of the sling stud
    k=part('collar');a=np.arctan2(y,z+.37)/np.pi*20;ri=ss(.30,.42,np.abs(a%1-.5))*ss(51.18,51.28,x)*ss(52.5,52.4,x)*k*(np.hypot(y,z+.37)>2.08);H-=.045*ri;ao=ao*(1-.5*ri);c['line']=np.maximum(c['line'],.45*k*ss(.36,.30,np.abs(a%1-.5))*ss(.20,.27,np.abs(a%1-.5))*ss(51.2,51.3,x)*ss(52.48,52.38,x))
    k=part('tube');s=np.maximum(np.abs(x-53.3)-.8,np.abs(z-.27)-.17);cut(k,np.abs(s),.045,.03)
    k=part('stud')&flat;e=np.hypot(x-60.75,z+2.78);i=ss(.33,.28,e)*k;H-=.05*i;ao=ao*(1-.6*i);c['dark']=np.maximum(c['dark'],.8*i);c['line']=np.maximum(c['line'],.7*ss(.05,.015,np.abs(e-.36))*k)
    # ---- brass bead of the front sight, on the side the player sees
    k=part('sight');tint[k]=(1.75,1.15,.45)      # the blade is brass, as in the approved weapon
    k=part('sight')&(np.abs(y)<.17)&(x<67.4)&(z>6.2)&(z<6.8);tint[k]=(3.4,2.05,.55);c['hd']=np.where(k,0,c['hd'])
    # ---- rubber pad: level grooves on the back, open slots on the sides
    k=chart('pad/cap0');rr=np.abs((z/.62)%1-.5)*2;H+=np.where(k,.04*ss(.12,.4,rr),0);ao=np.where(k,1-.45*(1-ss(.1,.4,rr)),ao);c['hd']=np.where(part('pad','spacer'),.45,c['hd'])
    c['dark'][chart('pad/slot','pad/slotf')]=.7
    # ---- inside of the barrel and of the tube
    c['dark'][part('boreend')|(part('barrel')&(np.hypot(y,z-3.43)<.86))]=1;c['dark'][part('capend')|(part('cap')&(np.hypot(y,z+.37)<.6))]=.6
    c['tint']=tint;c['wear']=np.where(part('stock')&((x>1.2)|(x<-23.)),.2,1.)
    return H,keep,ao
