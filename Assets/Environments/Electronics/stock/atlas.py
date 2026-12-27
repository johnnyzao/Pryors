"""Build the common stock trim sheet. Run once with system Python, never on import into Blender."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy.ndimage import gaussian_filter
D=Path(__file__).resolve().parent
A=D.parents[2]/'Assets'
S=A/'Environments/Shared/SteelProps'
F=A/'Interface/Fonts/BarlowCondensed-Bold.ttf'
tiles=json.loads((S/'regions.json').read_text())
rng=np.random.default_rng(7546)
atlas=[Image.new('RGB',(1024,1024),c) for c in [(45,45,46),(128,128,255),(255,145,0)]]
regions={}
def plate(name,x,y,w,h,base,rough=140,metal=0,style='',draw=None,scale=1):
    w-=10;h-=10;x+=5;y+=5
    regions[name]=[x+1,y+1,w-2,h-2]
    Y,X=np.mgrid[:h,:w]
    noise=rng.normal(size=(h,w))
    H=noise*.038
    o=np.zeros((h,w,3))+[252,rough,metal]
    if type(base)==str:
        if base=='rubber':
            key=A/'Shared/Materials/Dock07/rubber'
            images=[Image.open(key/f'rubber_{c}.png').convert('RGB').crop((30,50,30+w*2,50+h*2)) for c in ('basecolor','normal','orm')]
        else:
            u,v,a,b=tiles[base]
            images=[Image.open(S/f'T_SteelProps_{c}.png').convert('RGB').crop((u,v,u+a,v+b)) for c in ('BaseColor','Normal','ORM')]
        rgb,n,source=[np.array(im.resize((w,h)),float) for im in images]
        rgb*=scale
        o[:,:,1]+=(source[:,:,1]-source[:,:,1].mean())*.75
        if base=='walnut':
            rgb+=gaussian_filter(noise,(.65,7))[:,:,None]*38
            H=gaussian_filter(noise,(.45,3))*.22
    else:
        rgb=np.zeros((h,w,3))+base
    rgb+=noise[:,:,None]*2.1
    r=np.hypot(X-w*.5,Y-h*.5)/min(w,h)*2
    theta=np.arctan2(Y-h*.5,X-w*.5)
    if style=='brush':
        H+=gaussian_filter(noise,(.4,6))*.3
    if style=='grip':
        H=gaussian_filter(noise,.75)*.63
        rgb+=H[:,:,None]*30
    if style=='mesh':
        H=.20*np.cos(X*1.57)*np.cos(Y*1.57)
        rgb+=H[:,:,None]*70
        o[:,:,0]-=(.2-H)*160
    if style=='spin':
        H+=np.sin(r*113)*.07
        rgb+=np.sin(r*113)[:,:,None]*7
    if style=='cone':
        H+=np.cos(r*170)*.055
        for radius,width,clr in [(.94,.06,106),(.88,.02,22),(.81,.048,44),(.78,.013,16),(.725,.036,80),(.34,.013,20)]:
            k=(abs(r-radius)<width)
            H[k]+=np.sin((r[k]-radius)/width*1.57+1.57)*1.1
            rgb[k]=clr
        rgb[r<.335]=[33,35,36]
        o[:,:,1]=np.where(r>.85,93,165)
        o[:,:,2]=np.where(r>.91,130,0)
        for t in np.arange(6)*np.pi/3:
            ds=np.hypot(X-w*(.5+.47*np.cos(t)),Y-h*(.5+.47*np.sin(t)))
            rgb[ds<4]=25;rgb[ds<2]=102; H[ds<4]-=.7
    if style=='optics':
        H*=.015
        rgb[:]=[9,15,20]
        for radius,colour in [(.9,[43,43,42]),(.855,[12,12,13]),(.785,[34,43,47]),(.75,[18,33,38]),(.56,[20,24,39]),(.43,[7,9,13])]:
            rgb[r<radius]=colour
        H+=(np.sin(105*r)*.1)*(r>.75)
        o[:,:,1]=np.where(r<.755,26,105)
        o[:,:,2]=np.where(r<.755,90,25)
    if style=='knurl':
        H+=np.cos(X*np.pi*2/5)*.22
        rgb+=H[:,:,None]*40
    if style=='glass':
        H*=.04
    if draw:
        im=Image.fromarray(np.uint8(rgb.clip(0,255)))
        d=ImageDraw.Draw(im)
        hmap=Image.new('L',(w,h),128)
        draw(d,ImageDraw.Draw(hmap),w,h)
        H+=(np.array(hmap,float)-128)/62
        rgb=np.asarray(im,float)+noise[:,:,None]*1.4
    dy,dx=np.gradient(gaussian_filter(H,.52))
    normal=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normal=128+127*normal/np.linalg.norm(normal,axis=-1,keepdims=True)
    o[:,:,1]+=noise*2 if style=='glass' else noise*5+H*13
    o[:,:,0]-=np.clip(gaussian_filter(H,3)-H,0,1)*90
    for target,data in zip(atlas,[rgb,normal,o]):
        target.paste(Image.fromarray(np.uint8(np.pad(data.clip(0,255),((5,5),(5,5),(0,0)),mode='edge'))),(x-5,y-5))
def txt(d,x,y,s,c,size=10):
    d.text((x,y),s,c,font=ImageFont.truetype(str(F),size),anchor='mm')
ink=(21,22,22);white=(232,225,199);red=(158,58,35);grey=(72,76,77)
def tuner(d,h,w,b):
    d.rectangle((19,15,389,79),(19,24,24),outline=grey,width=3)
    h.rectangle((19,15,389,79),30)
    for i in range(2):
        u=26+59*i
        d.rectangle((u,23,u+53,70),(207,186,148),outline=ink,width=2)
        d.arc((u+2,37,u+51,86),204,335,ink,2)
        d.line((u+25,68,u+13+8*i,36),red,2)
        txt(d,u+26,53,'VU',ink)
    for i in range(71):
        u=154+i*3.2
        d.line((u,42,u,49 if i%5 else 55),white,1)
        if i%10==0:txt(d,u,32,str(88+i*2//7),white,11)
    d.line((290,21,290,72),(233,100,58),3)
    d.line((149,61,379,61),white,1)
    for u in (50,111,172,233,294,416):
        for i in range(11):
            a=2.3+i*.485;R=21 if u<400 else 33
            d.line((u+R*np.cos(a),116+R*np.sin(a),u+(R+4)*np.cos(a),116+(R+4)*np.sin(a)),ink)
    for u in (341,365):
        d.ellipse((u-7,109,u+7,123),ink,outline=grey,width=2)
        h.ellipse((u-7,109,u+7,123),15)
    for u in (8,493):
        for y in (8,141): d.ellipse((u-2,y-2,u+2,y+2),grey)
def vents(d,h,w,b):
    for i in range(35):
        for j in range(3):
            loc=(42+i*12,14+j*37,47+i*12,44+j*37)
            d.rounded_rectangle(loc,2,ink);h.rounded_rectangle(loc,2,21)
def keyboard(d,h,w,b):
    d.rounded_rectangle((24,23,w-24,187),5,ink)
    h.rounded_rectangle((24,23,w-24,187),5,48)
    for j,row in enumerate(('1234567890123456','~1234567890-=','QWERTYUIOP[]','ASDFGHJKL;', 'ZXCVBNM,./','')):
        start=(28,28,60,63,78,158)[j]
        t=26+j*27
        k=28 if j==0 else 31
        def key(x,x2,s=''):
            d.rounded_rectangle((x,t,x2-3,t+23),3,(42,45,48),outline=(57,61,64))
            h.rounded_rectangle((x,t,x2-3,t+23),3,200)
            if s:txt(d,(x+x2)/2,t+11,s,(183,183,181),10)
        for i,c in enumerate(row):key(start+i*k,start+(i+1)*k,c if j else '')
        if j==5:
            for a,c in zip((28,59,90,121,158,324,355,386,417,448),(59,90,121,158,324,355,386,417,448,480)):key(a,c)
        elif j:
            if start>28:key(28,start)
            key(start+len(row)*k,480)
    d.rounded_rectangle((164,197,336,293),5,(56,59,63),outline=(20,22,24),width=2)
    h.rounded_rectangle((164,197,336,293),5,85)
def terminals(d,h,w,b):
    d.rectangle((22,20,280,b-20),ink); h.rectangle((22,20,280,b-20),44)
    for j in range(2):
        for i in range(8):
            x=43+i*30;y=44+j*39
            d.ellipse((x-9,y-9,x+9,y+9),red if j else white,outline=grey,width=2)
            d.ellipse((x-4,y-4,x+4,y+4),ink)
    for i in range(5): d.rectangle((320,30+i*15,434,35+i*15),ink)
    d.rectangle((460,65,487,93),ink)
def barrel(d,h,w,b):
    d.rectangle((0,0,w,37),ink)
    d.rectangle((0,b-29,w,b),ink)
    for i in range(48):
        x=i*w/48
        d.line((x,25,x,36),white)
        if not i%3:txt(d,x,14,('2','2.8','4','5.6','8','11','16','22')[i//3%8],white,13)
    for i in range(19):
        txt(d,12+i*27,b-15,str(i+1),white if i%4 else red,12)
def carton(i):
    def draw(d,h,w,b):
        tone=[(114,53,40),(66,83,84),(93,101,78)][i]
        d.rectangle((0,b-38,w,b),tone)
        d.rectangle((0,0,w,5),tone); h.line((0,7,w,7),41,2)
        if i==0:
            d.arc((23,38,w-23,169),155,385,ink,width=10)
            for x in (20,w-48):
                d.rounded_rectangle((x,114,x+28,164),10,ink)
                d.rounded_rectangle((x+4,119,x+24,157),5,grey,outline=(131,130,129))
        elif i==1:
            d.rounded_rectangle((18,72,w-18,151),5,ink)
            d.rectangle((54,57,89,85),ink)
            for r,c in ((33,grey),(29,white),(27,ink),(15,grey),(12,ink)):d.ellipse((77-r,111-r,77+r,111+r),c)
        else:
            d.rounded_rectangle((37,35,w-37,175),10,ink)
            d.rounded_rectangle((42,40,w-42,169),6,grey)
            d.ellipse((77,43,80,46),ink)
        for x in range(13,62,7): d.line((x,b-24,x,b-14),white,3)
        d.rectangle((94,b-30,w-10,b-7),white)
        for x in range(99,w-12,3):d.line((x,b-27,x,b-10),ink,int(rng.integers(1,3)))
    return draw
plate('tuner',0,0,512,160,'steel',86,134,'brush',tuner)
plate('vent',0,160,512,140,(63,64,65),125,58,'brush',vents)
plate('keys',0,300,512,320,(66,69,72),113,60,'brush',keyboard)
plate('rear',0,620,512,140,(68,69,70),131,78,'brush',terminals)
for i,c in enumerate(((201,193,170),(170,169,157),(213,209,196))):plate('carton'+str(i),170*i,760,170,264,c,181,0,'',carton(i))
plate('wood',512,0,256,256,'walnut',138,0,scale=1.36)
plate('cone',768,0,256,256,(70,69,66),161,0,'cone')
plate('barrel',512,256,512,128,(42,42,41),104,12,'knurl',barrel)
for i,(name,base,rough,metal,style) in enumerate([
    ('silver','steel',84,142,'brush'),('black','black',107,29,'brush'),('mesh',(39,40,40),174,0,'mesh'),('leather',(33,33,33),145,0,'grip'),
    ('turned',(189,189,182),75,160,'spin'),('glass',(17,23,29),43,60,'glass'),('rubber','rubber',147,0,'grip'),('rim',(64,66,69),96,89,'spin'),
    ('dial','dial',83,116,'spin'),('ink',(17,18,19),138,0,''),('blue',(72,84,86),133,0,''),('red',(120,57,40),137,0,''),
    ('paper',(175,164,145),177,0,''),('dark',(47,50,53),133,15,''),('green',(89,98,78),151,0,''),('pearl',(165,161,146),93,5,''),
    ('lens',(13,13,16),50,50,'optics'),('rib',(47,49,50),130,24,'knurl'),('grille','grille',144,24,''),('bronze','brass',105,125,'brush')]):
    plate(name,512+i%4*128,384+i//4*128,128,128,base,rough,metal,style)
for channel,im in zip(('BaseColor','Normal','ORM'),atlas):
    im.save(D/f'T_Stock_{channel}.png')
(D/'regions.json').write_text(json.dumps(regions,indent=2))
