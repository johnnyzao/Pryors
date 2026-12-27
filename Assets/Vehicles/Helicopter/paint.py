from PIL import Image,ImageDraw
import numpy as np
from scipy.ndimage import gaussian_filter
size=(4096,1024)
height=Image.new("L",size,128)
d=ImageDraw.Draw(height)
def pt(u,v):return (int((u-100)*3.75),int((v-460)*2.6))
def seam(points,gap=15,line=True):
    if line:d.line([pt(*p) for p in points],fill=52,width=2)
    for a,b in zip(points,points[1:]):
        n=max(1,int(np.linalg.norm(np.subtract(a,b))/gap))
        for t in (np.arange(n)+.5)/n:
            x,y=pt(*np.add(a,np.subtract(b,a)*t))
            for shift in ([9,-9] if line else [0]):
                x1=x+shift
                d.ellipse((x1-3,y-2,x1+3,y+2),fill=67)
                d.ellipse((x1-2,y-1,x1+2,y+1),fill=171)
for a,b,c,e in [(620,591,628,708),(713,594,721,680),(818,596,824,669),(898,593,904,655),(990,587,995,646),(1049,585,1056,645),(404,510,400,564),(445,507,454,569),(480,505,493,576),(548,510,565,580)]:
    seam([(a,b),(c,e)],10)
for p in [[(120,752),(345,757),(504,754),(540,746),(552,725),(603,719)],[(363,562),(482,568),(590,585),(645,601)],[(525,573),(552,609),(622,622),(1075,614)],[(1046,596),(1132,478),(1158,479),(1111,719),(1080,721),(1044,635)]]:
    seam(p,16)
for a,b in [(260,326),(433,510)]:
    seam([(a,766),(b,766)],13,False)
h=gaussian_filter((np.array(height,dtype='f')-128)/100,.73)
y,x=np.ogrid[:1024,:4096]
soot=np.exp(-((x-1978)/157)**2-((y-345)/33)**2)
grain=np.random.default_rng(42).standard_normal(h.shape).astype('f')
def save(name,vals):
    Image.fromarray(np.stack([np.broadcast_to(v,h.shape) for v in vals],-1).clip(0,255).astype('uint8')).save(name+'.png')
shade=h*170+grain*1.25
save('EnamelColor',[base+shade-k*soot for base,k in [(233,48),(231,55),(226,65)]])
dy,dx=np.gradient(h)
save('EnamelNormal',[128-dx*178,128+dy*178,255])
save('EnamelORM',[255+h*100,86-h*53+grain*2+37*soot,0])
