"""Shared JewellerGoods atlas. All surface coordinates are local to trim panels."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

D = Path(__file__).resolve().parent
ROOT = next(p for p in D.parents if (p/'Pryors.uproject').is_file())
S = ROOT/'Assets/Environments/Shared/SteelProps'
rng = np.random.default_rng(349)
channels = ['BaseColor', 'Normal', 'ORM']
atlas = [np.zeros((1024, 1024, 3), dtype='uint8') for _ in channels]
regions = {}


def begin(name, left, top, width, height):
    global X, Y, x, y, grain, broad, pore
    X, Y = left, top
    regions[name] = [left+5, top+5, width-10, height-10]
    y, x = np.indices((height, width))
    grain = rng.standard_normal(x.shape)
    broad = blur(grain, 15)*45
    pore = blur(grain, 1.45)*4


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.array(a)*(1-t) + np.array(b)*t


def lay(colour, height, roughness, metallic, occlusion):
    dy, dx = np.gradient(height)
    normals = np.stack((-dx, dy, np.ones_like(dx)), axis=2)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    orm = np.stack([np.broadcast_to(z, x.shape) for z in (occlusion, roughness, metallic)], axis=2)
    for dst, src in zip(atlas, (colour, (normals+1)*127.5, orm*255)):
        dst[Y:Y+x.shape[0], X:X+x.shape[1]] = np.clip(np.round(src), 0, 255)


def borrow(name, channel):
    region = json.loads((S/'regions.json').read_text())[name]
    ix, iy, w, h = region
    src = Image.open(S/f'T_SteelProps_{channel}.png').convert('RGB')
    return np.asarray(src.crop((ix, iy, ix+w, iy+h)).resize(x.shape[::-1]), float)


begin('dial', 0, 0, 512, 512)
regions['dial'] = [4, 4, 504, 504]
height = np.pad(np.asarray(Image.open(D/'dial-height.png'), float)/65535, 4, mode='edge')
height = np.maximum(0, .93*height-.08)
radius = np.hypot(x-256, y-256)
second = np.hypot(x-256, y-379.48)
gold = (height>.19).astype(float)
lines = ((height>.012) & (height<=.19) & ((second>5.76*12.6) | (height>.085))).astype(float)
occlusion = np.maximum(blur(height, 6)-height, 0)
recess = np.exp(-((second-74)/2)**2)
dial = mix([226, 211, 183], [106, 77, 42], lines+recess+.65*occlusion)
dial = mix(dial, [189, 124, 48], gold)
dial = mix(dial, [70, 47, 21], (height>.75).astype(float))
lay(dial+(grain*3+broad*1.6-occlusion*135)[..., None],
    blur(height, .8)*5+.018*np.sin(radius*1.15)+grain*.02,
    .4-.19*gold+.022*pore, .09+gold*.47, 1-occlusion*2-.25*recess)

begin('strap', 512, 0, 256, 512)
u = x+1.9*broad+1.2*pore
v = y+2.6*broad+1.5*pore
furrow = np.maximum(np.exp(-((u-125)/4)**2), np.exp(-((v%61-29)/3.3)**2))
furrow = np.maximum(furrow, np.exp(-((abs(u-128)-73)/4)**2))
border = np.abs(abs(x-128)-99)
stitch = np.exp(-(border/2.6)**2)*np.clip(8-abs(y%23-11), 0, 1)
crease = np.exp(-((v-20)/3)**2)+np.exp(-((v-492)/3)**2)
leather = [87, 47, 31]+(5*grain+4*pore+5*broad+12*furrow-11*crease)[..., None]
lay(mix(leather, [211, 153, 94], stitch),
    .08*grain+.15*pore-1.6*furrow+stitch*2-.7*crease,
    .38+pore*.045+stitch*.14, 0, .94-.25*furrow-.17*crease)

begin('velvet', 768, 0, 256, 256)
nap = borrow('velvet','BaseColor').mean(axis=2)
nap -= nap.mean()
lay([18, 38, 32]+(nap+grain*3+broad*2.7)[..., None],
    .095*grain+.17*pore+.015*nap, .83+.045*broad-.018*nap, 0,
    .91+.04*pore+.04*broad)

begin('case', 768, 256, 256, 256)
edge = np.minimum(y, 255-y)
rub = np.clip(1.7-edge/6+grain*.25+pore*.3+broad*.48, 0, 1)
rub = np.maximum(rub, np.clip(broad*.41+grain*.35-.78, 0, 1))
lay(mix([48,31,26],[163,106,64],rub)+(4*grain+4*pore+3*broad)[..., None],
    .12*grain+.29*pore-rub*.75, .48+.055*broad+.13*rub, 0, .9+.04*pore+.035*broad)

begin('linen', 0, 512, 512, 512)
crease = np.exp(-((y-413+3*broad)/5)**2)
edge = np.minimum(y, 511-y)
hem = np.exp(-((edge-10)/3)**2)
weave = np.sin(x*1.73+.3*pore)*np.cos(y*1.62)
lay([206, 189, 160]+(grain*4+weave*7+broad*3-crease*13-hem*33)[..., None],
    .086*grain+.104*weave+.035*pore-1.3*hem-.6*crease, .74+.038*pore+.025*broad, 0,
    .91-.23*hem-.15*crease+.045*pore+.027*broad)

# Reuse the VTD steel grain and brass stock. The cut of the die is local to each strip.
base = ROOT/'Assets/Shared/Materials/Dock07/steel'
for i, (name, left, top, width, height) in enumerate((
        ('gold',512,512,512,128), ('wire',512,640,512,64), ('flutes',512,704,512,64),
        ('shoulder',512,768,256,128), ('aged',768,768,256,128))):
    begin(name,left,top,width,height)
    steel = np.asarray(Image.open(base/'steel_roughness.png').convert('L').resize((width,height)), float)
    steel = (steel-steel.mean())/(steel.std()+.01)
    brass = borrow('brass','BaseColor').mean(axis=2)
    brass -= brass.mean()
    mark = np.zeros_like(steel)
    if name=='wire':
        mark = np.cos((x-5)*np.pi*2*33/(width-10)+y*.112)
    elif name=='flutes':
        mark = np.cos((x-5)*np.pi*2*24/(width-10))
    elif name=='shoulder':
        mark = -np.exp(-((abs(y-height*.5)-height*.19)/4.3)**2)
    colour = [228,165,76] if name!='aged' else [148,99,48]
    lay(colour+(mark*37+brass*.83+steel*2.35+grain*1.6)[..., None],
        mark*1.27+.11*blur(grain,(.45,3.8))+grain*.018,
        .235+steel*.037+grain*.015-mark*.05, .49, .968+mark*.24+.019*steel)

for i, (name, tint) in enumerate((
        ('onyx',[15,12,13]), ('pearl',[244,227,196]), ('black',[20,20,23]),
        ('facet0',[128,146,170]), ('facet1',[197,207,222]), ('facet2',[244,245,245]),
        ('facet3',[154,171,199]), ('facet4',[228,221,209]))):
    begin(name,512+i*64,896,64,128)
    fiber = name=='black'
    lay(tint+(broad*3.3+grain*(4 if fiber else 1.15))[..., None],
        grain*(.1 if fiber else .012)+.047*pore, (.89 if fiber else .152)+.022*pore, .03, .953+.028*broad)

for tag, data in zip(channels,atlas):
    Image.fromarray(data).save(D/f'T_JewellerGoods_{tag}.png')
(D/'regions.json').write_text(json.dumps(regions,indent=2))
