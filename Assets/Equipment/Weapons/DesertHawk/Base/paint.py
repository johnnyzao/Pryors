"""What only the Desert Hawk has: its own approved steel and black rubber, and the relief drawn by hand (cm), read on the HD."""
import numpy as np,cv2
MATS=dict(        # linear colour, roughness, metal | under the worn edge. Colours measured on the approved HD
    alu   =((.300,.314,.340),.235,1.,(.50,.51,.53),.20,1.,.70),     # brushed steel of the slide, barrel, frame and magazine base
    steel =((.050,.052,.056),.42,0.,(.36,.36,.37),.32,1.,.70),     # blued steel of levers, sights, hammer, trigger and pins
    rubber=((.0215,.0215,.0235),.56,0.,(.050,.050,.052),.46,0.,.45))
SKIN=dict(part=('armL','armR'),metal=True,left=(12.4,5.52,2.0),right=(14.4,5.52,2.0),bands=[(12.3,1.5,'rust'),(13.8,.5,'cream')])
RIBS=[(3.28,7.15),(2.755,7.15),(2.23,7.15),(1.705,7.15),(1.18,7.15),(.655,8.05),(.13,5.68),(-.395,5.76),(-.92,5.86),(-1.445,5.96),(-1.97,6.02),(-2.495,6.22)]
SAFE=[(-1.5,7.6),(-2.1,7.3),(-2.2,6.9),(-2.0,6.35),(-1.6,6.15),(-1.25,6.12),(.2,5.85),(.45,5.84),(.6,5.95),(.74,6.3),(.76,7.2),(.6,7.5),(.3,7.6)]
def dist(u,v,pts,close=False):          # distance in cm to a drawn line
    pts=[np.array(p,float) for p in pts];d=np.full(u.shape,9.,'f4')
    for a,b in zip(pts,pts[1:]+(pts[:1] if close else [])):
        if a is b:continue
        e=b-a;t=np.clip(((u-a[0])*e[0]+(v-a[1])*e[1])/(e@e),0,1);d=np.minimum(d,np.hypot(u-a[0]-t*e[0],v-a[1]-t*e[1]))
    return d
def inside(u,v,pts):                    # signed distance, + inside
    k=np.zeros(u.shape,bool);n=len(pts)
    for i in range(n):
        (x0,y0),(x1,y1)=pts[i],pts[(i+1)%n]
        if y0!=y1:k^=((y0>v)!=(y1>v))&(u<(x1-x0)*(v-y0)/(y1-y0)+x0)
    d=dist(u,v,pts,True);return np.where(k,d,-d)
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];nm=c['name'];part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(nm) if n.split('/')[0] in a])
    m=c['id']>=0;H=np.zeros(m.shape,'f4');keep=np.zeros(m.shape,'f4');ao=np.ones(m.shape,'f4');gl=np.zeros(m.shape,'f4');alu=(c['mat']==c['mats'].index('alu'))&m;ST=c['mats'].index('steel');LR=lambda n:(n+'L',n+'R')
    c['hd']=np.where(alu,.8,.6).astype('f4');c['hdr']=np.zeros(m.shape,'f4')
    def cut(k,d,w,depth,shade=.6,bright=0.):      # a groove w cm to each side of the line d=0
        g=ss(w,w*.35,np.abs(d));H[k]-=depth*g;ao[k]*=1-shade*g;c['hd'][k]*=1-ss(w*4,w*2,np.abs(d))
        if bright:c['line'][k]=np.maximum(c['line'][k],bright*ss(w*.6,0,np.abs(np.abs(d)-w*1.5)))
    # brushed steel: very fine lines along the weapon, long soft changes of gloss, a few thin scratches of use
    p=P[alu];q=p*np.array((.022,1,1),'f4');b=noise(q,.075,11);b2=noise(q,.20,12);H[alu]+=.00045*b+.0008*b2;gl[alu]+=.022*np.clip(b,-2,2)+.030*np.clip(noise(p*np.array((.3,1,1),'f4'),1.6,13),-2,2)
    for i,(ax,az,size) in enumerate(((.92,.38,.55),(.80,-.60,.8),(.35,.94,.7))):
        r=np.stack([(p[:,0]*ax+p[:,2]*az)*.06,p[:,1]*.4,-p[:,0]*az+p[:,2]*ax],-1);n=np.abs(noise(r,size,20+i));on=ss(.9,1.5,noise(p,1.5,30+i));s=ss(.022,.004,n)*on;H[alu]-=.0012*s;c['line'][alu]=np.maximum(c['line'][alu],.62*s)
    # ---- slide
    k=part('slide')&(np.abs(N[...,1])>.8);x,z=P[k][:,0],P[k][:,2];s=x-.228*(z-4.5);top=np.where(s>.80,7.2,8.0)
    f=np.minimum(np.minimum(s+2.95,3.66-s),np.minimum(z-4.5,top-z));sf=inside(x,z,SAFE);f=np.where((s<.5)&(z>5.6),np.minimum(f,-sf-.02),f)
    i=ss(-.01,.02,f)*(s>-3);H[k]-=.028*i;ao[k]*=1-.20*i;gl[k]+=.10*i;cut(k,np.where(s>-3.2,f,9),.028,.02,.55)
    for b_,t in RIBS:
        d=np.where((z<t+.03)&(z>4.45),np.abs(s-b_),9);rib=ss(.115,.09,d);H[k]+=.05*rib;gl[k]-=.10*rib;ao[k]*=1-.50*ss(.075,.02,np.abs(d-.145));c['hd'][k]*=ss(.2,.3,d);ao[k]=np.where(rib>.5,1,ao[k])
    cut(k,np.where(sf>-.14,sf+.04,9),.05,0,.65);a=np.where(k)
    q=sf>.05;c['mat'][a[0][q],a[1][q]]=ST       # under the lever: the lightest level shows it as dark steel
    k=part('safeplate'+'L','safeplateR')&(np.abs(N[...,1])>.8);x,z=P[k][:,0],P[k][:,2];r=np.hypot(x+.35,z-6.15);dot=ss(.115,.095,r);H[k]+=.02*ss(.12,.05,r);cut(k,r-.135,.03,.015,.6)
    c['tint']=np.ones((*m.shape,3),'f4');c['tint'][k]=1+dot[:,None]*(np.array((3.6,.42,.36),'f4')-1);r=np.hypot(x-.37,z-6.25);cut(k,r-.17,.035,.02,.7,.6)
    k=part(*LR('safeknob'))&(np.abs(N[...,1])>.9);x,z=P[k][:,0]+1.56,P[k][:,2]-6.91;u,v=x*.59-z*.81,x*.81+z*.59;cut(k,np.where(np.abs(u)<.34,v,9),.055,.05,.85,.7)
    k=part(*LR('safety'))&(np.abs(N[...,1])>.9);cut(k,np.hypot(P[k][:,0]+1.56,P[k][:,2]-6.91)-.45,.04,.02,.7)
    k=part(*LR('slideback'));y,z=np.abs(P[k][:,1]),P[k][:,2];cut(k,dist(y,z,[(.5,6.1),(1.42,6.1),(1.42,5.6),(1.62,5.45),(1.68,4.9),(1.36,4.9),(1.36,4.3)]),.026,.035,.8,.6)
    # ---- barrel and frame
    k=part('barrel','bar');cut(k,P[k][:,0]-7.95,.026,.03,.75,.55)
    k=part('dust');cut(k,P[k][:,0]-10.05,.02,.015,.5)
    k=part('core')&(np.abs(N[...,1])>.9);x,z=P[k][:,0],P[k][:,2];a=np.where(k)
    for cx,cz,R,both in((7.3,3.18,.36,1),(2.88,.85,.33,1),(3.9,3.7,.15,0)):
        r=np.hypot(x-cx,z-cz);sd=np.ones(len(r),bool) if both else P[k][:,1]<0;cut(k,np.where(sd,r-R-.02,9),.04,.01,.6);q=(r<R-.05)&sd;c['mat'][a[0][q],a[1][q]]=ST
    k=part(*LR('pinfront'),*LR('pinrear'))&(np.abs(N[...,1])>.9);x,z=P[k][:,0],P[k][:,2];r=np.where(x>5,np.hypot(x-7.3,z-3.18),np.hypot(x-2.88,z-.85));gl[k]+=.03*np.sin(r*70);cut(k,r-.19,.014,.008,.35)
    k=part('stoppivotR')&(N[...,1]>.9);cut(k,np.hypot(P[k][:,0]-3.9,P[k][:,2]-3.7)-.13,.025,.015,.6)
    k=part('stoppad');z=P[k][:,2];cut(k,np.abs(((z-3.55)/.11)%1-.5)*.11,.018,.018,.45)
    # ---- sights, hammer, bore
    k=part('rearsight')&(N[...,0]<-.8);y,z=np.abs(P[k][:,1]),P[k][:,2];r=np.hypot(y-.52,z-8.97);H[k]+=.03*ss(.12,.03,r);cut(k,r-.14,.03,.012,.55);c['line'][k]=np.maximum(c['line'][k],.62*ss(.10,.04,r))
    k=part('hammer')&(N[...,0]<-.5);y,z=P[k][:,1],P[k][:,2];r=np.hypot(y,z-5.05);r=np.where(z<5.6,r,9);H[k]+=.05*ss(.19,.05,r);cut(k,r-.21,.03,.015,.6)
    k=part('hammer')&(P[...,0]<-3.9)&(P[...,2]>7.0);cut(k,np.abs(((P[k][:,0]*.6+P[k][:,2]*.8)/.14)%1-.5)*.14,.022,.012,.3)       # the thumb needs a grip here
    k=part('bore','boreend');c['mat'][k]=ST;c['dark'][k]=np.where(part('boreend')[k],1,ss(20.45,19.5,P[k][:,0]));c['hd'][k]=0
    # ---- grip: two pads of fine scales with a clean border, a plain round badge, the screw and the seams at the back
    k=part('grip');x,y,z=P[k].T;G=np.abs(N[k][:,1])>.22;cx,cz=-.2,-1.0;r=np.hypot(x-cx,z-cz)
    d=np.maximum(inside(x,z,[(-.3,2.4),(1.9,2.38),(2.0,2.2),(1.75,.9),(.3,-.2),(-1.1,-1.15),(-2.4,-2.05),(-2.5,-1.95),(-1.55,1.65),(-1.1,2.1)]),
                 inside(x,z,[(1.45,-.4),(.75,-.9),(-.6,-1.85),(-2.9,-3.35),(-3.1,-4.2),(-3.0,-4.7),(-1,-4.5),(.55,-4.72),(.75,-4.6)]));d=np.where(G,np.minimum(d,r-1.0),-9)
    c['hd'][k]=np.where(d>-.15,0,.6);i=ss(.02,.07,d);v=z/.125;u=x/.17+.5*(np.floor(v)%2);sc=np.minimum(1,np.hypot((u%1-.5)*1.05,(v%1-.42)*.9)*2);H[k]+=i*(.018+.022*(1-sc**2));ao[k]*=1-.42*i*ss(.62,.98,sc);gl[k]+=.10*i;cut(k,d,.03,.022,.6)
    r=np.where(G,r,9);cut(k,r-.83,.055,.045,.75,.6);j=ss(.80,.70,r);H[k]-=.012*j;gl[k]-=.12*j;c['hd'][k]*=1-ss(1.0,.9,r)
    r=np.where(G,np.hypot(x+2.8,z+2.65),9);H[k]-=.06*ss(.27,.22,r);cut(k,r-.28,.035,.02,.7,.6);a=np.where(k);q=r<.21;c['mat'][a[0][q],a[1][q]]=ST;u=(x+2.8)*.5+(z+2.65)*.87;cut(k,np.where(r<.17,u,9),.035,.03,.8,.6)
    q=(N[k][:,0]<0)&(z<1.15)&(z>-5.05);cut(k,np.where(q,np.abs(y)-1.12,9),.022,.022,.6)
    c['gloss']=gl.astype('f4');c['wear']=np.where(part('bore','boreend','slideface'),0,np.where(part(*[f'rib{e}{i}' for e in 'LR' for i in range(12)]),.75,.9))
    c['fine']=np.where(alu,.15,.6).astype('f4');return H,keep,ao
