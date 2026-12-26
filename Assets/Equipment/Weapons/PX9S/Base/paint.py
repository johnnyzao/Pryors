"""What only the PX9-S has: its blackened steel, and the relief drawn by hand in cm on the weapon itself (not on the sheet)."""
import numpy as np,cv2
MATS=dict(     # colour, roughness, metal | under the worn edge: colour, roughness, metal, amount
    alu    =((.082,.085,.099),.40,1.,(.42,.43,.46),.29,1.,.75),      # slide: blued steel, lighter than the frame as on the HD
    steel  =((.050,.051,.057),.42,1.,(.40,.41,.43),.30,1.,.75),      # sights, trigger, hammer, levers: black steel
    polymer=((.0076,.0079,.0094),.54,0.,(.034,.034,.037),.50,0.,.55),
    bare   =((.165,.174,.195),.34,1.,(.50,.51,.53),.27,1.,.60),      # knob and collar of the suppressor
    black  =((.036,.036,.042),.43,1.,(.34,.35,.37),.31,1.,.70))      # tube of the suppressor
SKIN=dict(metal=True,part='sliderear',left=(4.25,6.40,2.45),right=(6.70,6.40,2.45),bands=[(16.2,1.8,'rust'),(18.0,.6,'cream'),(33.2,1.8,'rust'),(35.0,.6,'cream')],colours=dict(suppressor='24282B'))
def field(poly,u,v,k=90,pad=.6):
    """distance in cm to the outline of a polygon, + inside, at every pixel of the sheet"""
    q=np.array(poly,'f4');lo=q.min(0)-pad;w,h=np.ceil((q.max(0)+pad-lo)*k).astype(int);m=np.zeros((h,w),'u1');cv2.fillPoly(m,[np.round((q-lo)*k*16).astype('i4')],1,cv2.LINE_8,4)
    d=(cv2.distanceTransform(m,cv2.DIST_L2,5)-cv2.distanceTransform(1-m,cv2.DIST_L2,5))/k;return cv2.remap(d,((u-lo[0])*k).astype('f4'),((v-lo[1])*k).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=-pad)
def seg(pts,u,v):
    d=np.full(u.shape,9.,'f4')
    for (a,b),(c,e) in zip(pts,pts[1:]):
        t=np.clip(((u-a)*(c-a)+(v-b)*(e-b))/((c-a)**2+(e-b)**2),0,1);d=np.minimum(d,np.hypot(u-a-t*(c-a),v-b-t*(e-b)))
    return d
box=lambda a,b,c,d,r=.12:[(a+r,b),(c-r,b),(c,b+r),(c,d-r),(c-r,d),(a+r,d),(a,d-r),(a,b+r)]
def text(t,s,k=170):
    from PIL import Image,ImageDraw,ImageFont
    f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',int(s*k*1.38));b=f.getbbox(t);im=Image.new('L',(b[2]-b[0]+8,b[3]-b[1]+8));ImageDraw.Draw(im).text((4-b[0],4-b[1]),t,font=f,fill=255);return cv2.GaussianBlur(np.asarray(im,'f4')/255,(0,0),1.3),k
def paint(c):
    P,N,ss,noise=c['P'],c['N'],c['ss'],c['noise'];x,y,z=[P[...,i] for i in range(3)];nx,ny,nz=[N[...,i] for i in range(3)];sh=x.shape
    names=[n.split('/')[0] for n in c['name']];part=lambda *a:np.isin(c['id'],[i for i,n in enumerate(names) if n in a]);chart=lambda *a:np.isin(c['id'],[i for i,n in enumerate(c['name']) if n in a])
    H=np.zeros(sh,'f4');ao=np.ones(sh,'f4');keep=np.zeros(sh,'f4');gloss=np.zeros(sh,'f4');tint=np.ones((*sh,3),'f4');tri=lambda a:np.abs(a%1-.5)*2;M=c['mats'].index
    def cut(k,d,w,deep,shade=.55):      # a line w wide pressed into the face
        nonlocal H,ao
        q=np.where(k,ss(w/2,w*.18,np.abs(d)),0);H=H-deep*q;ao=ao*(1-shade*q)
    def clean(k,relief=True):
        c['hd']=np.where(k,0,c['hd'])
        if relief:c['hdr']=np.where(k,0,c['hdr'])
    c['mat'][part('knob','collar','hood')]=M('bare');c['mat'][(c['zone']==c['zones'].index('suppressor'))&(c['mat']==M('alu'))]=M('black')
    c['hdr'][:]=.30;slide=part('sliderear','slidefront','slidenose','backL','backR','backT');c['hd']=np.where(slide,.8,c['hd']);c['hd']=np.where(slide,.38,c['hd']);c['hd'][part('tube')]=.2;c['hdr'][slide|part('tube','barrel','collar')]=0
    keep[part('dust','cheek','panel','guard')]=.7;keep[part('frame')&(z<2.0)&(np.abs(ny)>.6)]=.7
    # ------------------------------------------------- grip: border and scales
    out=[(2.82,2.62),(4.64,2.62),(4.79,2.56),(4.84,2.41),(3.05,-4.18),(2.50,-6.14),(2.41,-6.27),(2.28,-6.32),(2.05,-6.32),(1.90,-6.27),(1.77,-6.16),(1.62,-5.98),(1.45,-5.82),(1.20,-5.70),(.93,-5.65),(.62,-5.70),(.36,-5.82),(.18,-5.98),(.05,-6.14),(-.06,-6.26),(-.18,-6.31),(-1.09,-6.32),(-1.26,-6.26),(-1.38,-6.14),(-1.45,-5.82),(-1.41,-5.09),(-1.20,-4.18),(-.95,-3.18),(-.27,-1.),(.14,.05),(.36,.60),(.59,1.09),(1.,1.64),(1.55,2.05),(2.18,2.43),(2.48,2.55)]
    g=part('frame','cheek')&(np.abs(ny)>.45);d=field(out,x,z);wob=.035*noise(P,1.1,3);a,b=(x+.26*z)/.225+wob,z/.120+wob*.8
    f=np.minimum(tri(a*.5+b*.5),tri(a*.5-b*.5));i=np.where(g,ss(.085,.13,d),0);H+=i*(.038*ss(.05,.42,f)-.012);ao*=1-.55*i*(1-ss(.04,.32,f));gloss+=i*(.05-.11*ss(.3,.8,f));tint*=(1+i*(.45*ss(.10,.45,f)-.12))[...,None];cut(g,d,.10,.050,.6);clean(g&(d>-.10));keep[g&(d>-.14)]=0
    # straps: a sunk window with level ribs, front and back
    for k,wd,z0,z1 in((part('frame')&(nx<-.12)&(x<1.2+.26*z),1.27,-6.03,.18),(part('frame')&(nx>.12)&(x>2.+.26*z),1.13,-5.72,-1.20)):
        d=field(box(-wd,z0,wd,z1,.2),y,z);i=np.where(k,ss(0,.05,d),0);r=ss(.22,.62,tri((z-z0)/.35))*ss(.03,.12,d);H+=i*(-.075+.075*r);ao*=1-i*.5*(1-r);cut(k,d+.02,.05,.0,.35);clean(k&(d>-.08));keep[k&(d>-.12)]=0;gloss-=i*r*.05
    keep[part('frame')&((z>1.6)|(z<-6.38))]=0;c['hd'][part('frame')&(z<-6.45)]*=.3
    # front of the trigger guard
    k=part('guard')&(nx>.35)&(z>.2)&(z<2.35);i=np.where(k,ss(.66,.60,np.abs(y))*ss(.24,.32,z)*ss(2.3,2.22,z),0);r=ss(.25,.6,tri(z/.27));H+=i*.055*(r-1);ao*=1-i*.5*(1-r);clean(k);keep[k]=0
    # ------------------------------------------------- small pins, caps and screws
    side=np.abs(ny)>.9
    for sd,cx,cz,R in((-1,-1.12,3.46,.11),(-1,.68,3.68,.11),(-1,-.47,3.06,.10)):
        k=part('frame','cheek')&(ny*sd>.8);r=np.hypot(x-cx,z-cz);clean(k&(r<.24));keep[k&(r<.28)]=0;H+=np.where(k,.02*ss(R,R*.6,r)-.03*ss(.035,.01,np.abs(r-R)),0);ao*=np.where(k,1-.55*ss(.05,.012,np.abs(r-R)),1);c['mat'][k&(r<R)]=M('steel')
    for nm,cx,cz,R in(('pinA',-.44,4.04,.43),('pinB',8.89,4.01,.39),('stoppin',8.9,4.01,.41),('gripinL',-1.49,-6.62,.24),('gripinR',-1.49,-6.62,.24)):
        k=part(nm)&side;r=np.hypot(x-cx,z-cz);clean(k);cut(k,r-R*.66,.05,.018,.35);H+=np.where(k,-.022*ss(R*.6,R*.05,r),0)
        k=part('frame','cheek','panel','stop','plateL')&side&(ny*(1 if nm in('stoppin','gripinR') else -1)>0);clean(k&(r<R+.2));keep[k&(r<R+.25)]=0;cut(k,r-R-.05,.13,.035,.65)
    for q in('sightblockL','sightblockR'):k=part(q)&side;r=np.hypot(x+.465,z-8.28);clean(k);cut(k,r-.17,.05,.03,.5);cut(k&(r<.15),(x+.465)*.8+(z-8.28)*.6,.06,.03,.6)
    k=part('sightscrewL','sightscrewR')&side;clean(k);cut(k&(z<7.98),seg([(.35,7.70),(.82,7.70)],x,z),.07,.035,.6)
    # ------------------------------------------------- slide: notch of the slide stop, name of the weapon
    for sd in(-1,1):
        k=part('slidefront')&(ny*sd>-.2)&(y*sd>1.2)&(z<5.1);d=field(box(10.20,4.40,11.26,4.77,.05),x,z);i=np.where(k,ss(0,.035,d),0);H-=.10*i;ao*=1-.72*i;c['dark']=np.maximum(c['dark'],.85*i);clean(k&(d>-.06))
    def word(k,t,s,x0,ztop,sd,deep=.020):      # stands upright and reads forwards on both sides
        nonlocal H,ao
        im,kk=text(t,s);u=(x-x0)*kk if sd<0 else (x0-x)*kk;v=(ztop-z)*kk;q=np.where(k&(ny*sd>.9),cv2.remap(im,u.astype('f4'),v.astype('f4'),cv2.INTER_LINEAR,borderValue=0),0)
        H-=deep*q;ao*=1-.5*q;c['line'][q>.02]=0;gloss[...]+=.12*q;tint[...]*=(1-.35*q)[...,None]
    word(part('slidefront'),'PX9-S',.42,9.0,6.62,-1);word(part('slidefront'),'CAL 9 MM',.235,9.0,6.10+.01,-1) if 0 else word(part('slidefront'),'CAL 9 MM',.235,11.05,6.435,-1)
    # small plate on the right of the rail
    k=part('dust')&(ny>.8);cut(k,field(box(10.42,3.42,10.94,3.86,.06),x,z),.035,.018,.45)
    # under the rail: long recess
    k=part('dust')&(nz<-.8);d=field(box(13.9,-.55,17.9,.55,.12),x,y);i=np.where(k,ss(0,.05,d),0);H-=.06*i;ao*=1-.45*i*(1-.5*ss(0,.3,d));clean(k&(d>-.08));keep[k&(d>-.1)]=0
    # ------------------------------------------------- controls
    k=part('stoplever')&(ny>.35);i=ss(4.02,4.12,x)*ss(6.05,5.9,x)*k;r=ss(.25,.65,tri((z+.03*(x-4))/.165));H+=.035*i*(r-1);ao*=1-.45*i*(1-r);clean(k&(x<6.3))
    k=part('safetywing')&(ny>.35);i=ss(.86,.94,x)*ss(2.16,2.06,x)*k;r=ss(.25,.65,tri((x+.25*z)/.21));H+=.032*i*(r-1);ao*=1-.45*i*(1-r);clean(k)
    k=part('catch')&(np.abs(ny)<.75);r=ss(.25,.6,tri((x*.55-z)/.17));H+=np.where(k,.03*(r-1),0);ao*=np.where(k,1-.4*(1-r),1)
    k=part('hammer')&(nx<-.15)&(z>6.45);r=ss(.25,.6,tri((z-.6*x)/.17));i=k*ss(6.5,6.6,z);H+=.035*i*(r-1);ao*=1-.45*i*(1-r)
    k=part('trigger')&(nx>.3);r=ss(.3,.7,tri(y/.21));i=k*ss(.40,.34,np.abs(y))*ss(.15,.3,z)*ss(2.7,2.5,z);H+=.018*i*(r-1);ao*=1-.3*i*(1-r)
    k=part('safety')&(ny>.9);clean(k)      # fire and safe marks, as on the HD
    for cz,col,ring in((4.30,(27,26,24),1),(3.86,(22,1.1,.7),0)):
        r=np.hypot((x+.74)*.92,z-cz);q=np.where(k,ss(.115,.095,r)*(ss(.045,.065,r) if ring else 1),0);H-=.012*np.where(k,ss(.12,.10,r),0);m=q>.5;c['mat'][m]=M('polymer');tint[m]=col;c['wear']=np.where(k&(r<.13),0,c['wear'])
    k=part('frame','cheek')&(ny>.6);d=field(box(-1.62,3.99,-1.17,4.13,.06),x,z);clean(k&(d>-.08));keep[k&(d>-.1)]=0;cut(k,d+.02,.05,.03,.6);c['mat'][k&(d>.0)]=M('bare')
    # ------------------------------------------------- suppressor
    k=part('padL','padR')&side;f=np.minimum(tri((x+z)/.15),tri((x-z)/.15));d=field(box(20.80,6.02,22.15,6.72,.03),x,z);i=np.where(k,ss(0,.04,d),0);H+=i*(.035*ss(.05,.7,f)-.02);ao*=1-.5*i*(1-ss(.05,.5,f));clean(k)
    k=part('tube');clean(k&(x<23.9));cut(k,x-23.56,.05,.03,.5);cut(k,x-23.70,.05,.03,.5)
    k=part('collar');cut(k,x-22.45,.035,.02,.4);cut(k,x-23.22,.035,.02,.4)
    # ------------------------------------------------- magazine: the plate is another piece than the heel
    k=part('mag')&(np.abs(ny)>.4);d=seg([(3.45,-7.02),(-1.02,-7.02),(-1.24,-7.72)],x,z);cut(k,d,.075,.050,.65);clean(k&(d<.12))
    k=part('mag')&(nz<-.7);cut(k,x+1.24,.07,.045,.6);cut(k,field(box(-.75,-1.05,2.6,1.05,.25),x,y),.05,.025,.45)
    c['wear']=c['wear']*np.where(slide|part('tube','collar','knob'),np.clip(1.12+.46*noise(P,1.9,11)+.24*noise(P,.5,12),.25,1.6),1)
    # fine scratches from the holster, along the weapon and only in patches
    q=P@np.array(((.022,0,.05),(0,1,0),(.03,0,1)),'f4');q2=P@np.array(((.03,0,-.11),(0,1,0),(.03,0,1)),'f4');st=np.maximum(ss(1.15,1.9,noise(q,.10,21)),.8*ss(1.35,2.0,noise(q2,.10,31)))*ss(-.15,.9,noise(P,2.6,22));c['line']=np.maximum(c['line'],np.where(slide|part('tube','collar'),np.where(part('tube'),.55,.80)*st,0))
    c['grain']=np.where(c['mat']==M('polymer'),.45,.10).astype('f4')
    c['gloss'],c['tint']=gloss,np.clip(tint,0,40);return H,keep,ao

