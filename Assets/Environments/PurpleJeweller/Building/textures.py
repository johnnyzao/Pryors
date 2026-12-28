"""Generate original tile glazes over Blender relief, using the VTD 0.1.0 compositor."""
from pathlib import Path
import json
import os
import sys
import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / 'output/PurpleJeweller/Building'
TOWN = ROOT / 'Assets/Environments/Shared/Town'
sys.path.insert(0, str(Path(os.environ['VTD_HOME']) / 'tools'))
import layer_composite as vtd

cv2.setNumThreads(2)
N = 1024
Y, X = (np.indices((N,N), dtype='f')+.5) / N
rng = np.random.default_rng(1285)
(HERE / 'maps').mkdir(exist_ok=True)
(WORK / 'maps').mkdir(exist_ok=True)


def save(path, data):
    assert np.isfinite(data).all()
    Image.fromarray(np.rint(np.clip(data,0,1)*255).astype('u1')).save(path)


def noise(scale):
    n = rng.standard_normal((N,N),dtype='f')
    if scale:
        n = cv2.GaussianBlur(np.pad(n,128,mode='wrap'),(0,0),scale)[128:-128,128:-128]
    return (n-n.mean())/n.std()


def colour(rgb):
    return np.array(rgb,dtype='f')/255.


def read(path):
    return np.asarray(Image.open(path).convert('RGB'),'f')/255.


def project(name, size, base, height, ao, roughness, grout, damp, pigment=None):
    """Composite sealed areas and porous grout separately. Pack ORM without Rust."""
    d = WORK / name
    d.mkdir(exist_ok=True)
    sm = d / 'scratch'
    sm.mkdir(exist_ok=True)
    # One uninterrupted planar UV island. Its normalized positions give
    # layer_composite the same coverage as a flat-panel VTD bake.
    save(d / 'position.png', np.stack((X,np.full_like(X,.5),Y),axis=2))
    normal = vtd.encode_normal(vtd.normal_from_height(height, N/(2*size)))
    for channel, data in [('basecolor',base),('normal',normal),('roughness',roughness),
                          ('ao',ao),('grout',grout),('patina',damp)]:
        save(d/(channel + '.png'), data)
    layers = [dict(name='Ground',textures='.',normal_strength=1)]
    if pigment is not None:
        save(d / 'pattern.png',pigment)
        layers.append(dict(name='Cobalt',mask=dict(source='pattern.png'),
                           normal_strength=0,fill=dict(basecolor=[.25,.36,.53],roughness=.24,metallic=0)))
    layers += [dict(name='Lime grout',mask=dict(source='grout.png'),normal_strength=0,
                    fill=dict(basecolor=[.41,.39,.35],roughness=.76,metallic=0)),
               dict(name='Patina',mask=dict(source='patina.png'),normal_strength=0,
                    fill=dict(basecolor=[.32,.27,.21],roughness=.64,metallic=0))]
    recipe = dict(size=N, bbox_size=[size,size,.01], maps='.', ambient_occlusion='ao.png',
                  height_normal_strength=0,microsurface=False,wear='medium',layers=layers)
    (d/'recipe.json').write_text(json.dumps(recipe,indent=2))
    ctx, history = vtd.build_context(recipe,d,sm,N)
    result, report = vtd.composite_layers(layers,ctx,d,sm,N,None,history)
    (d/'layers.json').write_text(json.dumps(report,indent=2))
    for k,data in [('basecolor',result['basecolor']), ('normal',vtd.encode_normal(result['normal'])),
                   ('orm',np.stack([ao,result['roughness'],result['metallic']],axis=2))]:
        save(HERE/f'maps/{name}_{k}.png', data)


def transfer():
    """Quarter turns of painted leaves and buds, joined at the corners of four tiles."""
    out = np.zeros((N,N), np.uint8)
    def ellipse(x,y,a,b,angle,value=255,t=-1):
        cv2.ellipse(out, (round(x),round(y)), (round(a),round(b)),angle,0,360,value,t,cv2.LINE_AA)
    for i in range(-1,9):
        for j in range(-1,9):
            x, y = 128*i+64,128*j+64
            for k in range(8):
                angle = k*45.
                dx,dy = np.cos(np.radians(angle)),np.sin(np.radians(angle))
                ellipse(x+dx*25,y+dy*25,16,6,angle,208)
                ellipse(x+dx*30,y+dy*30,7,2,angle,45)
                ellipse(x+dx*44,y+dy*44,3,3,angle)
                if k%2:
                    ellipse(x+dx*60,y+dy*60,18,3,angle,190)
                    for s in (-1,1):
                        ellipse(x+dx*50+s*dy*11,y+dy*50-s*dx*11,12,5,angle+s*55,196)
                else:
                    for s in (-1,1):
                        ellipse(x+dx*56+s*dy*13,y+dy*56-s*dx*13,8,7,angle,173,3)
            ellipse(x,y,12,12,0,255,3)
            ellipse(x,y,5,5,0,225)
            ellipse(x+64,y+64,12,12,0,222,4)
            ellipse(x+64,y+64,5,5,0,184)
    return np.clip(cv2.GaussianBlur(out,(5,5),.68)/255.*(.9+.12*noise(4)+.065*noise(0)),0,1)


def tile(name, count, size):
    file = WORK/f'heights/{name}.png'
    h = np.asarray(Image.open(file), 'f')*(json.loads(file.with_suffix('.json').read_text())['depth_m']/65535.)
    h -= h.min()
    h = cv2.GaussianBlur(h,(3,3),.45)
    large,mid,dust = noise(26),noise(3),noise(.45)
    col,row = (X*count).astype(int),(Y*count).astype(int)
    value = rng.uniform(-.041,.041,(count,count))[col,row].astype('f')
    edge = np.clip(1.-h/.0038,0,1)
    if name == 'Limestone':
        pigment = None
        light = ((row+col)%2).astype('f')
        base = colour([103,98,94]) + light[...,None]*colour([85,77,64])
        # Vein and edge pits follow one fracture field without painting a highlight.
        vein = np.maximum(0,1-abs(large+.18*mid+.05*dust)*7)**2
        pits = np.clip((mid+large*.32-1.6)*1.3,0,1)
        pits *= np.maximum(edge,.12)
        h += .00016*mid+.00012*dust-.002*pits
        base += (.019*large+.015*mid+.019*dust+.04*vein+value-.17*pits)[...,None]
        rough = .42+.034*large+.033*mid+.023*dust+.17*edge+.23*pits
    else:
        pigment = transfer()
        base = colour([208,204,190]) + (.01*large+.012*mid+.015*dust+value)[...,None]
        h += .00008*noise(6)+.000025*dust
        rough = .33+.028*mid+.017*dust+.26*edge
    ao = np.clip(.966+.014*dust-.28*edge-.026*mid,0,1)
    grout = np.clip((edge-.29)*1.37,0,1)
    patina = np.clip(.01+.065*large+.03*mid+.21*edge,0,.4)
    project(name,size,base,h,ao,rough,grout,patina,pigment)


for source, dest, rgb in [('Plaster','Plaster',[208,195,173]), ('RoofTile','Clay',[166,94,67])]:
    for channel in ['BaseColor','Normal','ORM']:
        data = read(TOWN/f'T_Town_{source}_{channel}.png').copy()
        if channel=='BaseColor':
            data *= colour(rgb)*1.375
        if channel=='Normal':
            data[:,:,1] = 1-data[:,:,1]
        save(WORK/f'maps/{dest}_{channel.lower()}.png', data)

tile('Faience',8,1.20)
tile('Limestone',6,2.04)
print('TILE_COMPOSITE PASS')
