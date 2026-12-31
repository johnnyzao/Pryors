from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as blur
base=Path('../../../Assets/Shared/Materials/Dock07')
rng=np.random.default_rng(451)
def paint(name,rgb,rough,metal=0,N=384):
 global c,h,r,m
 y,x=np.mgrid[0:N,0:N].astype('f')/N
 grain=rng.normal(size=x.shape).astype('f')
 def cloud(s):
  a=blur(grain,s);return a/(a.std()+1e-6)
 f=cloud(3);g=cloud(N/32);edge=np.minimum.reduce([x,y,1-x,1-y]);dirt=np.exp(-edge*34)*np.clip(.6+.19*g+.09*f,0,1)
 c=np.zeros((N,N,3),'f')+rgb;r=rough+.017*g+.018*grain;h=.018*grain+.03*f;m=0*x+metal
 def mark(a,col,dh=0,dr=0,dm=0):
  a=np.clip(a,0,1);c[:]+=a[:,:,None]*(np.array(col)-c);h[:]+=dh*a;r[:]+=dr*a;m[:]+=dm*a
 def spot(u,v,a,b):
  return np.exp(-((x-u)/a)**2-((y-v)/b)**2)
 c[:]+=(grain*1.6+f*1.4+g*1.9)[:,:,None]
 mark(dirt*.42,[85,66,40],-.07,.14)
 if name in ['Steel','Rubber','Fascia','Iron']:
  k='rubber' if name in ['Rubber','Iron'] else 'steel'
  src=np.array(Image.open(base/k/(k+'_basecolor.png')).convert('L').resize((N,N)),float)
  a=(src-src.mean())/(src.std()+.01);c[:]+=a[:,:,None]*4;r[:]+=a*.027;h[:]+=a*.06
  if k=='steel':
   a=blur(grain,(.2,9))*4;c[:]+=a[:,:,None]*6;h[:]+=a*.065
 if name=='Hob':
  for u,v,rad in [(15/58,16/60,8),(15/58,44/60,10),(43/58,16/60,10),(43/58,44/60,7)]:
   t=np.hypot((x-u)*58,(y-1+v)*60)-rad
   mark(np.exp(-abs(t)*.77)*(.65+.24*f+.22*g)*(1 if u>.6 and rad==10 else .6),[88,45,19],.32,.25)
   mark((abs(t-1.1)<1.9)*(f>1.5)*.8,[75,42,19],.32,.15)
 if name in ['Controls','Dials']:
  mask=Image.new('L',(N,N));q=ImageDraw.Draw(mask)
  W,H=(59,11) if name=='Controls' else (12,26.8)
  for off,z,rad in ([(i,5.5,3.55) for i in [-24,-15,-6,6,15,24]] if W==59 else [(0,6.9,4.2),(0,16.9,4.2)]):
   u=.5+off/W;v=z/H
   for j in range(25):
    a=np.deg2rad(30+j*12);p=lambda t:((u+np.sin(a)*t/W)*N,(v+np.cos(a)*t/H)*N)
    q.line([p(rad),p(rad+(.65 if j%4==0 else .28))],fill=240,width=max(2,int(N*.12/W)))
   dis=np.hypot((x-u)*W,(y-v)*H)
   mark(np.exp(-abs(dis-rad+.45)*1.6)*(.35+f*.08+g*.1),[104,70,37],-.06,-.13)
   if W==12 and z>10:mark(np.exp(-((dis-4.5)/.5)**2)*(x<.5)*.44,[172,138,84],-.07,-.2)
  mark(np.array(mask)/255,[45,42,35],.08)
 if name in ['Plinth','Fascia','Release']:
  a=spot(.085,.84,.026,.057) if name!='Release' else spot(.78,.15,.13,.09)
  mark(a*(1+f*.45),[119,80,49],-.12,.15)
  mark((a+.18*f>.68)*a*1.6,[70,64,55],-.38,.1,.7)
 if name in ['Handle','Key']:
  mark(spot(.65,.39,.2,.3)*.65,[68,64,57],-.02,-.25)
 if name=='Screen':
  t=np.hypot(x*116%1-.5,y*55%1-.5)
  mark((t<.31)*.92,[8,10,9],-.17,.13)
  mark((edge<.046)*1.,[17,17,15],.1)
 if name in ['Mesh','Grease']:
  a=np.sin((x+y)*260)*np.sin((x-y)*260)
  mark((a+.5)*.9,[47,45,40],-.33,.12)
  if name=='Grease':mark(spot(.13,.89,.16,.11)*(.66+g*.19+f*.16),[125,69,22],.19,.25,-.6)
 if name=='Tray':
  for i in range(36):
   u,v=rng.uniform(.12,.88,2)
   if abs(np.hypot(u-.5,v-.5)-.36)<.12:mark(spot(u,v,.006,.004)*.85,[123,69,32],.35,.2)
 if name=='Glass':
  mark((edge<.05)*1.,[7,9,10],.09)
  mark(spot(.65,.19,.3,.07)*.22,[89,76,58],0,.22)
 dy,dx=np.gradient(h);n=np.stack([-dx,dy,np.ones_like(h)],2);n/=np.linalg.norm(n,axis=2)[:,:,None]
 for k,a in [('Base',c),('Normal',127.5*(1+n)),('ORM',255*np.stack((1-.25*dirt,r,m),2))]:
  Image.fromarray(np.uint8(np.clip(a,0,255))).save('maps/'+name+'_'+k+'.png')
for name in 'Enamel Hob Controls Plinth Dials Release'.split():paint(name,(213,207,186) if name not in ['Dials','Release'] else (201,190,159),.36,0,768 if name in ['Controls','Hob','Dials'] else 384)
for name in 'Steel Fascia Mesh Grease'.split():paint(name,(169,166,156),.38,.83,768 if name in ['Mesh','Grease'] else 512)
for name in 'Iron Rubber Key Handle Liner Glass Screen'.split():paint(name,(38,37,34) if name not in ['Glass','Screen','Liner'] else (40,44,43),dict(Glass=.14,Screen=.22,Iron=.67,Rubber=.68,Liner=.34).get(name,.43),.36 if name=='Iron' else 0,768 if name=='Screen' else 256)
paint('Tray',(173,183,170),.22);paint('Pearl',(233,226,207),.37);paint('Lamp',(241,232,199),.28)
