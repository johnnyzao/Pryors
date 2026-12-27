"""Build the Corner Market family atlas. Run with system Python, NumPy, Pillow and SciPy."""
from pathlib import Path
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as blur

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'Pryors.uproject').is_file())
SHOP = ROOT / 'Assets/Environments/Interiors/Counter/final'
METAL = ROOT / 'Assets/Environments/Shared/SteelProps'
VTD = ROOT / 'Assets/Shared/Materials/Dock07'
FONT = ROOT / 'Content/Slate/Fonts/BarlowCondensed-Bold.ttf'
W, H, PAD = 1024, 2048, 6
sheets = [Image.new('RGB', (W, H), c) for c in [(95,88,74), (128,128,255), (230,134,0)]]
regions = {}
rng = np.random.default_rng(117)
rand = random.Random(117)
channels = ['BaseColor','Normal','ORM']


def pixels(a):
    return Image.fromarray(np.uint8(np.clip(a,0,255)))


def store(name,x,y,w,h,images):
    assert name not in regions and x+w<=W and y+h<=H
    w -= PAD*2
    h -= PAD*2
    regions[name] = x+PAD, y+PAD, w, h
    for channel,(target, im) in enumerate(zip(sheets,images)):
        resized = np.array(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS))
        if name in ('enamel','char','sage','panel','wood','bar','zinc','deep','walnut','brown'):
            # Pressed or rolled edges and dust restricted to the lip of the joint.
            yy,xx=np.mgrid[:h,:w]
            margin=np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))
            bevel=3.8 if h>95 else 1.8
            recess=np.exp(-margin/bevel)
            if channel==1:
                n=resized.astype('f4')/127.5-1
                dy,dx=np.gradient(-4.3*recess)
                n[:,:,0]-=dx
                n[:,:,1]+=dy
                resized=np.uint8(np.clip(127.5+127.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.01),0,255))
            elif channel==2:
                resized[:,:,0]=np.uint8(resized[:,:,0]*(1-.30*recess))
                resized[:,:,1]=np.uint8(resized[:,:,1]*(1-.14*recess))
        target.paste(Image.fromarray(np.pad(resized,((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')),(x,y))


def source(folder,prefix,part):
    x,y,w,h = json.loads((folder/'regions.json').read_text())[part]
    return [Image.open(folder/f'T_{prefix}_{kind}.png').convert('RGB').crop((x,y,x+w,y+h)) for kind in channels]


def shop(part):
    return source(SHOP,'ShopFurniture',part)


def steel(part):
    return source(METAL,'SteelProps',part)


def type_on(d,xy,s,max_width,size,color):
    while size>6:
        font = ImageFont.truetype(str(FONT),size)
        if font.getlength(s)<=max_width:
            break
        size -= 1
    d.text(xy,s,fill=color,font=font,anchor='mm')


def finish(im,height,rough,metal=0,grain=2,ao=None):
    """Height in texels. Colour-independent relief and contact occlusion, positive green for OpenGL."""
    height = blur(height.astype('f4'),.72)
    dy,dx = np.gradient(height)
    n = np.stack([-dx,dy,np.ones_like(dy)],axis=2)
    norm = n/np.linalg.norm(n,axis=2,keepdims=True)
    grain_map = rng.normal(size=height.shape)*grain
    occlusion = np.maximum(blur(height,3)-height,0)*90
    if ao is not None:
        occlusion += ao
    orm = np.stack([252-occlusion,rough+grain_map*1.6+occlusion*.19,metal+np.zeros_like(height)],axis=2)
    return [pixels(np.asarray(im,dtype=float)+grain_map[:,:,None]), pixels(127.5+127.5*norm),pixels(orm)]


# Artwork uses ordinary product names, no pricing or gameplay cues.
paper, pale, ink, wheat = '#e0cfaa','#ede6cf','#282e2d','#d5a755'
red,teal,navy,green = '#993b2b','#30625e','#334757','#596438'
skus = [
    ('Oats',red,paper,'grain'),('Rice',navy,pale,'grain'),('Flour',paper,red,'grain'),('Corn',wheat,navy,'grain'),
    ('Coffee','#402a22',paper,'bean'),('Cocoa','#824631',paper,'bean'),('Tea',green,pale,'leaf'),('Salt','#648486',pale,'wave'),
    ('Pasta',navy,wheat,'grain'),('Beans',red,paper,'bean'),('Peas',green,paper,'bean'),('Tuna',navy,pale,'fish'),
    ('Tomato',red,pale,'fruit'),('Olives',green,pale,'leaf'),('Lentils',paper,green,'bean'),('Sardines',teal,paper,'fish'),
    ('Milk',pale,navy,'wave'),('Orange','#c17a31',pale,'fruit'),('Apple','#78814b',pale,'fruit'),('Cream',paper,teal,'wave'),
    ('Lemon','#d1b25a',teal,'fruit'),('Cola','#832e22',pale,'wave'),('Water','#b4c6bc',navy,'wave'),('Soda',teal,pale,'wave'),
    ('Red','#512627',paper,'hill'),('White',paper,green,'hill'),('Ale','#9d6235',pale,'grain'),('Lager',green,wheat,'grain'),
    ('Sugar',pale,red,'grain'),('Biscuits','#a65e2d',paper,'grain'),('Crisps',wheat,red,'leaf'),('Oil',paper,green,'leaf'),
]


def sleeve(i,text,bg,fg,art):
    w,h=116,180
    im=Image.new('RGB',(w,h),bg)
    d=ImageDraw.Draw(im)
    alt=fg if art!='fruit' else pale
    if i%4==0:
        d.rectangle((4,9,111,170),outline=fg,width=2)
        d.rectangle((7,12,108,167),outline=fg)
    elif i%4==1:
        d.polygon([(0,106),(115,88),(115,158),(0,175)],fill=fg)
        alt=bg
    elif i%4==2:
        d.ellipse((17,83,99,163),fill=fg)
        alt=bg
    else:
        d.polygon([(0,13),(115,13),(115,25),(58,38),(0,25)],fill=fg)
        d.polygon([(0,167),(115,167),(115,155),(58,148),(0,155)],fill=fg)
    for y in (4,7,172,175):
        d.line((0,y,115,y),fill=fg)
    if i%4!=3:
        for x in (45,58,71):
            d.polygon([(x-4,27),(x,24),(x+4,27),(x,30)],fill=fg)
    type_on(d,(58,59),text.upper() if i%3 else text,95,36,fg)
    if i%4!=2:
        d.line((28,83,88,83),fill=fg,width=2)
    if art=='grain':
        for offset in (-19,0,19):
            x=58+offset
            d.line((58+offset*.55,143,x,99),alt,2)
            for k in range(5):
                y=103+k*7
                cx=x-k*offset*.07
                d.polygon([(cx,y+7),(cx+7,y-1),(cx+6,y+5)],fill=alt)
                d.polygon([(cx,y+7),(cx-7,y-1),(cx-6,y+5)],fill=alt)
    elif art=='wave':
        for y in (110,120,130):
            d.line([(x,y+math.sin(x*.15)*3) for x in range(23,94)],alt,4)
        d.ellipse((53,93,61,101),outline=alt,width=2)
    elif art=='bean':
        for cx,cy in [(58,108),(43,129),(73,129)]:
            d.ellipse((cx-11,cy-8,cx+11,cy+8),fill=alt)
            d.line((cx-8,cy-4,cx-3,cy,cx+5,cy,cx+7,cy+3),bg if alt==fg else fg,2)
    elif art=='fish':
        for y in (113,130):
            d.ellipse((31,y-6,75,y+6),fill=alt)
            d.ellipse((35,y-3,38,y),fill=bg if alt==fg else fg)
            d.polygon([(70,y),(83,y-6),(83,y+6)],fill=alt)
    elif art in ('leaf','fruit'):
        d.polygon([(55,109),(63,96),(78,98),(69,107)],fill=alt)
        d.line((55,114,49,98),alt,3)
        if art=='fruit':
            d.ellipse((35,108,80,143),outline=alt,width=4)
            d.arc((41,113,72,136),160,227,alt,3)
        else:
            d.polygon([(49,135),(32,118),(34,108),(47,115)],fill=alt)
            d.polygon([(55,132),(66,113),(85,112),(75,127)],fill=alt)
            d.line((52,142,54,112),alt,2)
    else:
        for k in range(6):
            d.arc((16,114+4*k,85,157+4*k),205,325,alt,2)
            d.arc((57,110+4*k,105,143+4*k),210,294,alt,2)
        d.ellipse((45,99,56,110),fill=alt)
    y,x=np.mgrid[:h,:w]
    edge=np.minimum(x,w-1-x)
    folds=np.minimum(y,h-1-y)
    relief=-1.7*np.exp(-edge/2)-2.4*np.exp(-folds/2)
    relief+=.4*np.sin(y*2.35)*(folds<8)
    relief+=.33*np.cos(x*.17+y*.065)*np.exp(-edge/13)
    relief+=.11*np.asarray(im.convert('L'))/255
    if i in (0,1,2,3,7,8,14,28,30):
        relief+=np.sin((x+y*.04)*.55)*np.exp(-folds/15)*.64
    rough=151-np.asarray(im.convert('L'))*.15+np.clip(14-edge,0,14)*2
    ao=48*np.exp(-edge/4)+55*np.exp(-folds/6)
    return finish(im,relief,rough,grain=3,ao=ao)


for i,sku in enumerate(skus):
    store(sku[0],(i%8)*128,(i//8)*192,128,192,sleeve(i,*sku))


def fruit_skin(rgb,ripeness):
    n=116
    y,x=np.mgrid[:n,:n]
    clouds=blur(rng.normal(size=(n,n)),8)*30
    specks=blur(rng.normal(size=(n,n)),.75)
    colour=np.array(rgb)+clouds[:,:,None]*np.array(ripeness)+specks[:,:,None]*9
    colour -= (np.maximum(0,(y-78)/38)**2*19)[:,:,None]
    return finish(pixels(colour),specks*.27+clouds*.42,123+clouds*14,grain=2)


skins=[((175,52,29),(15,14,1)),((199,116,29),(16,19,4)),((128,145,54),(27,12,1)),((206,165,52),(16,16,2)),
       ((138,37,27),(20,13,5)),((165,93,41),(17,19,9)),((80,108,47),(15,15,7)),((116,79,49),(19,13,2))]
for i,(c,v) in enumerate(skins):
    store('fruit'+str(i),128*i,768,128,128,fruit_skin(c,v))
for i,name in enumerate(('amber','gbottle','bbottle','frost','black','tin','cork','bag')):
    store(name,i*128,896,128,128,steel(name))


def panel(w,h,base,pattern):
    im=Image.new('RGB',(w,h),base)
    inkmap=Image.new('L',(w,h),130)
    d=ImageDraw.Draw(im)
    r=ImageDraw.Draw(inkmap)
    if pattern=='grille':
        for x in range(10,w-10,15):
            for y in (9,62):
                d.rounded_rectangle((x,y,x+8,y+42),3,fill='#232823')
                r.rounded_rectangle((x,y,x+8,y+42),3,fill=12)
    elif pattern=='peg':
        for x in range(10,w,18):
            for y in range(12,h,18):
                d.ellipse((x-2,y-2,x+2,y+2),fill='#242827')
                r.ellipse((x-2,y-2,x+2,y+2),fill=45)
    elif pattern=='rail':
        for y in [2,6,h-6,h-2]:
            d.line((0,y,w,y),fill='#cec8b6',width=2)
            r.line((0,y,w,y),fill=180,width=3)
        for x in (32,225,370):
            d.rectangle((x,9,x+73,41),fill=pale)
            r.rectangle((x,9,x+73,41),fill=144)
            for i in range(4):
                d.line((x+4,15+i*5,x+rand.randint(21,34),15+i*5),ink,2)
            for i in range(x+40,x+68,2):
                if rand.randint(0,5):
                    d.line((i,15,i,35),ink,rand.randint(1,2))
    elif pattern=='flute':
        for y in range(5,h-3,10):
            d.line((0,y,w,y),fill='#69675e',width=2)
            r.line((0,y,w,y),fill=79,width=4)
    elif pattern=='side':
        d.rectangle((12,8,w-12,h-8),fill=paper)
        for y in range(16,69,6):
            d.line((18,y,w-rand.randint(18,34),y),ink,2)
        for x in range(22,w-20,2):
            if rand.randint(0,5):
                d.line((x,80,x,101),ink,rand.randint(1,2))
    elif pattern=='lid':
        for radius in (55,48,42):
            d.ellipse((58-radius,58-radius,58+radius,58+radius),outline='#a29f91',width=3)
            r.ellipse((58-radius,58-radius,58+radius,58+radius),outline=178,width=3)
        d.rounded_rectangle((46,40,70,78),9,outline='#797a74',width=4)
        r.rounded_rectangle((46,40,70,78),9,outline=213,width=5)
        d.ellipse((54,48,62,56),fill='#868579')
    elif pattern=='case':
        d.rectangle((w//2-14,0,w//2+14,h),fill='#af8a5a')
        r.rectangle((w//2-14,0,w//2+14,h),fill=149)
        d.rectangle((9,h-62,112,h-9),fill=pale)
        for i in range(6):
            d.line((15,h-56+i*7,rand.randint(31,67),h-56+i*7),ink,2)
        for i in range(75,104,2):
            if rand.randint(0,5):
                d.line((i,h-54,i,h-20),ink,rand.randint(1,2))
        for i in range(2):
            x=w-46+i*18
            d.line((x,h-12,x,h-37),ink,3)
            d.polygon([(x-6,h-30),(x,h-42),(x+6,h-30)],fill=ink)
    elif pattern=='bin':
        for y in range(12,h-10,24):
            for x in range(7,w-33,38):
                d.rounded_rectangle((x,y,x+33,y+10),4,fill='#22251f')
                r.rounded_rectangle((x,y,x+33,y+10),4,fill=32)
    y,x=np.mgrid[:h,:w]
    edge=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))
    relief=(np.asarray(inkmap,dtype=float)-130)/28-1.6*np.exp(-edge/2)
    return finish(im,relief,155 if pattern in ('case','side') else 110,68 if pattern in ('lid','grille') else 0,
                  grain=3.1,ao=38*np.exp(-edge/4))


store('wood',0,1024,512,256,shop('wood'))
store('char',512,1024,256,384,steel('p_char'))
store('enamel',768,1024,256,384,steel('p_cream'))
store('grille',0,1280,512,128,panel(500,116,'#aaa99e','grille'))
store('panel',0,1408,256,256,panel(244,244,'#79766c','peg'))
store('sage',256,1408,256,256,steel('p_green'))
store('zinc',512,1408,256,256,[Image.open(VTD/'steel'/f'steel_{c}.png') for c in ['basecolor','normal','orm']])
store('deep',768,1408,256,256,shop('deep'))
store('rail',0,1664,512,64,panel(500,52,'#605e53','rail'))
store('brown',0,1728,512,64,shop('woodedge'))
store('bar',512,1664,512,64,shop('rail'))
store('post',512,1728,512,64,shop('post'))
store('side',0,1792,128,128,panel(116,116,'#b09a72','side'))
store('lid',128,1792,128,128,panel(116,116,'#c7c5b8','lid'))
store('flute',0,1920,256,128,panel(244,116,'#adae9c','flute'))
store('case',256,1792,256,256,panel(244,244,'#bc996e','case'))
store('bin',512,1792,256,128,panel(244,116,'#465142','bin'))
store('walnut',512,1920,256,128,steel('walnut'))
store('card',768,1792,128,128,steel('card'))
store('light',896,1792,128,128,steel('light'))
store('stamp',768,1920,128,128,steel('label'))
store('button',896,1920,128,128,shop('screen'))
for sheet,kind in zip(sheets,channels):
    sheet.save(HERE/f'T_CornerStock_{kind}.png')
(HERE/'regions.json').write_text(json.dumps(regions,indent=2)+'\n')
