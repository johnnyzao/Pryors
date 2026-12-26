"""What only the MK4-A has: the relief drawn by hand (cm), where the generated detail is not wanted, and extra corner shade."""
import numpy as np,cv2
def MAGAX(c,sl,q):   # the channels run along the magazine: average along the sheet axis that follows z
    z=np.where(q[sl],c['P'][sl][...,2],np.nan)
    with np.errstate(all='ignore'):return 1 if np.nanstd(np.nanmean(z,axis=0))>np.nanstd(np.nanmean(z,axis=1)) else 0
def engrave(lines,w,h,k=160):
    from PIL import Image,ImageDraw,ImageFont
    im=Image.new('L',(int(w*k),int(h*k)));d=ImageDraw.Draw(im);y=0
    for t,s in zip(lines,(.62,.40,.27)):
        f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k));d.text((4,y),t,font=f,fill=255);y+=int((s+.14)*k)
    return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.5)
def paint(c):
    P,N,ss=c['P'],c['N'],c['ss'];x,y,z=[P[...,i] for i in range(3)];nm=np.array(c['name']+['']);part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(c['name']) if n.split('/')[0] in a])
    H=np.zeros(x.shape,'f4');keep=np.where(part('heel','lever','flange'),1,0).astype('f4');ao=np.ones(x.shape,'f4')
    # grip: the panel painted on the HD, redrawn with a clean border and even points
    S_=c['S'];L=c['paint'];px=c['px'];pan=np.zeros((S_,S_),'u1');gi=[i for i,n in enumerate(c['name']) if n=='grip/skin'][0];x0,y0,ww,hh=cv2.boundingRect((c['id']==gi).astype('u1'))
    for e in([(.103,.171),(.69,.171),(.774,.308),(.70,.367),(.11,.36)],[(.116,.626),(.70,.626),(.764,.655),(.69,.827),(.103,.827)]):   # fractions of the chart, from the picture of bake_colour.py
        cv2.fillPoly(pan,[np.array([(x0+u*ww,y0+(1-v)*hh) for u,v in e]).astype('i4')],1)
    pan=cv2.morphologyEx(pan,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.5*px),)*2))
    d=(cv2.distanceTransform(pan,cv2.DIST_L2,5)-cv2.distanceTransform(1-pan,cv2.DIST_L2,5))/px;yy,xx=np.mgrid[0:S_,0:S_]/px;f=lambda a:np.abs((a/.24)%1-.5)*2
    pt=np.minimum(f(xx+.58*yy),f(xx-.58*yy));i=ss(.10,.16,d);H+=np.where(part('grip'),.045*ss(.05,.75,pt)*i-.03*ss(.09,.03,np.abs(d-.03)),0);ao=np.where(part('grip'),(1-.4*i*(1-ss(0,.6,pt)))*(1-.45*ss(.10,.03,np.abs(d-.03))),ao)
    c['hd']=np.where(part('grip')&(d>-.12),0,c['hd'])
    hg=c['zone']==c['zones'].index('handguard');c['hd']=np.where(hg,.42,c['hd']);c['hdr']=np.where(hg,.35,np.where(c['zone']==c['zones'].index('metal'),0,c['hdr']))   # the HD smears the rails and dents the barrel
    # magazine: the dark channels painted on the HD become real relief, straight along the magazine
    for n_,nm_ in enumerate(c['name']):
        if nm_ not in('mag/skin','magstub/skin'):continue
        q=c['id']==n_;r,k=np.where(q.any(1))[0],np.where(q.any(0))[0];sl=np.s_[r[0]:r[-1]+1,k[0]:k[-1]+1];w=np.where(q[sl],L[sl],np.nan);ax=MAGAX(c,sl,q)
        with np.errstate(all='ignore'):v=np.nan_to_num(np.nanmedian(w,axis=ax,keepdims=True),nan=.1)
        v=cv2.GaussianBlur(v,(0,0),.015*px);ch=ss(.0125,.0075,v);ch=np.broadcast_to(ch,w.shape)*q[sl];H[sl]-=.14*ch;ao[sl]*=1-.7*ch;c['dark'][sl]=ch;ed=np.abs(np.gradient(ch,axis=1-ax))*px;ed=cv2.GaussianBlur(ed.astype('f4'),(0,0),.012*px);ed=np.roll(ed,0);c['line'][sl]=np.where(q[sl],np.maximum(c['line'][sl],.95*ss(.8,3.5,ed)*(ch<.6)),c['line'][sl]);c['hd'][sl]=np.where(q[sl],(1-ss(.2,.9,ed))*(1-ch),c['hd'][sl]);print(nm_,'channels over',round(float(ch.mean()),2),'levels',np.percentile(v,[5,25,50,75,95]).round(4))
    # heads of pins and screws: a turned ring and a socket
    for names,cx,cz,R in((('pinrear',),3.0,10.42,.6),(('pinfront',),21.15,10.52,.48),(('clampscrew',),7.4,17.42,.45),(('sscrew',),5.17,17.88,.45),(('knob',),5.13,20.35,.72)):
        k=part(*names)&(np.abs(N[...,1])>.9);r=np.hypot(x-cx,z-cz);c['hd']=np.where(k,0,c['hd']);so=ss(R*.42,R*.36,r);ri=ss(.035,.012,np.abs(r-R*.72));H+=np.where(k,-.06*so-.02*ri,0);ao=np.where(k,(1-.7*so)*(1-.35*ri),ao)
    for sd,cx,cz,R in((-1,16.47,9.02,.2),(-1,9.1,8.0,.17),(1,8.48,8.5,.2)):   # small pins of the lower body
        k=part('lower','well')&(N[...,1]*sd>.9);r=np.hypot(x-cx,z-cz);c['hd']=np.where(k&(r<.85),ss(.65,.85,r),c['hd']);H+=np.where(k,.03*ss(R*.8,R*.55,r)-.03*ss(.05,.015,np.abs(r-R)),0);ao=np.where(k,1-.5*ss(.06,.015,np.abs(r-R)),ao)
    # grip lines on both sides of the lower body, straight; the wavy ones of the HD go
    zone=(x>7.7)&(x<11.4)&(z>9.7)&(z<11.35)&part('lower')&(np.abs(N[...,1])>.9);left=N[...,1]<0;c['hd']=np.where((x>6.6)&(x<11.9)&(z>9.55)&(z<11.55)&part('lower')&(np.abs(N[...,1])>.9),0,c['hd'])
    tx=engrave(['MK4-A','CAL 5.56 MM'],3.5,1.75);u=(10.30-x)/3.0;v_=(11.38-z)/1.50;hh_,ww_=tx.shape;tv=cv2.remap(tx,(u*ww_).astype('f4'),(v_*hh_).astype('f4'),cv2.INTER_LINEAR,borderValue=0);q=part('lower')&(N[...,1]>.9);H-=np.where(q,.022*tv,0);ao=np.where(q,1-.45*tv,ao);c['line']=np.where(q,.0,c['line']);zone=zone&left;keep=np.where(zone,0,keep);t=np.abs(((z-9.85)/.27)%1-.5)*2;ln=ss(.45,.8,t)*ss(8.0,8.2,x)*ss(11.15,10.95,x)*ss(9.8,9.86,z)*ss(11.24,11.18,z);H-=np.where(zone,.03*ln,0);ao=np.where(zone,1-.3*ln,ao)
    # bolt in the port: a small panel of points, as painted on the HD
    k=part('upper')&(np.abs(y+1.33)<.12)&(np.abs(N[...,1])>.95);t=np.minimum(np.abs((x/.22)%1-.5),np.abs((z/.22)%1-.5))*2;i=ss(11.85,11.95,x)*ss(14.8,14.7,x)*ss(13.2,13.3,z)*ss(14.4,14.3,z);H+=np.where(k,.02*ss(.1,.6,t)*i,0);ao=np.where(k,ao*(1-.35*i*(1-ss(.1,.6,t))),ao)
    # barrel nut: rings all around, as on the HD
    k=part('delta');r=np.abs(((x-22.05)/.30)%1-.5)*2;w=ss(22.02,22.08,x)*ss(23.90,23.84,x);H+=np.where(k,-.055*ss(.45,.85,r)*w,0);ao=np.where(k,1-.55*w*ss(.45,.85,r),ao);c['line']=np.where(k,.75*w*ss(.30,.40,r)*ss(.56,.46,r),c['line'])
    # ejection port: the raised frame around the opening
    for i_,n_ in enumerate(c['name']):
        if n_!='upper/skin':continue
        q=(c['id']==i_)
        near_=(x>10.2)&(x<19.4)&(z>12.0)&(z<15.4)&(y<0);r0,r1=np.where((q&near_).any(1))[0][[0,-1]];k0,k1=np.where((q&near_).any(0))[0][[0,-1]];sl=np.s_[r0:r1+1,k0:k1+1];d=cv2.distanceTransform(q[sl].astype('u1'),cv2.DIST_L2,5)/px
        lab,L_,st,_=cv2.connectedComponentsWithStats((~q[sl]).astype('u1'));big=[j for j in range(1,lab) if st[j,4]>6*px*px]
        ins=np.isin(L_,big);d=cv2.distanceTransform((~ins).astype('u1'),cv2.DIST_L2,5)/px;d=np.where(near_[sl],d,9);f_=ss(.46,.38,d)*q[sl];H[sl]+=.05*f_;c['line'][sl]=np.maximum(c['line'][sl],.8*ss(.05,.02,np.abs(d-.40))*q[sl]);ao[sl]*=1-.4*ss(.10,.02,np.abs(d-.50))*q[sl];print('port openings',len(big),st[big,4]/px/px)
    # rubber end of the stock: level grooves
    k=part('butt','buttpad','pad')&(np.abs(N[...,0])>.8);r=np.abs((z/.55)%1-.5)*2;H+=np.where(k,.035*ss(.12,.4,r),0);ao=np.where(k,1-.4*(1-ss(.1,.4,r)),ao)
    # ribs of the magazine and rings of the tube: real relief, made straight along its own direction
    for nm_ in('buffer',):
        for i,n in enumerate(c['name']):
            if n.split('/')[0]!=nm_:continue
            q=c['id']==i;r,k=np.where(q.any(1))[0],np.where(q.any(0))[0]
            if len(r)<40 or len(k)<40:continue
            sl=np.s_[r[0]:r[-1]+1,k[0]:k[-1]+1];G=np.where(q[sl][...,None],c['g'][sl],np.nan);best=None
            for ax in(0,1):
                with np.errstate(all='ignore'):M=np.nan_to_num(np.nanmean(G,axis=ax,keepdims=True))
                M[...,1-ax if ax==0 else 0]=0   # only the slope across the rib
                if best is None or np.abs(M).mean()>np.abs(best).mean():best=M
            c['g'][sl]=np.where(q[sl][...,None],np.broadcast_to(best,G.shape)*1.3,c['g'][sl]);keep[q]=1
    # the bolt seen through the port is bare steel
    c['mat'][part('upper')&(np.abs(y+1.33)<.12)&(np.abs(N[...,1])>.95)]=c['mats'].index('steel')
    c['wear']=np.where(part('lower')&(x<2.75),0,1)   # the plate runs into the neck here: not a real edge
    return H,keep,ao
