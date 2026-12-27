"""Digital camera. Author isolated PBR panels with local abrasion, composite with VTD."""
from pathlib import Path
import numpy as np, cv2, math, json, os, sys
from scipy.ndimage import gaussian_filter as blur
from PIL import Image
D=Path(__file__).resolve().parent
PROJECT=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
S=PROJECT/'Assets/Shared/Materials/Dock07'
R=json.loads((D/'regions.json').read_text())
VTD=Path(os.environ['VTD_HOME']).resolve()
sys.path.insert(0,str(VTD/'tools'))
import layer_composite as lc
rng=np.random.default_rng(116)
N=512
A=np.zeros((N,N,8),'f')
A[:]=[34,32,31,.49,.05,.5,1,0]
def source(name):
    return np.asarray(Image.open(S/name/(name+'_basecolor.png')).convert('L'),dtype='f')
steel=source('steel')
rubber=source('rubber')
def mask(r,c,w=.012): return np.clip(.5+(c-r)/(w*2),0,1)
def band(r,c,w): return np.exp(-((r-c)/w)**2)
def paint(m,col=None,rough=None,metal=None,high=None,ao=None):
    if col is not None:
        grid[:,:,:3]+=(np.asarray(col)-grid[:,:,:3])*np.array(m)[...,None]
    for k,target in enumerate((rough,metal,high,ao),3):
        if target is not None: grid[:,:,k]+=(target-grid[:,:,k])*m
def rectangle(xc,yc,w,h,r=0):
    a=np.abs(x-xc)-w/2+r; b=np.abs(y-yc)-h/2+r
    return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-r
def circle(xc,yc): return np.hypot(x-xc,y-yc)
def mapheight(name):
    h=cv2.imread(str(D/'height'/(name+'.png')),cv2.IMREAD_UNCHANGED)
    return cv2.resize(h.astype('f')/65535,(W,H),interpolation=cv2.INTER_AREA)
def field(s):
    f=blur(rng.normal(size=(H,W)),s)
    return f/f.std()

for key,(X,Y,W,H) in R.items():
    grid=A[Y:Y+H,X:X+W]
    y,x=np.indices((H,W),dtype='f')+.5
    u,v=x/W,y/H
    r=np.hypot(2*u-1,2*v-1); ang=np.arctan2(v-.5,u-.5)
    noise=field(.25); fine=field((.32,3.8)); patina=field(3.1)
    scan=steel[Y:Y+H,X:X+W]; stain=(scan-scan.mean())/scan.std()
    scan=rubber[Y:Y+H,X:X+W]; pebble=(scan-scan.mean())/scan.std()
    # Read as satin champagne steel in indirect light. Keep the exposed rim metallic.
    shade=3.0*stain+4.0*fine+1.6*patina
    silver=np.array([172,165,157])+shade[:,:,None]*1.18
    paint(1,silver,.32+.016*stain+.02*patina,.52,.5+.008*fine+.005*noise,.98)
    if key in ['front','back','left','right']:
        edge=np.minimum(y-21.4,H-y-8.5)
        skin=mask(-edge,0,.7)
        grip=band(u,.128,.097)*band(v,.57,.33) if key=='front' else 0
        grain=.75*field(.67)+.38*field(1.0)+.27*pebble
        leather=np.array([36,34,34])+(4.0*grain+1.9*patina+3*grip)[:,:,None]
        paint(skin,leather,.59-.11*grip+.03*pebble,0,.5+.055*grain+.015*pebble,.95+.033*grain)
        paint(band(edge,0,1),[13,11,11],.67,.02,.28,.59)
        paint(band(edge,-1.55,.64),[216,210,198],.27,.64,.59)
        paint(band(np.minimum(y,H-y),.45,1.3),[206,198,184],.33,.68,.57)
        speck=np.clip((noise+.74*patina-1.10)*1.5,0,1)
        grid[:,:,7]=speck*(band(y,2.1,2.2)+.55*band(y,H-2,2))
        if key=='front':
            # Small recessed focus sensor and mounting ring.
            a=circle(86.7,10.5)
            paint(mask(a,6.1,.4),[214,209,196],.28,.75,.56,.91)
            paint(mask(a,4.7,.45),[25,22,22],.19,.18,.35,.72)
            paint(mask(a,2.7,.52),[15,18,22],.085,.15,.46,.91)
            ring=circle(145.9,62.2)
            paint(mask(ring,64.9,1.6),[31,30,30],.53,.1,.38,.54)
            # Tiny separate rubs in the bottom rail.
            nick=(band(x+.54*(y-129),47,.85)+band(x+.4*(y-128),50,.45))*band(y,128,2.8)
            grid[:,:,7]=np.maximum(grid[:,:,7],nick)
        if key in ['left','right']:
            paint(band(x,39.6,.85)*skin,[16,15,16],.62,.02,.33,.6)
        if key=='back':
            screen=rectangle(94,66,154,100,6)
            paint(mask(screen,1,.6),[18,17,18],.49,0,.32,.6)
            paint(mask(screen,-1,.6),[41,39,39],.45,.12,.6,.85)
            paint(mask(screen,-4,.64),[17,17,17],.41,.03,.43,.65)
            paint(mask(screen,-6,.62),[36,35,35],.44,.07,.63,.94)
            paint(mask(screen,-9,.62),[15,17,19],.19+.015*patina,.11,.52,.98)
            for bx,by,rad in [(186,29,8),(186,49,8),(189,103,8),(214,103,8),(203,73,21.5),(203,73,9)]:
                a=circle(bx,by)
                paint(mask(a,rad+.4,.5),[9,8,7],.52,0,.3,.43)
                paint(mask(a,rad-1.1,.48),[86,84,78],.32,.42,.67,.95)
                paint(mask(a,rad-2,.44),[42,40,40],.45,.22,.59,.9)
            paint(mask(rectangle(219,33,38,34,7),0,.8),leather,.64,.01,.58,.92)
            dx,dy=abs(x-203),abs(y-73)
            a,b=np.maximum(dx,dy),np.minimum(dx,dy)
            arrow=mask(np.maximum(np.abs(a-15)-1.9,b+.79*(a-15)-2),0,.6)
            paint(arrow,[167,161,151],.48,.21,.53,.98)
            grid[:,:,5]+=.26*mapheight('controls')
    elif key=='focus':
        # The flutes are modelled on a separate flat strip. They consume no gameplay vertices.
        height=mapheight('focus')
        paint(1,np.array([42,40,42])+(2*noise+3*patina+4*fine)[:,:,None],.37+.018*noise,.44,.47,.86)
        paint(mask(y,16,.5),silver,.31+.03*stain,.58,.52,.98)
        paint(band(y,17.1,1.3)+band(y,23.5,.87),[10,10,12],.55,.12,.33,.57)
        paint(mask(abs(y-44),18,.52),np.array([29,28,30])+(height*42+noise*2)[:,:,None],.46-height*.14,.38,.52,.62+.35*height)
        paint(mask(abs(y-44),16.7,.52)*np.clip((height-.72)*4,0,1),[78,75,74],.37,.46,.59,.97)
        paint(band(y,62.5,1.35)+band(y,70.3,.96),[21,21,24],.5,.15,.35,.54)
        paint(band(y,75.2,1.25),[132,126,123],.27,.63,.51,.94)
        paint(band(y,88,.84),[170,167,158],.28,.66,.54,.99)
        grid[:,:,5]+=.275*height
        grid[:,:,7]=np.clip((1.1*noise+patina-1.25),0,1)*(band(y,76,2.2)+.5*band(y,14.5,1.3))
    elif key=='lens':
        # Concentric iris material plus a dark convex optical crown. No baked light source.
        paint(1,[31,30,33],.41,.32,.5,.92)
        for t,col,rough,h,ao in [(.968,[106,101,96],.35,.61,.9),(.937,[14,14,17],.5,.4,.59),(.899,[62,60,61],.36,.63,.92),(.865,[24,24,27],.48,.47,.86),(.732,[11,10,11],.48,.36,.61),(.701,[52,49,46],.3,.46,.94),(.677,[11,11,12],.4,.4,.54)]:
            paint(mask(r,t,.009),col,rough,.39,h,ao)
        glass=mask(r,.629,.007)
        t=np.clip(r/.63,0,1)
        f=.5+.5*np.cos(ang+2.55)
        tint=np.array([58,39,107])+(np.array([8,100,94])-np.array([58,39,107]))*f[...,None]
        sector=(ang+math.pi/7)%(2*math.pi/7)-math.pi/7
        aperture=t*np.cos(sector)
        c=np.array([8,12,16])+tint*((.10+.32*band(t,.77,.13)+.085*band(t,.48,.12))*(1+.23*np.sin(42*t)))[:,:,None]
        c+=(band(t,.82,.039)*(.5+.5*np.sin(ang*2)))[...,None]*[9,31,37]
        c+=(band(aperture,.47,.12)*(1+sector))[...,None]*[7,13,10]
        paint(glass,c,.096+.024*band(t,.34,.1),.48,.5+.006*np.sin(t*42),.94)
        paint(mask(aperture,.33,.02),[7,10,12],.12,.42,.5,.89)
        grid[:,:,7]=band(r,.961,.017)*band(ang,-1.91,.37)*np.clip(noise+.5,0,1)
    elif key in ['wheel','dial','release']:
        turns=np.sin(r*115)*8+np.cos(r*44)*4
        paint(1,silver+turns[...,None],.29+.022*noise,.62,.56+.013*np.cos(r*97),.97)
        paint(band(r,.89,.036),[83,78,73],.36,.62,.39,.69)
        if key=='wheel':
            paint(band(r,.32,.049),[52,51,50],.35,.57,.34,.73)
        if key=='release':
            paint(mask(r,.56,.04),[31,29,28],.47,.05,.47,.92)
    elif key=='teeth':
        ridges=np.cos(u*68*math.tau)
        paint(1,silver*.74+(ridges*29)[...,None],.35-.04*ridges,.58,.54+.093*ridges,.82+.16*ridges)
        paint(band(v,.91,.14),[34,32,30],.48,.1,.35,.54)
    elif key=='shoe':
        paint(1,[35,35,38],.42,.19,.42,.86)
        paint(mask(np.minimum(u,1-u),.18,.008),silver,.34,.58,.72,.95)
        paint(mask(rectangle(W/2,H/2,31,23,2),0,.5),[19,18,16],.46,.21,.38,.72)
    elif key=='finderBack':
        paint(mask(rectangle(W/2,H/2,17,45,5),0,.7),[23,22,25],.55,.07,.74,.96)
        paint(mask(rectangle(W/2,H/2,13,34,5),0,.6),[7,10,12],.22,.13,.43,.65)
        paint(mask(rectangle(W/2,H/2,9,23,4),0,.6),[15,25,24],.14,.11,.57,.95)
    elif key in ['finder','top','lug','brass']:
        d=np.minimum.reduce([x,y,W-x,H-y])
        paint(band(d,1.2,1.26),[207,199,192],.32,.62,.56,.99)
        grid[:,:,7]=np.maximum(grid[:,:,7],band(d,1.2,2.1)*np.clip(noise+.42*patina-.6,0,1))
        if key=='top':
            for a,b in [(28.8,44.1),(80.9,42.8),(219.7,49.5)]:
                paint(mask(circle(a,b),20.8,.82),[26,23,22],.49,.18,.4,.63)
    elif key=='edge':
        paint(1,[33,32,31],.43,.22,.47,.83)
    elif key=='base':
        a=circle(140,27)
        paint(mask(a,8,.66),[64,59,53],.4,.67,.42,.73)
        paint(mask(a,4,.66),[17,16,14],.55,.05,.32,.5)
    # Pad the material islands independently, including localised damage.
    A[Y-4:Y+H+4,X-4:X+W+4]=np.pad(grid,((4,4),(4,4),(0,0)),mode='edge')

src=D/'sources'; src.mkdir(exist_ok=True)
def write(path,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(path)
ao=np.asarray(Image.open(D/'maps/ambient_occlusion.png').convert('L'),dtype='f')/255
curv=np.asarray(Image.open(D/'maps/curvature.png').convert('L'),dtype='f')/255
# Use actual contact bakes on the housing and glass only. Lugs and dials share small strips.
uniq=np.zeros((512,512))
for part in ['front','back','left','right','lens','focus','top']:
    x,y,w,h=R[part];uniq[y:y+h,x:x+w]=1
A[:,:,6]*=1-.63*blur((1-ao)*uniq,.8)
A[:,:,:3]+=(np.clip(curv-.5,0,.45)*uniq*10)[...,None]
A[:,:,7]=np.clip(A[:,:,7],0,1)
for k,ch in [('basecolor',A[:,:,:3]),('roughness',A[:,:,3]*255),('metallic',A[:,:,4]*255),('height',A[:,:,5]*255),('ao',A[:,:,6]*255),('wear',A[:,:,7]*255)]:
    write(src/(k+'.png'),ch)
recipe=dict(size=N,maps='maps',ambient_occlusion='sources/ao.png',wear='medium',microsurface=False,
            height_normal_strength=0,layers=[dict(name='Brushed housing and optics',textures='sources',height_normal=4.2),
            dict(name='Handling on perimeter and rim',mask='sources/wear.png',fill=dict(basecolor=[.53,.405,.319],roughness=.49,metallic=.39,height=.42),intensity=False,rules=False,opacity=.82)])
(D/'recipe.json').write_text(json.dumps(recipe,indent=2))
work=D/'composite';work.mkdir(exist_ok=True)
ctx,story=lc.build_context(recipe,D,work,N)
res,report=lc.composite_layers(recipe['layers'],ctx,D,work,N,None,story)
(D/'layers.json').write_text(json.dumps(report,indent=2))
write(D/'T_HouseCamera_BaseColor.png',res['basecolor']*255)
write(D/'T_HouseCamera_Normal.png',lc.encode_normal(res['normal'])*255)
write(D/'T_HouseCamera_ORM.png',np.stack([A[:,:,6],res['roughness'],res['metallic']],axis=2)*255)
