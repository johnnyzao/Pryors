"""One shared material. Bake the dial with panels.py and height.py first."""
import json, sys, os
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

D=Path(__file__).resolve().parent
root=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
sys.path.insert(0,str(Path(os.environ.get('VTD_DIR',root/'output/pharmacy-gaia-01/surfaces/vtd'))/'tools'))
import layer_composite as vtd
os.chdir(D)
source=root/'Assets/Environments/Shared/SteelProps'
atlas=Image.open(source/'T_SteelProps_BaseColor.png')
regions=json.loads((source/'regions.json').read_text())
N=1024
A=np.empty((N,N,7),'f')
A[:]=[65,35,22,.55,0,.5,1]
R={}
rng=np.random.default_rng(35862)
def put(name,x,y,w,h,base):
    R[name]=[x,y,w,h]
    Y,X=np.mgrid[:h,:w]
    u,v=(X+.5)/w,(Y+.5)/h
    def noise(s):
        a=blur(rng.normal(size=X.shape),s)
        return a/max(a.std(),.00001)
    def tile(key):
        a,b,c,d=regions[key]
        return np.asarray(atlas.crop((a,b,a+c,b+d)).resize((w,h),Image.Resampling.BICUBIC),'f')
    g=noise(.38); t=noise(3); f=noise(11)
    E=np.minimum.reduce([X,Y,w-X-1,h-Y-1])
    shade=np.exp(-E/11)
    rough,metal,height,ao=.5,0,.5+.013*g,1-.21*shade
    col=np.array(base,dtype=float)[None,None,:]*(1+.035*g+.025*t+.045*f)[:,:,None]
    def blend(c,b):
        nonlocal col
        m=np.clip(b,0,1)[:,:,None]
        col=col*(1-m)+m*c
    if name in ('wood','front','edge'):
        grain=noise((.52,10)); curl=noise((2.3,25))
        col=tile('walnut')*(.95+.11*grain+.07*curl+.063*g+.04*f)[:,:,None]
        rough=.455+.041*grain+.03*g
        height=.52+.018*grain+.007*g+.01*curl
        blend([173,107,62],.25*shade*(.7+.35*t))
        if name=='front':
            chips=np.zeros_like(u)
            for x0,y0,rx,ry,s in [(.886,.025,.023,.018,.14),(.969,.043,.017,.024,-.9),(.854,.044,.005,.015,0),(.171,.95,.003,.009,0),(.238,.94,.006,.014,.15),(.306,.965,.011,.019,-.3),(.341,.957,.003,.009,0)]:
                q=((u-x0)/rx)**2+((v-y0-s*(u-x0))/ry)**2
                chips=np.maximum(chips,np.clip((1-q)*4+.84*g+.76*t,0,1))
            blend([217,174,128],chips*.89); height-=chips*.085;rough+=.24*chips
            Image.fromarray((chips*255).astype('uint8')).save('chips.png')
        if name=='edge':
            blend([173,108,61],.30+.1*t)
            rough-=.06
    if name in ('lining','velvet','roll','shade'):
        nap=tile('velvet').mean(2)
        col=col*[.765,.68,.72]*np.clip(.82+.18*nap/33+.107*g+.018*t-.019*f,.69,1.33)[:,:,None]
        height=.48+.016*g+.009*t; rough=.86+.038*g+.019*f
        if name=='lining':
            seam=np.minimum.reduce([X-17,Y-17,w-X-18,h-Y-18])
            stitch=np.exp(-.6*seam**2)*(((np.where(np.minimum(X,w-X)<np.minimum(Y,h-Y),Y,X)+.24*t)%11)<8)
            blend([144,56,66],stitch*(.70+.14*t)); height+=.063*stitch
            height-=.065*np.exp(-.12*(seam-2)**2)
            ao=1-.49*shade-.14*np.exp(-.1*(seam-3)**2)
            blend([147,48,64],.19*np.exp(-((u-.14)**2+(v-.84)**2)/.027))
        if name=='roll':
            ao=1-.56*(np.abs(2*v-1)**3); height+=.11*np.sin(v*np.pi)
    if name in ('brass','gold','lock','hinge','chain'):
        metal=.43 if name in ('brass','lock','hinge') else .52
        rough=.32+.032*g+.027*t if metal<.5 else .234+.026*g
        height=.5+.012*noise((.4,6))+.006*g
        if name in ('brass','lock','hinge'):
            col=col*.73+tile('brass')*.23
            col*=(1+.09*t+.037*g)[:,:,None]
        if name=='chain':
            link=np.sin(2*np.pi*u*12)
            height+=.13*link
            col*=(.88+.20*link)[:,:,None]
        if name in ('lock','hinge'):
            Xs=np.minimum(u,1-u)
            Ys=np.minimum(v,1-v) if name=='lock' else abs(.5-v)
            r=np.hypot((Xs-.105)*w,(Ys-(.22 if name=='lock' else 0))*h)
            b=np.clip(7.5-r,0,1)
            blend([78,42,18],np.exp(-.45*(r-7.9)**2)); height+=.14*b-.12*np.exp(-.3*(r-8)**2)
            ao-=.4*np.exp(-.3*(r-8)**2)
            if name=='lock':
                cut=np.maximum(((u-.5)**2+((v-.375)*.52)**2)<.007,(abs(u-.5)<.029+.052*(v-.4))&(v>.4)&(v<.78)).astype(float)
                blend([23,13,9],cut);height-=.28*blur(cut,1);ao-=.42*cut
    if name=='dial':
        dial=np.array(Image.open('dial.png').resize((w,h),Image.Resampling.LANCZOS),'f')/65535.
        ink=np.clip((dial-.115)*12,0,1)
        radius=np.hypot(u-.5,v-.5)
        col*=(.89+.10*np.sin(np.arctan2(v-.5,u-.5)*8)+.06*g)[:,:,None]
        blend([255,214,129],ink);height=.48+.27*dial;metal=.15+.32*ink;rough=.23+.022*g
        ao=1-.4*np.clip((radius-.415)*10,0,1)
    if name in ('strap','stay'):
        ridge=noise((.48,5))
        height=.51+.014*ridge+.012*g
        col*=(1+.064*ridge+.07*g)[:,:,None]
        if name=='strap':
            m=np.exp(-.22*(np.minimum(X,w-X)-12)**2)*((Y%22)<15)
            blend([219,174,105],m);height+=.13*m
        else:
            height+=.024*np.cos(X*2.7+Y*.8)
    if name.startswith('gem') or name.startswith('ice'):
        rough=.12;metal=.24;height=.5+.001*g
    a=np.stack([*col.transpose(2,0,1),*np.broadcast_arrays(rough+u*0,metal,height,ao)],axis=-1)
    A[y-6:y+h+6,x-6:x+w+6]=np.pad(a,((6,6),(6,6),(0,0)),mode='edge')
put('lining',8,8,568,344,[103,22,39])
put('wood',8,368,568,284,[0]*3)
put('front',8,668,860,144,[0]*3)
put('edge',8,828,567,42,[0]*3)
put('velvet',592,8,424,289,[103,22,40])
put('roll',592,313,256,98,[101,22,38])
put('shade',864,313,152,98,[59,12,25])
put('dial',592,427,224,224,[19,36,64])
put('strap',832,427,100,225,[101,52,29])
put('stay',948,427,68,226,[99,60,32])
put('lock',8,886,218,122,[153,101,47])
put('hinge',242,886,176,58,[153,101,47])
put('brass',242,960,333,48,[153,101,47])
put('gold',591,828,425,66,[223,166,78])
put('chain',591,910,425,38,[249,197,97])
for i,c in enumerate([[13,92,69],[25,152,105],[8,60,55],[72,183,135],[211,226,240],[250,248,237],[153,174,203],[197,204,215]]):
    put(('gem' if i<4 else 'ice')+str(i%4),592+53*i,964,37,44,c)
put('dark',884,670,132,142,[28,15,12])
Path('regions.json').write_text(json.dumps(R,indent=2))
Path('input').mkdir(exist_ok=True)
def save(file,arr):
    Image.fromarray(np.uint8(np.clip(arr,0,1)*255+.5)).save(file)
for name,a in zip(['basecolor','roughness','metallic','height','ao'],[A[:,:,:3]/255,*A[:,:,3:].transpose(2,0,1)]):
    save('input/'+name+'.png',a)
recipe={'size':1024,'bbox_size':[.30,.24,.24],'microsurface':False,'height_normal_strength':4.8,'ambient_occlusion':'input/ao.png','layers':[{'name':'Fitted tray','textures':'input','height_normal':0,'height_edge':'sharp'}]}
Path('recipe.json').write_text(json.dumps(recipe,indent=2))
work=D/'work'
work.mkdir(exist_ok=True)
ctx,story=vtd.build_context(recipe,D,work,1024)
result,report=vtd.composite_layers(recipe['layers'],ctx,D,work,1024,None,story)
norm=vtd.normal_from_height(result['height'],recipe['height_normal_strength'])
save('T_Valuables_Normal.png',vtd.encode_normal(norm))
save('T_Valuables_BaseColor.png',result['basecolor'])
save('T_Valuables_ORM.png',np.stack([A[:,:,6],result['roughness'],result['metallic']],axis=2))
print('VTD',report)

