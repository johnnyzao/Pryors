"""Original repeatable metric surfaces for a single shop. System Python -B."""
from pathlib import Path
import sys,json,hashlib
import cv2,numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
ROOT=D.parents[2]
sys.dont_write_bytecode=True
VTD=ROOT/'output/pharmacy-gaia-01/surfaces/vtd'
sys.path.insert(0,str(VTD/'tools'))
import layer_composite as vtd
cv2.setNumThreads(2)
N=1024
Y,X=(np.indices((N,N),dtype='f')+.5)/N
sizes={'tile':1.2,'floor':2.4,'enamel':2.0}
def clamp(v):
    return np.clip(v,0,1)
def s(z,a,b):
    v=clamp((z-a)/(b-a))
    return v*v*(3-2*v)
def noise(sigma=0):
    a=rng.standard_normal((N,N),dtype='f')
    if sigma:
        sy,sx=(sigma,sigma) if np.isscalar(sigma) else sigma
        u,v=int(sy*3+.99),int(sx*3+.99)
        a=cv2.GaussianBlur(np.pad(a,((u,u),(v,v)),mode='wrap'),(2*v+1,2*u+1),sx,sigmaY=sy)[u:u+N,v:v+N]
    return (a-a.mean())/a.std()
def rgb(values):
    return np.array(values,dtype='f')/255
def mix(a,b,t):
    return a+(b-a)*t[:,:,None]
def save(path,data):
    Image.fromarray(np.uint8(np.rint(clamp(data)*255))).save(path,compress_level=3)
def tile_variation():
    return rng.standard_normal((6,6),dtype='f')[(6*Y).astype(int),(6*X).astype(int)]
def grid():
    # Normalised coordinates from the centre of one square. Height in metres.
    x=X*6%1-.5;y=Y*6%1-.5
    dist=(.5-np.maximum(abs(x),abs(y)))*N/6
    irregularity=noise(1.7)*.15+noise(4)*.12
    joint=dist+irregularity
    body=s(joint,.98,2.85)
    full=s(joint,1.02,4.0)
    return x,y,body,full,joint
def compose(key,colour,height,occlusion,rough,layers):
    d=D/'recipes'/key
    (d/'work').mkdir(parents=True,exist_ok=True)
    span=sizes[key]
    normal=vtd.encode_normal(vtd.normal_from_height(height,.5*N/span))
    # A single periodic plane, UV-aligned across the whole 0..1 square.
    save(d/'position.png',np.stack([X,1-Y,np.full_like(X,.5),np.ones_like(Y)],axis=2))
    for label,field in [('basecolor',colour),('ao',occlusion),('roughness',rough),('normal',normal)]:
        save(d/(label+'.png'),field)
    recipe={'size':N,'bbox_size':[span,span,.005],'maps':'.','ambient_occlusion':'ao.png',
            'height_normal_strength':0,'microsurface':False,'wear':'medium',
            'layers':[{'name':'surface','textures':'.','normal_strength':1}]}
    for name,pigment,gloss,metal,mask in layers:
        save(d/(name+'.png'),mask)
        recipe['layers'].append(dict(name=name,normal_strength=0,intensity=False,
            fill=dict(basecolor=rgb(pigment).tolist(),roughness=gloss,metallic=metal),
            mask=dict(source=name+'.png')))
    (d/'recipe.json').write_text(json.dumps(recipe,indent=2))
    ctx,story=vtd.build_context(recipe,d,d/'work',N)
    out,report=vtd.composite_layers(recipe['layers'],ctx,d,d/'work',N,None,story)
    (d/'layers.json').write_text(json.dumps(report,indent=2))
    orm=np.stack((occlusion,out['roughness'],out['metallic']),axis=2)
    for channel,value in [('basecolor',out['basecolor']),('normal',vtd.encode_normal(out['normal'])),('orm',orm)]:
        save(D/f'{key}_{channel}.png',value)
def print_mask(x,y):
    # Hand-painted petals, cobalt vines with a small open leaf and a rosette crossing four corners.
    dx=x+.003*noise(1.75)+.002*noise(5)+.004*tile_variation()
    dy=y+.003*noise(1.75)+.002*noise(5)+.004*tile_variation()
    tilt=.017*tile_variation()
    a,b=abs(dx+tilt*dy),abs(dy-tilt*dx)
    a,b=np.maximum(a,b),np.minimum(a,b)
    r=np.hypot(a,b)
    t=np.arctan2(b,a)
    def line(z,w):return s(abs(z),w+.004,w-.003)
    def disc(x,y,r):return s(np.hypot(x,y),r+.004,r-.003)
    def leaf(u,v,start,end,w):
        k=clamp((u-start)/(end-start))
        spread=np.sin(np.pi*k).clip(0,1)**.69
        return s(w*spread-abs(v),-.001,.006)*s(k,.0,.07)*s(k,1,.95)
    vein=t*r
    petal=leaf(r,vein,.045,.30,.057)*(1-.9*leaf(r,vein,.105,.23,.012))
    wing=leaf(r,r*(np.pi/4-t),.047,.25,.045)
    dot=disc(a-.181,b-.078,.018)
    circle=line(r-.055,.009)
    centre=disc(a,b,.027)
    scroll_radius=np.hypot(a-.354,b-.175)
    scroll=line(scroll_radius-.11,.010)*s(a,.235,.284)*s(b,.055,.116)
    scroll2=line(np.hypot(a-.383,b-.168)-.073,.008)*s(b,.197,.16)*s(a,.27,.325)
    fruit=disc(a-.32,b-.14,.027)
    stalk=line(b-.06-.27*np.sin((a-.25)*3.2),.010)*s(a,.24,.31)*s(a,.45,.39)
    small=leaf(a,b-.052-.35*(a-.331),.257,.436,.027)
    ribbon=line(a-.461,.008)*s(b,.383,.29)
    cr=np.hypot(.5-a,.5-b)
    ct=np.arctan2(.5-a,.5-b)
    corner=leaf(cr,ct*cr,.046,.255,.042)
    corner2=leaf(cr,(np.pi/4-ct)*cr,.038,.292,.05)
    corner3=leaf(cr,(np.pi/8-ct)*cr,.105,.26,.031)
    edge=line(cr-.071,.012)
    jewel=disc(a-.281,b-.272,.025)
    return np.maximum.reduce([petal,wing,dot,circle,centre,scroll,scroll2,fruit,stalk,small,ribbon,corner,corner2,corner3,edge,jewel])
def tile():
    x,y,f,body,d=grid()
    chip=s(noise(1.65)+.39*noise(5),2.04,3.54)*s(d,8,2.7)*f
    broad=noise(18);mid=noise(3);fine=noise(.62);piece=tile_variation()
    ink=print_mask(x,y)*(.93+tile_variation()*.046+noise(1)*.056+mid*.043)
    glaze=rgb([220,211,189])+(.014*piece+.011*broad+.009*mid+.008*fine)[:,:,None]
    blue=rgb([51,83,121])+(.017*piece+.02*mid+.012*fine)[:,:,None]
    surface=mix(glaze,blue,clamp(ink))
    height=body*(.0028+.00014*piece+.000085*broad+.000019*fine+.000034*ink)+.0001*(1-f)*noise(1)-chip*.00048
    mortar=rgb([134,123,105])+(.034*mid+.032*fine)[:,:,None]
    colour=mix(mortar,surface,f)
    ao=.99-.39*(1-body)-.085*chip
    rough=f*(.286+.026*piece+.027*mid+.011*fine)+(1-f)*.88
    deposit=(1-f)*s(.42*broad+mid,-1.3,1.45)
    compose('tile',colour,height,ao,rough,[('mineral',[92,83,71],.8,0,.54*deposit),('glaze_loss',[175,143,109],.71,0,chip)])
def floor():
    x,y,f,body,d=grid()
    broad=noise(27);mid=noise(4);fine=noise(.63);piece=tile_variation()
    # Sparse dark chips of basalt, lighter calcite and isolated terracotta fragments.
    dark=s(noise(.86)+.42*noise(2.2),1.53,2.22)
    pale=s(noise(1.2)+.55*fine,1.19,2.15)
    fired=s(noise(1.47)+.4*mid,2.0,2.76)
    pits=s(noise(.66)+.39*mid,2.53,3.26)
    face=rgb([161,153,140])+(.017*piece+.014*broad+.012*mid+.025*fine)[:,:,None]
    face=mix(face,rgb([86,76,71]),.87*dark)
    face=mix(face,rgb([210,207,194]),.91*pale)
    face=mix(face,rgb([145,111,85]),.9*fired)
    bed=rgb([76,70,62])+(.034*mid+.042*fine)[:,:,None]
    colour=mix(bed,face,f)
    z=body*(.0038+.00024*piece+.000075*fine+.00012*broad-.00017*dark+.000115*pale-.00042*pits)
    z+=.0002*(1-f)*noise(.8)
    ao=.976-.345*(1-body)-.119*pits
    rough=f*(.436+.026*piece+.034*mid+.018*fine-.047*pale)+(1-f)*.82
    dust=(1-f)*s(mid+.52*broad,-1.5,1.7)
    scuff=s(noise((2,12))+.5*broad+.3*mid,2.3,3.06)*f
    compose('floor',colour,z,ao,rough,[('joint_dust',[92,79,66],.79,0,dust*.65),('rubber',[78,71,63],.60,0,scuff*.18)])
def enamel():
    stock=ROOT/'Assets/Shared/Materials/Dock07/navy'
    def read(label):return np.array(Image.open(stock/f'navy_{label}.png').convert('RGB'),'f')/255
    base=read('basecolor');orm=read('orm')
    fine=noise(.69);broad=noise(34);mid=noise(5)
    streak=noise((50,2.2))*.69+noise((91,11))*.41
    colour=rgb([40,65,79])+.89*(base-base.mean((0,1)))+(.008*fine+.012*broad+.007*mid+.016*streak)[:,:,None]
    # Paint breaks only where several exposure masks meet. Keep the centre of each intact area calm.
    exposure=s(noise((18,30))+.61*mid+.4*streak,1.17,2.3)
    wear=exposure*(.58*noise(1.8)+.39*fine+.41*mid+1.41)
    edge=s(wear,1.31,1.74)
    rust=s(wear,1.52,2.08)
    steel=s(wear,2.54,3.34)
    drip=s(streak+.28*noise((24,1)),.67,1.78)*s(broad+mid*.35,-1,1.67)
    height=.000066*noise(1.5)+.000022*fine-.00055*rust-.00011*steel+.00013*edge
    ao=.986-.087*rust
    rough=.445+.74*(orm[:,:,1]-orm[:,:,1].mean())+.024*broad+.036*mid+.019*fine
    compose('enamel',colour,height,ao,rough,[('water',[139,154,158],.57,0,.22*drip),
           ('primer',[157,144,122],.65,0,edge*.87),('oxide',[116,73,48],.78,0,rust),('steel',[152,147,133],.4,.74,steel)])
if __name__=='__main__':
    for i,func in enumerate((tile,floor,enamel)):
        rng=np.random.default_rng(591+i)
        if len(sys.argv)==1 or func.__name__ in sys.argv[1:]:
            print('Composing',func.__name__,flush=True)
            func()
