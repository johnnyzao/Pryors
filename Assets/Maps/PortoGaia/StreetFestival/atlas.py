"""Compose one reusable OpenGL PBR trim sheet from the approved VTD surfaces."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
root=Path(__file__).resolve().parent
lib=root.parents[2]/'Shared/Materials/Dock07'
n=512
y,x=np.indices((n,n))
rng=np.random.default_rng(33)
colors=['ac3432','e7d9b8','286563','cc9037','355473','373331','b6b5aa','976441','ae3832','b9322d','37302b','dfc88d','617543','8c392b','e9dbb9','c4b38b']
sheets=[Image.new('RGB',(2048,2048)) for _ in range(3)]
for i,col in enumerate(colors):
    key='lamp' if i in (5,10) else 'steel' if i in (6,15) else 'ochre'
    def read(ch):
        return np.array(Image.open(lib/key/(key+'_'+ch+'.png')).convert('RGB').resize((n,n)),float)
    base=read('basecolor').mean(2)
    normal=read('normal')
    orm=read('orm')
    tone=np.array(list(bytes.fromhex(col)))
    c=np.ones((n,n,3))*tone
    h=np.zeros((n,n))
    if i==8:
        q=((x//32%2)+(y//32%2))*.41
        c=c*(1-q[:,:,None])+q[:,:,None]*[250,236,206]
    if i==9:
        c[x//64%2==1]=[231,219,192]
        h=np.sin(x*np.pi/32)*2
    if i in (0,1,2,8,9):
        h+=np.sin(x/12+np.sin(y/52))*1.6
        c[(y<23)|(y>488)]*=1.13
        c[(y==18)|(y==493)]*=.53
    if i==7:
        h=np.sin(y*.57+2*np.sin(x/100+y/15))+np.sin(y*.16+np.sin(x/74))*2
        c+=h[:,:,None]*6
    if i==10:
        c+=rng.normal(0,20,(512,512,1))
        orm[:,:,2]=0
    if i==15:
        c+=np.sin(y/44)[:,:,None]*28
        c[(x%92<12)&(y>60)&(y<450)]*=.34
        orm[:,:,2]=0
    if i==14:
        im=Image.fromarray(c.astype('uint8'))
        pen=ImageDraw.Draw(im)
        for j in range(3):
            a=82+j*174
            pen.polygon([(a-31,97),(a+30,144),(a+18,222),(a,333),(a-24,231)],'#224848')
            pen.polygon([(a,310),(a-30,367),(a+30,367)],'#224848')
            pen.ellipse((a-14,142,a-6,150),fill='#f8edd4')
        for z in [35,445]:pen.line((0,z,512,z),fill='#a72c2e',width=11)
        c=np.array(im,float)
    dy,dx=np.gradient(h)
    normal[:,:,0]-=dx*29
    normal[:,:,1]+=dy*29
    c*=np.clip(base/base.mean(),.72,1.26)[:,:,None]
    for out,m in zip(sheets,[c,normal,orm]):
        out.paste(Image.fromarray(np.uint8(np.clip(m,0,255))),((i%4)*512,(i//4)*512))
for s,k in zip(sheets,['Color','Normal','ORM']):s.save(root/f'T_Festival_{k}.png')
