"""LiftProps sheet, 1024: teal wall sheets with rivets, door panel, cabin paint, brass, ribbed rubber, machine parts and lit signs. OpenGL normal.
Bases from Assets/Shared/Materials/Dock07, same recipe and teal as YardProps. The concept only gave tone and mark positions."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent; DOCK = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())/'Assets/Shared/Materials/Dock07'
N, PAD, rng = 1024, 4, np.random.default_rng(2512)
SIZE = dict(col=(122,580), door=(120,528), dark=(100,190), weight=(110,300), ribs=(110,300), edge=(26,580), rubber=(240,240), cabin=(450,130), head=(513,77), cap=(146,100), sill=(146,68),
 light=(90,190), teal=(90,190), plate=(68,128), blue=(100,90), blueend=(90,90), red=(60,90), base=(120,60), zero=(150,57), minus=(150,57), knob=(40,40), kamber=(40,40), kred=(40,40),
 brass=(600,24), steel=(300,18), yellow=(256,12), lamp=(200,12), b_teal=(230,8), b_brass=(230,8), b_light=(230,8))
R, x, y, row = {}, PAD+1, PAD+1, 0
for n,(w,h) in sorted(SIZE.items(), key=lambda q:-q[1][1]):
    if x+w+PAD > N: x, y, row = PAD+1, y+row+2*PAD, 0
    R[n] = (x,y,w,h); x += w+2*PAD; row = max(row,h)
print('used height', y+row); assert y+row+PAD <= N
col=np.zeros((N,N,3),'f4'); H=np.zeros((N,N),'f4'); ro=np.full((N,N),.6,'f4'); me=np.zeros((N,N),'f4'); ao=np.ones((N,N),'f4')
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); lin=lambda *c:(np.array(c,'f4')/255)**2.2
def an(h,w,sx,sy):
    p=int(3*max(sx,sy))+2; a=cv2.GaussianBlur(rng.standard_normal((h+2*p,w+2*p)).astype('f4'),(0,0),sigmaX=sx,sigmaY=sy)[p:p+h,p:p+w]; return (a-a.mean())/(a.std()+1e-6)
def put(n,c,h,r,m=0,a=1):
    x,y,w,hh=R[n]; s=np.s_[y-PAD:y+hh+PAD,x-PAD:x+w+PAD]
    for dst,v in((col,c),(H,h),(ro,r),(me,m),(ao,a)):
        v=np.asarray(v,'f4'); v=np.broadcast_to(v,(hh,w)+dst.shape[2:]); dst[s]=np.pad(v,((PAD,PAD),(PAD,PAD))+((0,0),)*(v.ndim-2),'edge')
def dock(name,h,w,k):
    k=int(1024*k); g=lambda t:cv2.resize(cv2.imread(str(DOCK/name/f'{name}_{t}.png')),(k,k),interpolation=cv2.INTER_AREA).astype('f4')/255
    b,o=g('basecolor').mean(2)**2.2,g('orm')[:,:,1]; yy,xx=np.arange(h)%k,np.arange(w)%k; b=b[yy][:,xx]; return b/b.mean(),o[yy][:,xx]
grid=lambda h,w:np.mgrid[:h,:w].astype('f4')
def border(h,w): yy,xx=grid(h,w); return np.minimum(np.minimum(yy,h-1-yy),np.minimum(xx,w-1-xx))
def mix(c,k,v): return (c*(1-k[...,None])+k[...,None]*np.asarray(v,'f4')).astype('f4')
def paint(h,w,base,rough=.44):
    b,o=dock('gate',h,w,.6); v=1+(b-1)*.38+.012*an(h,w,1,1)+.02*an(h,w,30,40)
    return (np.asarray(base)*v[...,None]).astype('f4'),an(h,w,1.2,1.2)*.06,rough+(o-o.mean())*.4
TEAL,PALE,RAW=lin(54,81,81),lin(104,131,121),np.array([.40,.39,.375],'f4')
def rivet(c,hh,cx,cy,k=1.):
    yy,xx=grid(*hh.shape); d=np.hypot(xx-cx,yy-cy)/k; hh+=ss(2.9,1.,d)*5; c*=(1-.5*np.exp(-((d-2.9)/.8)**2)+.16*np.exp(-(((xx-cx+.6)**2+(yy-cy+.7)**2)/1.4)))[...,None]
def seam(c,hh,g=1.): d=border(*hh.shape); k=np.exp(-(d/1.1)**2)*g; c*=(1-.55*k)[...,None]; hh-=k*3
def scratch(c,r,p,q,t,k,tone):
    yy,xx=grid(*r.shape); h,w=r.shape; p,q=np.array(p,'f4')*(w,h),np.array(q,'f4')*(w,h); d=q-p; L=np.hypot(*d); u=((xx-p[0])*d[0]+(yy-p[1])*d[1])/L; v=((xx-p[0])*-d[1]+(yy-p[1])*d[0])/L
    g=np.exp(-(v/t)**2)*ss(0,L*.15,u)*ss(L,L*.75,u)*k; c[:]=mix(c,g,tone); r+=g*.12
# wall sheets
def sheet(n,base,marks,low=0):
    _,_,w,h=R[n]; c,hh,r=paint(h,w,base); seam(c,hh)
    for u,v in marks: rivet(c,hh,u if u>=0 else w-1+u,v if v>=0 else h-1+v)
    yy,_=grid(h,w)
    if low: k=ss(1-low,1.02,yy/h)*(.22+.08*an(h,w,16,6)); c=mix(c,k.clip(0,1),lin(58,66,62)); r=r+k*.15
    return c,hh,r
_,_,w,h=R['col']; q=sheet('col',TEAL,[(u,v) for u in(8,-8) for v in(9,h*.24,h*.42,h*.60,h*.78,-9)],.10); put('col',*q)
_,_,w,h=R['edge']; put('edge',*sheet('edge',TEAL,[(8,9),(8,h*.5),(8,-9)],.10))
_,_,w,h=R['head']; put('head',*sheet('head',TEAL,[(u,v) for u in(9,-9,w*.33,w*.67) for v in(8,-8)]))
put('cap',*sheet('cap',TEAL,[(u,v) for u in(9,-9) for v in(9,-9)])); put('sill',*sheet('sill',TEAL,[(u,v) for u in(9,-9) for v in(9,-9)],.35))
# door panel, chips along the lower edge as in the image
_,_,w,h=R['door']; c,hh,r=paint(h,w,TEAL*1.08); yy,xx=grid(h,w); d=np.minimum(h-1-yy,np.minimum(xx,w-1-xx)); near=ss(.86,1.,yy/h)
q=ss(.2,.55,an(h,w,3,1.4)*.5+an(h,w,8,3)*.38-d*.30-.16+near*.18-(1-near)*.9); c=mix(c,q,RAW*.9); hh-=q*2; m=q*.6; r=r*(1-q)+.5*q; c*=(1-.3*np.exp(-(d/1.)**2))[...,None]
for a,b,k in(((.55,.80),(.86,.775),.35),((.16,.90),(.40,.885),.4),((.62,.93),(.80,.915),.3)): scratch(c,r,a,b,.6,k,TEAL*2.6)
put('door',c,hh,r,m)
# cabin
_,_,w,h=R['cabin']; c,hh,r=paint(h,w,PALE); yy,xx=grid(h,w)
for v in(9,h-13): k=np.exp(-((yy-v)/1.1)**2); c*=(1-.42*k)[...,None]; hh-=k*3
for u in(1,w/2,w-2): k=np.exp(-((xx-u)/1.1)**2); c*=(1-.42*k)[...,None]; hh-=k*3
for i in range(12): a=rng.uniform(.04,.9),rng.uniform(.35,.85); scratch(c,r,a,(a[0]+rng.uniform(.03,.08),a[1]+rng.uniform(-.09,.09)),.6,rng.uniform(.16,.34),PALE*1.9)
k=ss(.72,1.02,yy/h)*(.16+.07*an(h,w,18,6)); c=mix(c,k.clip(0,1),lin(74,80,72)); put('cabin',c,hh,r)
for n,b in(('light',PALE),('teal',TEAL)): _,_,w,h=R[n]; put(n,*paint(h,w,b))
# brass, brushed along x with a soft patina
BR=lin(122,90,46)
def brass(h,w,dirt=.3): g=an(h,w,9,.7); low=an(h,w,30,22); p=ss(.2,2.4,low)*dirt; c=mix(BR*(1+.018*g+.05*low)[...,None],p,lin(88,64,36)); return c,g*.03,.33+.02*g+p*.25,.95-p*.2
_,_,w,h=R['brass']; put('brass',*brass(h,w))
_,_,w,h=R['plate']; c,hh,r,m=[np.array(v) for v in brass(h,w,.35)]; d=border(h,w); c*=(1-.3*np.exp(-(d/1.2)**2))[...,None]; yy,xx=grid(h,w); q=np.hypot(xx-w/2+.5,yy-h*.5+.5); c*=(1-.5*np.exp(-((q-19)/1.4)**2))[...,None]; hh-=np.exp(-((q-19)/1.4)**2)*3
k=ss(26,20,q)*ss(17,20,q)*.5; c=mix(c,k,BR*1.35); a=ss(1.,0.,np.maximum(np.abs(xx-w/2)-(5-(yy-h*.84)*.8).clip(0,5),np.abs(yy-h*.84-2.5)-3)); c*=(1-.7*a)[...,None]
for cx,cy in((6,6),(w-7,6),(6,h-7),(w-7,h-7)): rivet(c,hh,cx,cy,.9)
put('plate',c,hh,r,m)
# floor and machine
_,_,w,h=R['rubber']; b,o=dock('rubber',h,w,.4); yy,xx=grid(h,w); rib=ss(-.99,-.86,np.cos(yy/h*2*np.pi*5)); fine=.5+.5*np.cos(yy/h*2*np.pi*80); c=np.ones((h,w,3),'f4')*lin(48,47,45)*(b**.35*(.5+.5*rib)*(.9+.1*fine))[...,None]; dust=ss(.6,2.2,an(h,w,20,8))*.10; put('rubber',mix(c,dust,lin(120,112,98)),rib*2.4+fine*.35,.74+.03*an(h,w,6,3),0,.7+.3*rib)
_,_,w,h=R['yellow']; q=ss(1.9,2.5,an(h,w,3,1.4)); put('yellow',mix(lin(214,168,52)*(1+.05*an(h,w,9,2))[...,None],q*.8,lin(60,58,54)),-q,.5+.1*q)
def metal(h,w,tone,rough=.42,m=.85): g=an(h,w,14,.7); return (np.asarray(tone)*(1+.10*g+.07*an(h,w,9,6))[...,None]).astype('f4'),g*.12,rough+.05*g,np.full((h,w),m,'f4')
_,_,w,h=R['steel']; put('steel',*metal(h,w,lin(112,113,112),.42,.75))
_,_,w,h=R['dark']; c,hh,r=paint(h,w,lin(58,60,61),.5); seam(c,hh); yy,xx=grid(h,w)
for i in range(6): k=np.exp(-((yy-h*.10-i*6)/1.3)**2)*ss(w*.2,w*.24,xx)*ss(w*.8,w*.76,xx); c*=(1-.7*k)[...,None]; hh-=k*4
put('dark',c,hh,r)
_,_,w,h=R['weight']; yy,xx=grid(h,w); c,hh,r,m=metal(h,w,lin(78,77,73),.55,.6); rows,cols=15,3; v=yy/h*rows; d=np.minimum(np.abs(v-np.round(v))*h/rows,np.abs(xx/w*cols-np.round(xx/w*cols))*w/cols); k=np.exp(-(d/1.7)**2); c=c*(1-.78*k)[...,None]*(1+.10*rng.standard_normal((rows,cols))[np.clip(v.astype(int),0,rows-1),np.clip((xx/w*cols).astype(int),0,cols-1)])[...,None]; q=ss(1.6,2.6,an(h,w,4,3))*.5; put('weight',mix(c,q,lin(96,66,44)),hh-k*5,r+q*.2,m*(1-q),1-.5*k)
_,_,w,h=R['ribs']; yy,xx=grid(h,w); f=.5+.5*np.cos(xx/w*2*np.pi*6); c,hh,r=paint(h,w,lin(50,52,51),.6); put('ribs',c*(.45+.7*f)[...,None],f*4,r,0,.6+.4*f)
_,_,w,h=R['blue']; c,hh,r=paint(h,w,lin(34,82,128),.4); yy,xx=grid(h,w); f=ss(-.2,.5,np.cos(yy/h*2*np.pi*12)); put('blue',c*(.62+.4*f)[...,None],hh+f*3.4,r)
_,_,w,h=R['blueend']; c,hh,r=paint(h,w,lin(34,82,128),.4); yy,xx=grid(h,w); q=np.hypot(xx-w/2+.5,yy-h/2+.5)/(w/2); c*=(1-.6*np.exp(-((q-.72)/.04)**2)-.5*np.exp(-((q-.30)/.05)**2))[...,None]; k=ss(.24,.2,q); c=mix(c,k,RAW); put('blueend',c,hh-3*np.exp(-((q-.72)/.04)**2),r,k*.9)
_,_,w,h=R['red']; c,hh,r=paint(h,w,lin(160,34,34),.4); put('red',c,hh,r)
_,_,w,h=R['base']; c,hh,r=paint(h,w,lin(112,113,110),.55); seam(c,hh); [rivet(c,hh,u,v,1.2) for u in(9,w-10) for v in(9,h-10)]; put('base',c,hh,r)
# lit parts: the glow material shows this colour as light
def sign(n,text):
    _,_,w,h=R[n]; i=Image.new('L',(w*4,h*4)); f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',178); f.set_variation_by_axes([600,85]); ImageDraw.Draw(i).text((w*2,h*2),text,255,f,'mm'); k=np.asarray(i.resize((w,h),Image.LANCZOS),'f4')/255; put(n,mix(np.ones((h,w,3),'f4')*lin(9,8,7),k,lin(255,176,78)),0,.3)
sign('zero','0'); sign('minus','-1')
_,_,w,h=R['lamp']; put('lamp',np.ones((h,w,3),'f4')*lin(255,243,220),0,.5)
for n,t in(('knob',(255,226,168)),('kamber',(255,178,84)),('kred',(214,44,36))):
    _,_,w,h=R[n]; yy,xx=grid(h,w); q=np.hypot(xx-w/2+.5,yy-h/2+.5)/(w/2); put(n,lin(*t)*(1-.25*ss(.5,1.,q))[...,None],0,.35)
for n,b,k,r,m in(('b_teal',TEAL,1.5,.4,0),('b_brass',BR,1.35,.3,.95),('b_light',PALE,1.25,.4,0)): _,_,w,h=R[n]; put(n,b*(k+.12*an(h,w,16,1.5))[...,None],0,r,m)
S=.115; dy,dx=np.gradient(H); n=np.stack([-dx*S,dy*S,np.ones_like(H)],2); n/=np.linalg.norm(n,axis=2,keepdims=True)
sr=lambda v:np.where(v<=.0031308,12.92*v,1.055*np.clip(v,1e-6,1)**(1/2.4)-.055)
def out(tag,v): cv2.imwrite(str(HERE/f'T_LiftProps_{tag}.png'),(np.clip(v,0,1)*255+.5).astype('u1')[...,::-1])
out('BaseColor',sr(np.clip(col,0,1))); out('Normal',n*.5+.5); out('ORM',np.stack([ao,np.clip(ro,.05,1),me],2)); json.dump(R,open(HERE/'regions.json','w'))
