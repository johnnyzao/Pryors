from pathlib import Path
import numpy as np,json
from PIL import Image,ImageDraw,ImageFilter,ImageFont
d=Path(__file__).parent
d.mkdir(exist_ok=True)
r={'glass':[12,12,490,270],'case':[12,300,320,186],'bevel':[352,300,142,76],'metal':[352,396,142,90],'back':[12,506,488,279],'keys':[12,804,488,178],'led':[16,995,84,18],'pad':[116,995,330,18]}
(d/'regions.json').write_text(json.dumps(r))
base=Image.new('RGB',(512,1024),(40,42,45));b=ImageDraw.Draw(base)
rough=Image.new('L',base.size,134);height=Image.new('L',base.size,110);metal=Image.new('L',base.size,0)
h=ImageDraw.Draw(height);q=ImageDraw.Draw(rough);m=ImageDraw.Draw(metal)
for k,(x,y,w,l) in r.items():
 area=(x-5,y-5,x+w+5,y+l+5)
 if k in ['metal','bevel']:b.rectangle(area,(78,82,85));m.rectangle(area,172);q.rectangle(area,92)
 if k=='pad':b.rectangle(area,(27,33,34))
 if k=='led':b.rectangle(area,(138,223,202))
 if k=='glass':
  q.rectangle(area,43)
  for j in range(l+9):
   t=1-j/(l+9)
   b.line((x-5,y-5+j,x+w+4,y-5+j),fill=(int(13+16*t),int(21+23*t),int(26+26*t)))
 if k=='back':
  for row in [32,38,227]:
   for i in range(58):
    p=x+42+i*7
    a=(p,y+row,p+3,y+row+3)
    b.rectangle(a,(9,11,13));h.rectangle(a,45)
  for X in [x+22,x+w-22]:
   for Y in [y+20,y+l-20]:
    b.ellipse((X-3,Y-3,X+3,Y+3),(16,18,19));h.ellipse((X-3,Y-3,X+3,Y+3),61)
 if k=='keys':
  b.rectangle(area,(16,19,20))
  for j in range(6):
   widths=[[1]*15,[1]*13+[2],[1.5]+[1]*12+[1.5],[1.8]+[1]*11+[2.2],[2.25]+[1]*10+[2.75],[1.25]*3+[6.25]+[1.25]*4][j]
   X=x+8
   for a in widths+[.23]+[1]*4:
    Y=y+6+28*j;w1=24.6*a
    if a>.3:
     box=(round(X),Y,round(X+w1-3),Y+23)
     b.rounded_rectangle(box,3,(54,59,61));h.rounded_rectangle(box,3,179);q.rounded_rectangle(box,3,101)
     if a<5:b.line((X+5,Y+6,X+10,Y+6),fill=(179,185,180),width=2)
    X+=w1
rng=np.random.default_rng(42)
def save(tag,arr):Image.fromarray(np.uint8(np.clip(arr,0,255))).save(d/('T_OfficeDetail_'+tag+'.png'))
save('BaseColor',np.array(base,dtype=float)+rng.normal(0,1.9,(1024,512,1)))
v=np.asarray(height.filter(ImageFilter.GaussianBlur(1)),float);dy,dx=np.gradient(v)
n=np.dstack((-dx,dy,np.full_like(dx,42)));n/=np.linalg.norm(n,axis=2,keepdims=True)
save('Normal',127.5*(1+n))
save('ORM',np.dstack((np.minimum(255,144+v),np.asarray(rough)+rng.normal(0,3,v.shape),metal)))
