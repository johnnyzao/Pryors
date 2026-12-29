"""Build the repeating rabelo trim sheet. Run from the project root."""
from pathlib import Path
import numpy as np, os, sys, json
from PIL import Image
from scipy.ndimage import gaussian_filter as blur
here=Path(__file__).resolve().parent
root=here.parents[3]
work=root/'output/porto06-model'
sys.path.insert(0,str(Path(os.getenv('VTD_ROOT',root/'output/pharmacy-gaia-01/surfaces/vtd'))/'tools'))
import layer_composite as vt
rng=np.random.default_rng(632)
def save(file,a):
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(file)
def field(h,w):
    a=blur(rng.normal(size=(256,2048)),(h,w),mode='wrap')
    return a/a.std()
y,x=np.mgrid[:256,:2048]
colors=[(47,41,36),(148,45,33),(156,114,75),(106,77,54),(178,135,86),(49,47,44),(167,149,116),(218,199,160)]
sheets=[]
for i,col in enumerate(colors):
    knots=field(18,75)
    pores=field(.55,4)
    wear=field(3,12)
    dust=field(.5,.5)
    ring=np.sin(y*.74+knots*3+wear*.17)
    grain=ring*2.7+pores*3.8+wear*3+knots*5+dust*2
    height=grain*.037
    ao=250+pores*2
    rough=169+wear*7+grain*.7
    metal=np.zeros_like(grain)
    if i==5:
        def shared(t):
            return np.array(Image.open(root/f'Assets/Shared/Materials/Dock07/lamp/lamp_{t}.png').convert('RGB').resize((1024,1024)),float)[:256].repeat(2,axis=1)
        grain=shared('basecolor').mean(2)
        grain=grain-grain.mean()+dust*2
        ao,rough,metal=shared('orm').transpose(2,0,1)
        metal=np.maximum(metal,96)
        rough=rough*.6+72
        height=grain*.024
    if i==6:
        height=np.sin((x*2*np.pi/32+y*.11))*1.6+dust*.2
        grain=height*11+dust*4
    rgb=grain[...,None]+col
    if i in (0,1,2,4):
        # Four staggered plank courses, recessed caulking and paired plugs.
        seam=np.minimum(y%64,64-y%64)
        end=(x+(y//64)*541)%1024
        gap=np.minimum(seam,np.minimum(end,1024-end))
        recess=np.exp(-(gap/1.6)**2)
        plugs=(((np.abs(end-512)-498)**2+(np.abs(y%64-32)-20)**2)<6)
        height-=recess*3+plugs*.8
        ao=ao-90*recess-34*plugs
        rgb-=((.43*recess+.32*plugs)[...,None])*rgb
        rgb+=((gap<5)&(gap>2))[...,None]*7
    if i==1:
        # Flat trim contact mask, independent of unique hull geometry.
        d=work/'paint';d.mkdir(exist_ok=True)
        for k,a in [('basecolor',rgb),('roughness',rough),('metallic',metal),('ao',ao),('normal',np.zeros_like(rgb)+[128,128,255]),('wear',np.clip((wear*.25+dust*.15+.72*np.exp(-(seam/5)**2)-.76)*2,0,1)*255)]:
            save(d/(k+'.png'),np.vstack([a]*8))
        for k,a in [('position',np.dstack((x/8,255-y,x*0+127))),('world_space_normals',np.zeros_like(rgb)+[128,128,255]),('ambient_occlusion',x*0+255),('curvature',x*0+128)]:
            save(d/(k+'.png'),np.vstack([a]*8))
        recipe=dict(size=2048,bbox_size=[6,6,.001],maps=str(d),ambient_occlusion='ao.png',height_normal_strength=0,microsurface=False,wear='medium',layers=[dict(name='base',textures='.',normal_strength=1),dict(name='exposed timber',normal_strength=0,intensity=False,fill=dict(basecolor=[.49,.33,.2],roughness=.76,metallic=0),mask=dict(source='wear.png'))])
        (d/'recipe.json').write_text(json.dumps(recipe))
        ctx,story=vt.build_context(recipe,d,d,2048)
        m,_=vt.composite_layers(recipe['layers'],ctx,d,d,2048,None,story)
        rgb=m['basecolor'][:256]*255
        rough=m['roughness'][:256]*255
    gy,gx=np.gradient(height)
    n=np.stack((-gx,-gy,np.full_like(gx,2.4)),axis=2)
    n=n/np.linalg.norm(n,axis=2,keepdims=True)*127+128
    sheets.append((rgb,n,np.dstack((ao,rough,metal))))
for i,key in enumerate(['BC','N','ORM']):
    save(here/f'T_Rabelo_{key}.png',np.vstack([a[i] for a in sheets]))
