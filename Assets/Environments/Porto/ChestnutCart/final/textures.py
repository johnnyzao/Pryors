from PIL import Image,ImageDraw,ImageFont
import numpy as np, json,random,math
from scipy.ndimage import gaussian_filter
random.seed(32); rng=np.random.default_rng(32)
sheets=[Image.new('RGB',(1024,1024),c) for c in [(92,80,70),(128,128,255),(255,160,0)]]
R={}
def finish(tag,x0,y0,w,h,c,rough,metal=0,base=None):
 X,Y=np.meshgrid(np.arange(w),np.arange(h)); u=X/w;v=Y/h
 noise=rng.normal(size=u.shape)
 def blur(s):
  a=gaussian_filter(noise,s);return a/(a.std()+1e-8)
 broad=blur(8); fine=blur(1)
 d=Image.new('RGB',(w,h),c);p=ImageDraw.Draw(d)
 def txt(x,y,t,k,ink):
  p.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf',k),fill=ink,anchor='mm')
 def nut(x,y,r,ch=False):
  for f,col in [(1,'#371d19'),(.94,'#85402b'),(.82,'#a9522d')]:
   p.ellipse((x-r*f,y-r*f,x+r*f,y+r*f),fill=col)
  p.chord((x-r*.94,y-r*.94,x+r*.94,y+r*.94),17,163,fill='#d39960')
  p.arc((x-r*.68,y-r*.68,x+r*.68,y+r*.68),195,266,fill='#f5cb91',width=max(1,int(r*.1)))
  p.polygon([(x-r*.32,y-r*.86),(x+r*.1,y-r*1.3),(x+r*.3,y-r*.8)],fill='#853824')
  if ch:p.line([(x-r*.64,y-r*.5),(x,y+r*.08),(x+r*.53,y-r*.25)],fill='#efcd93',width=3)
 if tag=='print':
  cream='#ecd6a5';red='#b86e42'
  for a in [9,15]:p.rectangle((a,a,w-a,h-a),outline=red,width=2)
  for a in [23,w-23]:
   for b in [23,h-23]:p.ellipse((a-5,b-5,a+5,b+5),fill=cream)
  for a,b in [(39,210),(510,681)]:
   for j in [58,64,70]:p.line((a,j,b,j),fill=red,width=2)
  txt(360,63,'R O A S T E D',31,cream)
  txt(360,137,'CHESTNUTS',90,cream)
  for s in [-1,1]:
   for i in range(10):
    x=360+s*(96+20*i);y=227-i*i*.28
    p.line((x,y,x+s*19,y-i*.54),fill=red,width=3)
    for k in [-1,1]:p.polygon([(x,y),(x+s*24,y+17*k),(x+s*12,y+4*k)],fill=red)
  nut(320,217,32);nut(401,215,34);nut(358,225,38,True)
 if tag=='chalk':
  for j in [5,9]:p.rectangle((j,j,w-j,h-j),outline='#a69f8a')
  nut(50,66,23);nut(84,58,27,True)
  for i in [49,62,75]:p.arc((i,20,i+10,34),90,270,fill='#faf2de',width=2)
 if tag=='burr':
  for i in range(3500):
   a=random.uniform(-1,1);x=random.randrange(w);y=random.randrange(h)
   p.line((x,y,x+12*a,y-18),fill=random.choice(['#613b21','#d2994b','#a46025','#71391d','#f1c782']),width=1)
 if tag=='pile':
  for j in range(8):
   for i in range(12):
    x=i*22+random.randint(-4,5);y=j*20+random.randint(-4,4)
    p.ellipse((x-11,y-10,x+11,y+10),fill=random.choice(['#442c21','#6c4024','#836149','#382b25']),outline='#1d1510')
    p.arc((x-8,y-7,x+8,y+7),20,140,fill='#ecd6a5',width=2)
    for _ in range(9):p.point((x+random.randint(-7,7),y+random.randint(-7,7)),fill='#bdafa2')
 color=np.array(d,dtype=float);height=noise*.055;ao=255+np.minimum(fine,0)*5
 rough=rough+fine*4+noise*5; metal=metal+0*u
 if base:
  def src(k):return np.array(Image.open('../../../../Shared/Materials/Dock07/'+base+'/'+base+'_'+k+'.png').convert('RGB').resize((w,h)),dtype=float)
  a=src('basecolor');color+=a-a.mean((0,1));rough+=(src('orm')[:,:,1]-src('orm')[:,:,1].mean())*.75
 if tag=='pan':
  ash=np.clip((v-.52)*2.1+broad*.12+fine*.04,0,1)
  heat=np.exp(-((u-.34)**2*120+(v-.75)**2*6))
  color-=(ash*63+heat*22)[:,:,None];rough+=ash*43;metal-=ash*55
  rust=(v>.92)&(fine>1);color[rust]=[89,63,46];height[rust]+=.55
  for at in [.03,.955]:
   line=np.exp(-((v-at)*h)**2/3);height+=line*.95;color+=line[:,:,None]*25
  holes=((X%15-7)**2+(Y-h+15)**2<6);height[holes]-=1.6;color[holes]*=.3
 if tag in ('cloth','hem'):
  edge=np.minimum(u,1-u)*w
  crease=np.sin(u*48+v*1.2)*np.exp(-edge/35)
  height+=crease*2+np.sin(X*2.7)*.047+np.sin(Y*2.5)*.045
  color+=(crease*7 - (edge<4)*19)[:,:,None]
  if tag=='hem':color-=((v>.84)*24+(v>.95)*32)[:,:,None];height[(v>.82)&(v<.87)]+=.95
 if tag=='wood':
  grain=np.sin(Y*.7+np.sin(X*.09)+broad*.6);height+=grain*.18;color+=(grain*11)[:,:,None]
 if tag=='ash':color[fine>.3]+=68
 if tag=='nut':
  color+=((v>.81)*54+np.sin(X*.53+broad)*6)[:,:,None];height+=np.sin(X*.53+broad)*.12
 if tag in ['pile','burr','print','chalk']:
  z=color.mean(2);height+=gaussian_filter(z,1)*(.025 if tag in ['pile','burr'] else .002)
  if tag=='pile':ao-=np.maximum(90-z,0)*.9
 if tag=='steel':color+=rng.normal(0,4,(h,1,1));height+=rng.normal(0,.06,(h,1))
 color+=(broad*3+fine*3+noise*4)[:,:,None]
 dy,dx=np.gradient(height);norm=np.stack([-dx,dy,np.ones_like(dx)],2);norm/=np.linalg.norm(norm,axis=2,keepdims=True)
 R[tag]=[x0+4,y0+4,w-8,h-8]
 for sheet,a in zip(sheets,[color,127.5+127.5*norm,np.stack([ao,rough,metal],2)]):sheet.paste(Image.fromarray(np.uint8(a.clip(0,255))),(x0,y0))
finish('print',0,0,720,288,(65,32,28),167)
finish('steel',720,0,304,288,(169,166,155),96,185,'steel')
finish('pan',0,288,640,208,(131,126,118),130,162,'steel')
finish('cloth',0,496,640,352,(211,204,182),208,0,'ochre')
finish('hem',0,848,640,80,(205,199,177),206,0,'ochre')
finish('dark',0,928,320,96,(49,47,44),133,100,'steel')
finish('rubber',320,928,320,96,(37,34,32),173,0,'rubber')
finish('wood',640,288,384,140,(147,95,58),148)
finish('pile',640,428,240,144,(45,32,21),184)
finish('chalk',880,428,144,144,(51,52,48),193)
finish('burr',640,572,240,216,(167,106,52),200)
finish('nut',880,572,144,216,(114,48,25),82)
finish('paper',640,788,180,112,(193,147,92),192)
finish('bevel',820,788,204,112,(192,189,175),78,185,'steel')
finish('ash',886,900,138,124,(108,88,71),188)
finish('body',640,900,246,124,(108,106,100),130,143,'steel')
for k,i in zip(['BaseColor','Normal','ORM'],sheets):i.save('T_ChestnutCart_'+k+'.png')
json.dump(R,open('regions.json','w'))

