"""Pack the existing CRT sheet with local screen, cracked silver and cloth masks."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,random,math
D=Path(__file__).parent
r=random.Random(44)
for tag,base in [('BaseColor',(35,30,24)),('Normal',(128,128,255)),('ORM',(255,192,0))]:
 a=Image.new('RGB',(2048,1024),base)
 a.paste(Image.open(D.parent/'Ranch/tex'/('T_RanchProps_'+tag+'.png')).convert('RGB').resize((1024,1024)))
 d=ImageDraw.Draw(a)
 if tag=='BaseColor':
  d.rectangle((1024,0,2047,511),(8,18,21))
  for col in range(3):
   for j in range(37):
    x=1035+col*344
    for i in range(r.randint(2,10)):
     d.rectangle((x,8+j*13,x+r.randint(4,26),12+j*13),r.choice([(36,63,59),(58,100,92),(39,81,84)]));x+=29
  d.rectangle((1272,134,1800,367),(16,47,45),outline=(99,151,134),width=6)
  d.rectangle((1276,141,1795,171),(72,124,111))
  for i in range(21):d.rectangle((1340+i*19,275,1353+i*19,308),(130,184,158))
  for i in range(9):d.rectangle((1380+i*34,217,1396+i*34,233),(139,186,164))
  for y in range(0,512,4):d.line((1024,y,2047,y),(10,22,25))
 elif tag=='ORM':
  d.rectangle((1024,0,2047,511),(255,114,10))
 for k in range(2):
  y,x=np.mgrid[0:512,0:512]
  noise=np.random.default_rng(k).normal(0,1,(512,512))
  if tag=='BaseColor':
   rgb=np.array([65,74,73] if k==0 else [99,81,59])
   v=noise*(6 if not k else 12)+7*np.sin(y*.025+x*.015)+6*np.sin(x*.05-y*.011)
   if k:v+=10*np.sin(y*2.35)+6*np.cos(x*2)
   tile=Image.fromarray(np.clip(v[:,:,None]+rgb,0,255).astype('uint8'))
  elif tag=='ORM':tile=Image.new('RGB',(512,512),(244,64,178) if not k else (246,225,0))
  else:tile=Image.new('RGB',(512,512),base)
  if not k:
   pen=ImageDraw.Draw(tile);q=random.Random(10)
   for cx,cy in [(174,290),(379,105)]:
    for j in range(17):
     ang=j*.37+q.random()*.2;p=(cx,cy)
     for n in range(q.randint(3,14)):
      ang+=q.uniform(-.27,.27);b=(p[0]+math.cos(ang)*q.uniform(14,47),p[1]+math.sin(ang)*q.uniform(14,47))
      if tag=='BaseColor':
       pen.line((p,b),(20,21,19),4);pen.line((p,b),(185,192,181),1)
      elif tag=='ORM':pen.line((p,b),(182,187,0),3)
      else:pen.line((p,b),(65,140,235),3)
      p=b
  a.paste(tile,(1024+512*k,512))
 a.save(D/('T_HomeDressing_'+tag+'.png'))
