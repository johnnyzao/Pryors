"""Paints only the texels the opening parts use: inside the two cylinder ends and one empty square. Every other texel stays as approved."""
import numpy as np,cv2,json
from build import *
from PIL import Image
T=SRC/'textures';O=D/'textures';(D/'qa').mkdir(exist_ok=True);rd=lambda k:cv2.imread(str(T/f'T_R38_{k}.png'))[:,:,::-1].astype('f4')/255
old={k:rd(k) for k in('BaseColor','ORM','Normal','Mask','Zones')};new={k:v.copy() for k,v in old.items()};rng=np.random.default_rng(38)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(s):
    n=cv2.GaussianBlur(rng.standard_normal((S,S)).astype('f4'),(0,0),s);return n/n.std()
fine,mid,broad=noise(1.1),noise(6),noise(24);V,U=np.mgrid[0:S,0:S].astype('f4')+.5
H=np.zeros((S,S),'f4');touched=np.zeros((S,S),bool)
C,A=new['BaseColor'],new['ORM']
def lay(m,q,col,rough,metal=1.,vary=.05):
    q=(q*m)[...,None];C[:]=C*(1-q)+np.clip(np.array(col,'f4')*(1+vary*(.5*fine+mid+.6*broad)[...,None]),0,1)*q
    A[...,1:2]=A[...,1:2]*(1-q)+(rough+.03*mid+.015*fine)[...,None]*q;A[...,2:3]=A[...,2:3]*(1-q)+metal*q
def shade(m,q): A[...,0]*=1-q*m;C[:]*=(1-.55*q*m)[...,None]
STEEL,WORN,DARK,SOOT=(.335,.352,.405),(.60,.585,.56),(.085,.085,.095),(.12,.115,.115)
for e in(0,1):
    u,v=U/S,1-V/S
    if e==0: q=(u-.774241856)/-.0252701172;y=(v-.503748626)/.0252701172
    else: q=(u-.772193599)/-.0252701172;y=(v-.213729504)/-.0252701172
    r=np.hypot(y,q-AX);a=np.arctan2(q-AX,y);hd=np.min([np.hypot(y-PITCH*np.cos(k),q-AX-PITCH*np.sin(k)) for k in ANG],0);on=(r<2.42).astype('f4');R=REC if e==0 else 1.98
    if e==0:
        f=on*ss(R+.03,R-.0,r);touched|=(r<R+.12);lay(f,1,STEEL,.40);turn=.5+.5*np.sin(r*70);C[:]*=(1-.05*turn*f)[...,None]
        shade(f,.65*ss(R-.28,R,r));lay(on*ss(R-.03,R+.01,r)*ss(R+.075,R+.03,r)*ss(-1.4,.7,mid+.4*fine),.8,WORN,.30)
        # Extractor star: six arms between the chambers, a joint line around it and the head of the rod.
        k=(a-np.radians(0)+np.pi/6)%(np.pi/3)-np.pi/6;arm=np.abs(r*np.sin(k))-.17;star=np.maximum(np.minimum(np.where(r<1.95,arm,9),r-.78),r-1.72);j=on*ss(.045,.012,abs(star))*(hd>CH+.02)
        shade(on,.8*j);H-=1.5*j;lay(on*ss(.0,-.05,star)*(hd>CH),.55,(.43,.43,.445),.33);lay(on*ss(.035,.05,-star)*ss(.10,.07,-star)*(hd>CH)*ss(-.6,1.2,mid),.6,WORN,.30)
        s=ss(.035,.01,abs(r-.40))*on;shade(on,.75*s);H-=1.4*s;s=ss(.03,.01,abs(r-.15))*on;shade(on,.6*s);H-=s
    else:
        f=on*ss(2.06,1.9,r);touched|=(r<2.06);turn=.5+.5*np.sin(r*70);C[:]*=(1-.05*turn*f)[...,None]
        # Heat and powder around the mouths, darker toward each hole.
        lay(on*ss(CH+.36,CH+.02,hd)*f,.38*np.clip(.8+.3*mid,0,1),SOOT,.62);s=ss(.035,.01,abs(r-.42))*on;shade(on,.7*s);H-=1.2*s
    edge=on*ss(CH-.005,CH+.012,hd)*ss(CH+.07,CH+.03,hd);lay(edge*ss(-1.5,.6,mid+.5*fine),.85,WORN,.28);H-=on*1.6*ss(CH+.06,CH,hd)*(hd>=CH)
    # Bore: the wall runs from the mouth (r .48) to the middle of the cylinder (r .06), so depth becomes shade.
    b=on*(hd<CH);t=np.clip((CH-hd)/(CH*.88),0,1);lay(b,1,(.27,.275,.30),.36,vary=.03);dim=1-.93*ss(0,.8,t);C[:]=C*(1-b[...,None])+C*dim[...,None]*b[...,None];A[...,0]=A[...,0]*(1-b)+dim*b
x,y=U-BX,V-BY;box=(x>=0)&(y>=0)&(x<281)&(y<281);touched|=box;bx=box.astype('f4');lay(bx,1,STEEL,.38)
# Crane face, planar at 46 px a centimetre, and its edge strip.
q=(x-8)/PX+1.95;yy=(y-4)/PX-.85;reg=bx*(y<72);seg=np.array(CRANE);sd=cv2.pointPolygonTest
pts=np.float32([((c[1]-1.95)*PX+8,(c[0]+.85)*PX+4) for c in CRANE]);sdf=np.full((S,S),-99.,'f4')
for j in range(0,72):
    for i in range(0,281): sdf[BY+j,BX+i]=sd(pts,(i+.5,j+.5),True)
lay(reg*ss(.2,2.2,sdf)*ss(5.4,3.2,sdf)*ss(-.9,1,mid+.4*fine),.75,WORN,.30);C[:]*=(1-.05*(.5+.5*np.sin(q*42))*reg)[...,None]
for c,r0 in(((HY,HZ),.12),((0,AX),.33)):
    d=np.hypot(yy-c[0],q-c[1]);s=ss(.045,.015,abs(d-r0))*reg;shade(reg,.7*s);H-=1.3*s
strip=bx*(y>=74)*(y<92)*(x<200);lay(strip*ss(-.4,1.4,mid),.35,WORN,.32)
rod=bx*(y>=94)*(y<138);lay(rod,.85,(.47,.47,.475),.30);kn=rod*(x>40+1.8*PX)*(x<40+2.35*PX);H+=kn*(np.sin((x+y)*1.15)+np.sin((x-y)*1.15))*.12;shade(kn,.18+.18*np.sin(x*1.15)*np.sin(y*1.15))
# Thin steel clip.
cx,cy=204+1.22*26,76+1.22*26;d=np.hypot(x-cx,y-cy)/26;cl=bx*(x>200)*(y>=72)*(y<140);lay(cl,1,(.30,.31,.335),.30,vary=.015);A[...,0]=np.where(cl>0,1-.5*ss(.85,1.2,d),A[...,0]);C[:]*=(1-.10*(.5+.5*np.sin(d*60))*cl)[...,None];s=ss(.06,.02,abs(d-.3))*cl;shade(cl,.6*s)
# Case: rim, extractor groove line, brass worn toward the mouth; the first 23 px are the head with the primer.
c0=bx*(y>=140)*(y<224)*(x<8+190);l=(x-8)/PX;BRASS=(.53,.40,.255)
lay(c0,1,BRASS,.30,vary=.018);lay(c0*ss(.4,2.2,broad+.6*mid),.3,(.46,.34,.21),.38,vary=.02);s=c0*ss(.02,.008,abs(l-.14));shade(c0,.7*s);H-=1.2*s;lay(c0*(l<.125),1,(.50,.42,.34),.32)
s=c0*ss(.014,.006,abs(l-.33));H-=.8*s;shade(c0,.5*s);s=c0*ss(.02,.005,abs(l-.70));shade(c0,.75*s);H-=1.4*s;lay(c0*(l>3.10)*(l<3.2),.7,WORN,.28,.9)
# Beyond the mouth the chart is the inside of the empty case.
s=c0*(l>3.245);lay(s,1,(.10,.075,.05),.6);A[...,0]=np.where(s>0,.35,A[...,0]);C[:]=np.where((s*(l>4.0))[...,None]>0,C*.4,C)
b0=bx*(y>=140)*(y<224)*(x>=8+194);l2=(x-204)/PX;lay(b0,1,(.40,.235,.165),.33,vary=.03);lay(b0*ss(-.3,1.4,mid+.5*fine)*ss(.6,1.4,l2),.35,(.56,.37,.27),.28);s=b0*ss(.05,.015,abs(l2-.05));shade(b0,.7*s)
def write(k,a): cv2.imwrite(str(O/f'T_R38_{k}.png'),np.uint8(np.clip(a[:,:,::-1]*255+.5,0,255)))
# Relief to normal, OpenGL green up, only where touched.
h=cv2.GaussianBlur(H+.012*fine*touched,(0,0),.7);gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8;gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8;n=np.dstack([-gx,gy,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2,keepdims=True);new['Normal']=n*.5+.5
new['Mask'][...,0]=np.where(touched,.25,new['Mask'][...,0]);new['Mask'][...,1]=np.where(touched,1-A[...,0],new['Mask'][...,1])
zc=old['Zones'][int((1-(.503748626))*S),int((-.0252701172*(AX+2.3)+.774241856)*S)];new['Zones']=np.where(touched[...,None],zc,old['Zones'])
O.mkdir(exist_ok=True);same={}
for k in new:
    a=np.where(touched[...,None],new[k],old[k]);write(k,a);q=cv2.imread(str(O/f'T_R38_{k}.png'));p=cv2.imread(str(T/f'T_R38_{k}.png'));same[k]=bool((q==p).all(2)[~touched].all())
dx=cv2.imread(str(T/'T_R38_NormalDX.png'));gl=cv2.imread(str(O/'T_R38_Normal.png'));gl[...,1]=255-gl[...,1];cv2.imwrite(str(O/'T_R38_NormalDX.png'),np.where(touched[...,None],gl,dx))
# Touched texels must not lie under any approved chart other than the two ends.
use=np.zeros((S,S),'u1')
for L in range(4):
    for t,c in zip(z[f'uv{L}'],z[f'chart{L}']):
        if c not in('drum/cap0','drum/cap1'): cv2.fillConvexPoly(use,np.int32(np.round([(a*S*16,(1-b)*S*16) for a,b in t])),1,shift=4)
print('texels kept',same,'| touched',int(touched.sum()),'over other charts',int((touched&(use>0)).sum()))
q=np.uint8(np.clip(np.hstack([C[BY-2:BY+283,BX-2:BX+283],C[914:1150,1178:1414][:285].repeat(1,0) if 0 else cv2.resize(C[914:1150,1178:1414],(285,285)),cv2.resize(C[1490:1732,1170:1412],(285,285))]),0,1)*255);Image.fromarray(q).resize((1710,570)).save(D/'qa/sheet.png')
