from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as blur
out=Path(__file__).parent/'maps'
rng=np.random.default_rng(411)
for name,base,tint,rough,metal in [('Kiln','Pearl',(222,216,190),.26,0),('Sauce','Pearl',(226,218,191),.29,0),('Fold','Pearl',(199,187,154),.87,0),('Aluminium','Steel',(153,147,134),.43,.86),('Lid','Steel',(194,192,181),.36,.91),('Case','Iron',(81,76,62),.56,.09),('Oxide','Steel',(91,101,92),.56,.45),('Number','Enamel',(23,24,20),.31,0),('Oak','Enamel',(78,49,32),.58,0),('Pane','Tray',(197,216,205),.11,0)]:
 n=768;y,x=np.mgrid[0:n,0:n]/n
 rand=rng.normal(size=x.shape)
 a=np.array(Image.open(out/(base+'_Base.png')).convert('L').resize((n,n)),float)
 def norm(q):return (q-q.mean())/(q.std()+.00001)
 g=norm(blur(rand,11));grain=norm(a)
 c=tint+np.clip(grain*3+g*1.3+rand*1.3,-24,24)[:,:,None]
 r=rough+.014*g+.012*rand;h=.018*rand+.019*grain;m=metal+0*x
 def mark(w,rgb,z=0,gloss=0):
  w=np.clip(w,0,1);c[:]+=w[:,:,None]*(rgb-c);r[:]+=gloss*w;h[:]+=z*w
 d=np.hypot(x-.5,y-.5);edge=np.minimum.reduce([x,y,1-x,1-y])
 if name in ['Kiln','Sauce']:
  mark((abs(d-.458)<.008)|(abs(d-.442)<.0025),[67,87,68])
  if name=='Sauce':
   mark(np.exp(-((d-.238+.004*g)/.019)**2)*np.clip(.22+.22*g+.24*np.sin(17*x),0,.62),[155,66,21],.04,.24)
   for i in range(32):
    u,v=rng.uniform(.31,.69,2);mark(np.exp(-((x-u)**2+(y-v)**2)/.000014)*.8,[133,72,24],.2,.3)
 if name=='Fold':
  f=np.sin(186*x)*np.sin(186*y);h+=.12*f
  mark(np.exp(-abs(y-.5-.005*g)*80)*.31,[90,73,53],-.13)
  mark(np.exp(-((x-.27)**2+(y-.8)**2)*42)*np.clip(.3+.06*g,0,1),[135,83,27])
 if name in ['Aluminium','Lid']:
  mark(np.clip(.4+.37*norm(blur(rand,(.4,22))),0,1)*.34,[75,69,60],-.14,.13)
  if name=='Aluminium':
   mark(np.clip((.22-y)*6+.08*g,0,.93),[32,24,16],.14,.28)
   mark(np.exp(-((y-.82)*130)**2)*.7,[71,54,30],-.03,.15)
 if name in ['Case','Oxide']:
  mark(np.clip((.047-edge)*17+.13*g+.09*rand,0,1),[133,97,55],-.1,.22)
  mark((grain>1.8)*.48,[173,152,116],-.07,.15)
 if name=='Oak':
  q=norm(blur(rand,(1.2,45)));c+=((q*7+np.sin(300*y+g*.6)*4)[:,:,None]);h+=q*.11
 if name=='Number':
  im=Image.fromarray(np.uint8(np.clip(c,0,255)));p=ImageDraw.Draw(im)
  font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',122)
  for i,t in enumerate('0385174'):
   p.rectangle((90+i*86,193,166+i*86,404),fill=(34,33,27) if i<6 else (107,43,33))
   p.text((94+i*86,224),t,font=font,fill=(227,213,181))
  for i in range(61):p.line((88+i*10,562,88+i*10,562-(22 if i%5 else 50)),fill=(205,184,139),width=3)
  c=np.array(im)
 dy,dx=np.gradient(h);normal=np.stack([-dx,dy,np.ones_like(h)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 for k,q in [('Base',c),('Normal',127.5*(1+normal)),('ORM',255*np.stack((1-.06*np.exp(-edge*30),r,m),2))]:
  Image.fromarray(np.uint8(np.clip(q,0,255))).save(out/(name+'_'+k+'.png'))
