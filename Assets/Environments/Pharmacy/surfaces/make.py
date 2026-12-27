"""Rebuild pharmacy PBR textures and the material import manifest. Run with Python -B."""
from pathlib import Path
import hashlib, json, os, sys
import numpy as np
from PIL import Image
import cv2
from surfaces import HERE, MATERIALS, span

ROOT = HERE.parents[3]
DOCK = ROOT / 'Assets/Shared/Materials/Dock07'
TOWN = ROOT / 'Assets/Environments/Shared/Town'
GROUND = ROOT / 'Assets/Environments/Street/Ground/tex'
MAPS = HERE / 'maps'
SOURCE = HERE / 'recipes'
MAPS.mkdir(exist_ok=True)
SOURCE.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE / 'vtd/tools'))
import layer_composite as vtd

cv2.setNumThreads(2)
N = 1024
Y, X = (np.indices((N,N), dtype='f')+.5) / N
PI = np.pi


def save(path, data):
    assert np.isfinite(data).all(), path
    a = np.rint(np.clip(data, 0, 1)*255).astype('u1')
    Image.fromarray(a).save(path, compress_level=4)


def load(path):
    return np.asarray(Image.open(path).convert('RGB'),'f')/255.


def colour(key):
    return np.asarray(list(bytes.fromhex(MATERIALS[key][1])), 'f')/255.


def writejson(file, value):
    file.write_text(json.dumps(value, indent=2)+'\n', encoding='utf8')


def blur(a, sigma):
    sy,sx = (sigma,sigma) if np.isscalar(sigma) else sigma
    dy,dx = int(np.ceil(3*sy)), int(np.ceil(3*sx))
    padded = np.pad(a, ((dy,dy),(dx,dx)), mode='wrap')
    return cv2.GaussianBlur(padded, (2*dx+1, 2*dy+1), sx, sigmaY=sy)[dy:dy+N,dx:dx+N]


def grain(s):
    a = rng.standard_normal((N,N), dtype='f')
    if s != 0:
        a = blur(a,s)
    return (a-a.mean()) / a.std()


def step(v,lo,hi):
    a = np.clip((v-lo)/(hi-lo),0.,1.)
    return a*a*(3-2*a)


def mix(base, other, alpha):
    return base+(np.asarray(other,'f')-base)*alpha[...,None]


def dock(ref):
    return [load(DOCK/ref/f'{ref}_{channel}.png') for channel in ('basecolor','normal','orm')]


def tileheight(key):
    path = HERE/'heights'/f'{key}.png'
    scale = json.loads(path.with_suffix('.json').read_text())['depth_m']
    raw = np.asarray(Image.open(path),'f') * (scale/65535.)
    return blur(raw-raw.min(), .53)


def normal(key,h):
    w,depth = span(key)
    n = vtd.normal_from_height(h,N/(2*w))
    n[:,:,1] *= w/depth
    return vtd.encode_normal(n)


def rawpack(key, c, n, ao, roughness, metallic=0, size=(N,N)):
    tile = MAPS / key
    if np.isscalar(ao): ao = np.full((N,N),ao,'f')
    if np.isscalar(metallic): metallic = np.full_like(ao,metallic)
    if np.isscalar(roughness): roughness = np.full_like(ao,roughness)
    orm = np.stack((ao,roughness,metallic),axis=2)
    for channel, val in [('basecolor',c),('normal',n),('orm',orm)]:
        if val.shape[:2] != size[::-1]:
            val = cv2.resize(val,size,interpolation=cv2.INTER_AREA)
            if channel=='normal': val = vtd.encode_normal(val*2.-1.)
        save(MAPS/f'{key}_{channel}.png',val)


def composite(key,c,n,ao,r,overlays=(),m=0,size=(N,N)):
    # Use the pinned Python compositor directly and pack the three linear channels here.
    # Normal data is already in OpenGL, with derivatives scaled to the physical aspect.
    folder = SOURCE/key
    folder.mkdir(exist_ok=True)
    for name,value in [('basecolor',c),('normal',n),('roughness',r),('ao',ao)]:
        save(folder/f'{name}.png',value)
    if np.any(m):
        save(folder/'metallic.png',np.broadcast_to(m,r.shape))
    w,h=span(key)
    recipe = dict(size=N, bbox_size=[w,h,.001], maps='../../flat', ambient_occlusion='ao.png',
                  height_normal_strength=0, microsurface=False, wear='medium',
                  layers=[dict(name='base',textures='.',normal_strength=1)])
    for name,tint,rough,metal,amount in overlays:
        save(folder/f'{name}.png',amount)
        recipe['layers'].append(dict(name=name, normal_strength=0, intensity=False,
                                    fill=dict(basecolor=list(tint),roughness=rough,metallic=metal),
                                    mask=dict(source=f'{name}.png')))
    writejson(folder/'recipe.json',recipe)
    scratch = folder/'work'
    scratch.mkdir(exist_ok=True)
    ctx,story=vtd.build_context(recipe,folder,scratch,N)
    maps,report=vtd.composite_layers(recipe['layers'],ctx,folder,scratch,N,None,story)
    writejson(folder/'layers.json',report)
    rawpack(key,maps['basecolor'],vtd.encode_normal(maps['normal']),ao,maps['roughness'],maps['metallic'],size)


def ceramics(key):
    facade = key=='azulejo'
    pitch = 8 if facade else 6
    z = tileheight(key)
    u0,v0 = X*pitch,Y*pitch
    cell = lambda: rng.normal(size=(pitch,pitch)).astype('f')[v0.astype(int),u0.astype(int)]
    piece = cell()
    broad = grain(26)
    mid = grain(5)
    fine = grain(.7)
    face = step(z,.00028,.00265 if facade else .0033)
    depth = z + face*(grain(15)*.00010+fine*(.000027 if facade else .000071))+(1-face)*grain(.8)*.00015
    ao = .98-(1-face)*.44 - np.maximum(blur(depth,4)-depth,0)*24
    bed = [.49,.44,.38] if facade else [.255,.222,.187]
    grout = np.array(bed,'f') + (.024*mid+.051*fine)[...,None]
    multi = .017*broad+.019*mid+.015*fine
    if facade:
        # A radial blue flower, pale eye, warm stamen, winding paired leaves and corner sprouts.
        # Print density and brush edge wander are independent of the glaze profile and mortar.
        u = (u0%1-.5) + .0036*grain(2)+.0023*mid+.0065*cell()
        v = (v0%1-.5) + .0031*grain(2)+.0026*grain(6)+.0065*cell()
        phi = .022*cell()
        u,v = u-v*phi, v+u*phi
        x,y = np.abs(u),np.abs(v)
        a,b = np.maximum(x,y),np.minimum(x,y)
        t = np.arctan2(b,a)
        rho = np.hypot(a,b)
        petal = np.maximum(0,np.sin(np.clip((rho-.065)/.205,0,1)*PI))**.66
        tang = np.minimum(t, PI/4-t)*rho
        flower = step(.045*petal-tang,-.002,.008)*step(petal,.01,.16)
        vein = step(tang,.010,.002)*step(rho,.076,.130)*step(rho,.196,.146)
        flower *= 1-.90*vein
        dots = step(np.hypot(t*0.24-.092,rho-.232),.027,.017)
        eye = step(np.abs(rho-.057),.013,.005)
        branch = np.abs((a-.293)**2 + (b-.147)**2 - .0281)
        curl = step(branch,.0024,.0008)*step(a,.254,.294)*step(b,.305,.270)
        wing = step(((a-.375)/.034)**2+((b-.266-(a-.37)*.63)/.069)**2,1.05,.74)
        tip = step(((a-.449)/.047)**2+((b-.053)/.028)**2,1.1,.68)
        drop = step(((a-.275)/.026)**2+((b-.046)/.020)**2,1.18,.66)
        dist = np.hypot(.5-x,.5-y)
        corner = step(np.abs(dist-.114),.015,.004)
        sprout = step(np.abs(a-b)-.030*np.sin(np.clip(dist/.235,0,1)*PI),.003,-.006)*step(dist,.232,.203)
        bud = step(np.hypot(a-.333,b-.311),.026,.018)
        band = step(np.abs(a-.458),.008,.001)*.5
        ink = np.maximum.reduce([flower,eye,dots,curl,wing*.85,tip,drop,corner,sprout,bud,band])
        ink = np.clip(ink*(.934+.083*cell()+.047*grain(2)+.038*fine),0,1)
        glaze = np.array([.887,.868,.815],'f') + (.018*piece+multi*.55)[...,None]
        glaze = mix(glaze,[.19,.326,.473],ink)
        glaze = mix(glaze,[.76,.505,.245],step(rho,.039,.025))
        rough = .30+.022*piece+.032*mid+.028*fine
        source=SOURCE/key
        source.mkdir(exist_ok=True)
        save(source/'pigment.png',ink)
    else:
        # Buff mineral floor. Faint aggregate clusters and thin grout underneath a worn satin finish.
        pores = step(.54*mid+grain(1.6)+.42*fine,1.75,2.4)
        colourvar = .029*piece+.024*broad+.017*grain(8)+.016*fine+.013*mid-.099*pores
        glaze = np.array([.727,.654,.568],'f') + colourvar[...,None]
        rough = .377+.042*grain(8)+.024*piece+.017*fine+.13*pores
        depth -= .00023*pores
    result = mix(grout,glaze,face)
    grime = (1-face)*step(.3*fine+mid+broad*.65,-1.7,1.4)*.36
    composite(key,result,normal(key,depth),ao,face*rough+(1-face)*.82,
              [('joint_stain',[.23,.20,.16],.86,0,grime)])


def granite(key):
    plinth = key=='plinth'
    c,_,o=dock('stone')
    xrate,yrate=(.68,1.44) if plinth else (1,1)
    veins = lambda sigma: grain((sigma*yrate,sigma*xrate))
    coarse,med,fine,crack = veins(5.5),veins(2.2),veins(.71),veins(1.3)
    # Light feldspar, darker mica flecks and iron-stained aggregate sit in the existing granite.
    mica = step(.79*med+.53*fine+.31*coarse,.88,1.63)
    quartz = step(.60*med+.76*crack+.36*coarse,-.44,-1.54)
    iron = step(.99*veins(3.2)+.44*fine+.22*med,1.41,2.0)
    base = np.array([.737,.710,.680],'f') + .69*(c-c.mean((0,1))) + (.030*fine+.018*coarse)[...,None]
    base = mix(base,[.91,.891,.861],quartz*.91)
    base = mix(base,[.631,.435,.301],iron*.77)
    base = mix(base,[.190,.174,.159],mica*.91)
    r = np.clip(.62*o[:,:,1]+.27+.05*coarse+.028*fine-.18*quartz,.39,.93)
    z = .000157*fine+.00018*med+.00020*coarse-.00035*mica+.00013*quartz
    ao = .985-.124*mica-.048*step(fine,-.5,-1.8)
    if not plinth:
        rawpack(key,base,normal(key,z),ao,r)
        return
    stain = grain((32,14))
    low = step(Y+.025*stain+.012*med,.57,1.035)
    dirt = low*np.clip(.36+.13*stain+.08*fine+.13*veins(8),0,.68)
    damp = step(Y+.027*veins(11)+.017*med,.82,1.015)
    moss = damp*step(.54*grain((8,31))+.7*med+.41*fine+stain,-.31,1.33)*.79
    composite(key,base,normal(key,z),ao,r,
              [('splash',[.296,.235,.164],.811,0,dirt),('damp',[.237,.227,.153],.61,0,moss)],
              size=(1024,512))


def timber(key):
    boards = key=='boards'
    u,v = (Y,X) if boards else (X,Y)
    stretch = lambda sy,sx: grain((sx,sy) if boards else (sy,sx))
    fine = stretch(.41,5)
    fibre = stretch(.74,9)
    warp = stretch(22,52)
    growth = stretch(5,42)
    view = v + .002*warp+.0014*stretch(11,30)+.00031*growth
    phase = view * (272 if boards else 136) + .25*growth + .45*warp
    late = step(np.sin(phase*2*PI),.45,1.0)*.7+step(fibre,.8,1.9)*.3
    pores = step(.67*fine+.52*fibre+.39*grain(.55),1.25,2.1)
    worn = .018*grain(1)+.022*fine+.063*growth+.036*warp+.047*fibre-.086*late-.152*pores
    base = colour(key)+worn[...,None]*np.array([.99,.78,.56],'f')
    r = .412+.024*fine+.045*growth+.039*warp+.096*pores
    ao = .98-.17*pores
    z = .00008*fibre-.00008*late+.000025*fine-.00015*pores
    if not boards:
        rawpack(key,base,normal(key,z),ao,r,size=(1024,512))
        return
    low = step(Y+.02*grain(9),.48,.995)
    scuff = step(.91*grain(1.7)+.62*grain(.55)+.35*grain(14)+.73*low,2.2,3.0)*low
    dulled = np.clip(low*(.41+.11*grain(18)+.05*growth),0,.51)
    composite(key,base,normal(key,z-.00016*scuff),ao,r,
              [('base_varnish',[.194,.101,.054],.56,0,dulled),
               ('scuffs',[.857,.767,.631],.633,0,scuff)])


def enamel(key):
    ref = {'paint':'paint','green':'navy','fascia':'navy','iron':'lamp','glass':'glass',
           'steel':'steel','rubber':'rubber'}[key]
    c,n,o=dock(ref)
    colour_noise = (c-c.mean((0,1))) * (.85 if key=='paint' else 1.05)
    base = colour(key) + colour_noise
    r = MATERIALS[key][2] + o[:,:,1]-o[:,:,1].mean()
    m = MATERIALS[key][3]
    if key=='glass':
        base = colour(key)+.23*colour_noise
        r = .156+.34*(o[:,:,1]-o[:,:,1].mean())
        n = vtd.encode_normal(vtd.scale_normal(vtd.decode_normal(n),.24))
    if key!='fascia':
        size = (256,256) if key in ['rubber','glass'] else (512,512)
        rawpack(key,base,n,o[:,:,0],r,m,size)
        return
    # Water runs down from the cornice. Dense clusters alternate with protected areas.
    drip_seed = grain((91,.68))*.68+grain((46,2))*.41+grain((157,15))*.29
    high = step(Y+.033*grain((44,1.6)),.861,.01)
    drip = step(drip_seed,.50,1.53)*high * (.217+.063*grain(1.5))
    dust = np.clip(step(Y,.32,.001)*(.06+.031*grain((6,18))),0,.134)
    chip = step(Y+.013*grain(3),.956,.999)*step(grain((2,12))+grain(.76),.14,1.7)
    composite(key,base,n,o[:,:,0],r,
              [('runoff',[.525,.60,.515],.525,0,drip),
               ('edge_deposit',[.718,.641,.509],.695,0,dust),
               ('lower_lip',[.507,.506,.471],.37,.78,chip)],size=(1024,256))


def stock(key):
    if key=='asphalt':
        c,n,o=dock('road')
    elif key=='sidewalk':
        c,n,o=[load(GROUND/f'setts_{name}.png') for name in ('c','n','o')]
    elif key=='roof':
        c,n,o=[load(TOWN/f'T_Town_RoofTile_{name}.png') for name in ('BaseColor','Normal','ORM')]
        c = c*colour(key)/c.mean((0,1))
        n[:,:,1] = 1.-n[:,:,1]
    else:
        c,n,o=dock('wall')
        # A very light limewash variation. The substrate remains the approved render.
        c = colour(key)+1.5*(c-c.mean((0,1)))+(.019*grain(32)+.009*grain(8))[...,None]
        o[:,:,1] = np.clip(.802+.039*grain(12)+.045*grain(.89),.55,.986)
    rawpack(key,c,n,o[:,:,0],o[:,:,1],o[:,:,2])


def manifest():
    result = {}
    for key in MATERIALS:
        paths = {i: str(MAPS / f'{key}_{i}.png') for i in ('basecolor','normal','orm')}
        if not all(Path(p).is_file() for p in paths.values()):
            print('Pending maps for',key)
            return
        values = {k:hashlib.sha256(Path(p).read_bytes()).hexdigest() for k,p in paths.items()}
        paths = {k:Path(p).relative_to(HERE).as_posix() for k,p in paths.items()}
        result[key] = dict(**paths,span=list(span(key)),normal_format='OpenGL',normal_strength=1.,
                           tint=[1.,1.,1.],alpha=MATERIALS[key][4],sha256=values)
    writejson(HERE/'new-manifest.json',result)
    os.replace(HERE/'new-manifest.json',HERE/'manifest.json')
    print('Manifest ready for',len(result),'materials')


if __name__=='__main__':
    for i,key in enumerate(MATERIALS):
        if len(sys.argv)>1 and key not in sys.argv[1:]: continue
        print('Preparing',key,flush=True)
        rng = np.random.default_rng(430+i)
        if key in ['azulejo','floor']: ceramics(key)
        elif key in ['granite','plinth']: granite(key)
        elif key in ['wood','boards']: timber(key)
        elif key in ['green','fascia','steel','iron','rubber','paint','glass']: enamel(key)
        else: stock(key)
    manifest()
