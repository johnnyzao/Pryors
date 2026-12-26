"""Pack the approved locker finish at full scale, from Dock 07 painted steel and YardProps fittings."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
GATE = HERE.parents[3] / 'Shared/Materials/Dock07/gate'
YARD = HERE.parents[2] / 'Shared/YardProps'
REGIONS = dict(ldoor=(8, 8, 432, 984), lpaint=(456, 8, 280, 680), linner=(752, 8, 264, 680),
               black=(456, 704, 232, 36), plate=(704, 704, 50, 44), lbevel=(456, 764, 232, 9))
rng = np.random.default_rng(261226)
layers = {key: np.zeros((1024, 1024, 3), np.uint8) for key in ('BaseColor', 'Normal', 'ORM')}


def put(name, key, pixels):
    x, y, w, h = REGIONS[name]
    layers[key][y-7:y+h+7, x-7:x+w+7] = np.pad(pixels, ((7, 7), (7, 7), (0, 0)), mode='edge')


def panel(name, tone):
    _, _, w, h = REGIONS[name]
    y, x = np.mgrid[:h, :w].astype('f4')
    def tile(channel):
        source = np.asarray(Image.open(GATE / f'gate_{channel}.png').convert('RGB'), dtype='f4')
        return cv2.resize(source, (h, h), interpolation=cv2.INTER_AREA)[:, :w]
    def noise(sigma):
        p = cv2.GaussianBlur(rng.standard_normal((h, w)).astype('f4'), (0, 0), sigma)
        return p / p.std()
    def blend(a):
        return np.clip(a, 0, 1)
    def mix(mask, value):
        colour[:] += (value - colour) * mask[..., None]
    grain = noise(.58)
    fade = noise(26)
    flecks = noise(3)
    paint = tile('basecolor').mean(2)
    edge = np.minimum.reduce([x, w-1-x, y, h-1-y])
    grime = np.exp(-edge/10) * (.8 + .17*flecks) + blend((y/h-.84)*6)*.45
    colour = np.array(tone) + (paint - paint.mean() + 2.8*grain + 3.8*fade + 2.1*flecks - 17*grime)[..., None]
    rough = tile('orm')[:, :, 1] + 8*grain + 13*flecks + 22*grime
    metal = np.full_like(x, 12)
    ao = 252 - 45*grime
    height = .092*grain + .07*flecks
    if name == 'ldoor':
        for start in (.064, .812):
            for i in range(6):
                v = y - h*(start+i*.0262)
                span = blend((w*.254-np.abs(x-w*.5)-.38*np.abs(v))/4)
                hood = span*blend((v+10)/12)*blend((6-v)/2)
                slit = span*np.exp(-((v-7)/2.3)**2)
                height += hood*5.2 - slit*1.6
                ao -= 164*slit
                colour += (hood*14 - slit*85)[..., None]
                rough -= 14*hood
        # A bare holder with a recessed centre and two rivets.
        d = np.maximum(abs(x-w*.5)-w*.118, abs(y-h*.285)-h*.020)
        frame = blend(3.2-abs(d))
        height += 3*frame
        mix(frame, np.array([166, 162, 151]))
        metal += 203*frame
        rough -= 37*frame
        ao -= 110*np.exp(-((abs(d)-3.5)/1.8)**2)
        colour -= (40*np.exp(-((abs(d)-3.5)/1.5)**2))[..., None]
        for u in (-1, 1):
            r = np.hypot(x-w*.5-u*(w*.118+3), y-h*.285)
            height += 2*blend(4-r)
            mix(blend(4-r), np.array([89, 84, 78]))
        for u, v, length in ((.53,.425,.050), (.43,.70,.090)):
            line = np.zeros_like(x)
            cv2.line(line, (round(w*u),round(h*v)), (round(w*u+h*length*.8), round(h*(v-length))), 1., 1)
            scar = cv2.GaussianBlur(line,(3,3),.52)
            mix(scar, np.array([192,191,177]))
            height -= .8*scar
            rough += 33*scar
    elif name == 'lpaint':
        for a in (10, w-11):
            for b in (11, h-12):
                r = np.hypot(x-a,y-b)
                height += 2.2*blend(4-r)
                mix(blend(4-r), np.array([143,144,133]))
                colour -= (55*np.exp(-((r-4)/.78)**2))[...,None]
    else:
        ao -= 34
        rough += 22
    # Small chips and scuffs concentrated at the threshold. No baked lighting.
    chip = blend((3-edge + 1.2*flecks + .55*grain)*1.5)*blend((y/h-.88)*10)
    mix(chip, np.array([156,145,127]))
    metal += 171*chip
    height -= .65*chip
    rough -= 30*chip
    dy, dx = np.gradient(height)
    n = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    for key, pixels in [('BaseColor',colour),('Normal',127.5+127.5*n),('ORM',np.stack([ao,rough,metal],2))]:
        put(name,key,np.clip(pixels,0,255).round().astype('uint8'))


panel('ldoor',(111,120,109))
panel('lpaint',(110,119,108))
panel('linner',(91,99,89))
old = json.loads((YARD/'regions.json').read_text())
for tag, atlas in layers.items():
    source = np.asarray(Image.open(YARD/f'T_YardProps_{tag}.png').convert('RGB'))
    for part in ('black','plate','lbevel'):
        x,y,w,h = old[part]
        put(part, tag, source[y:y+h, x:x+w])
    Image.fromarray(atlas).save(HERE/f'T_LargeLocker_{tag}.png')
(HERE/'regions.json').write_text(json.dumps(REGIONS, indent=2))
