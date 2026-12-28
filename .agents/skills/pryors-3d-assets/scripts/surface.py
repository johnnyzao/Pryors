"""Height map to a worked surface: relief, shade in the hollows, wear on the edges, chips, rust, runs and gloss.

python surface.py panel.png recipe.json out/T_Family     writes _BaseColor, _Normal (OpenGL) and _ORM

Everything comes from the same height, so a mark always sits where the shape puts it. Recipe, all optional but "colour":
  colour [r,g,b] sRGB 0-1 · tile "x", "y", "xy" or "" · seed · rough · metal
  shade    how dark the hollows are in the occlusion channel          grime  dirt gathered in those hollows, in the colour
  fade     broad uneven tone of old paint or cloth                    edge   worn, lighter paint on raised edges
  chip     share of the raised edges where the paint is gone          rust   how much bare metal has oxidised
  run      dirty water below chips and hollows                        ground dirt rising from the bottom of the panel
  grain    fine roughness of the surface in millimetres               dent   broad bumps of a beaten sheet, in millimetres
  paint    image used instead of the flat colour: letters, wood, two colours. Its alpha says where the surface may wear
  gather   how much the chips keep together: high for one big patch on a sheet, low for a tile, where a patch would repeat
  apart    true: opposite borders of a panel that does not repeat wear differently. Always use it on new narrow panels
  streak   thin vertical marks of water in the tone: 1 on painted sheet, near 0 on concrete, floors and ceilings
  under    [r,g,b] what a chip uncovers instead of metal, for a label painted over a painted wall
Needs numpy, scipy and Pillow. No light is painted: a hollow is dark because of dirt, never on one side only.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
D = dict(tile='x', seed=1, rough=.55, metal=0., shade=.8, grime=.45, fade=.12, edge=.35, chip=.12, rust=.7, run=.35, ground=.25, grain=.05, dent=0., paint='', under=None, gather=.75, streak=1., apart=False)


def work(H, m, recipe):
    """H height in metres, m metres per pixel. Returns colour, normal and ORM as arrays from 0 to 1."""
    R = D | recipe; h, w = H.shape
    mode = ('wrap' if 'y' in R['tile'] else 'nearest', 'wrap' if 'x' in R['tile'] else 'nearest'); rng = np.random.default_rng(R['seed'])
    blur = lambda v, metres: gaussian_filter(v, metres/m if np.isscalar(metres) else [k/m for k in metres], mode=mode)
    H = blur(H, 1.2*m)                                                                    # no stair steps in the relief
    unit = lambda v: (lambda a, b: np.clip((v - a)/(b - a + 1e-12), 0, 1))(*np.percentile(v, (1, 99)))
    # sizes in metres: marks keep their real size. Always wrapped: a clamped border would exaggerate the wear there
    ph, pw = (round(.4/m) if R['apart'] and k not in R['tile'] else 0 for k in 'yx')
    noise = lambda metres: unit(gaussian_filter(rng.standard_normal((h + ph, w + pw)), metres/m if np.isscalar(metres) else [k/m for k in metres], mode='wrap')[:h, :w])
    step = lambda v, a, b: (lambda t: t*t*(3 - 2*t))(np.clip((v - a)/(b - a), 0, 1))

    c, allow = np.ones((h, w, 3))*np.array(R['colour']), 1.
    if R['paint']:
        q = (Image.open(R['paint']) if isinstance(R['paint'], str) else R['paint']).convert('RGBA').resize((w, h), Image.LANCZOS)
        q = np.asarray(q)/255; c, allow = q[..., :3], q[..., 3]
    hollow = sum(np.clip(blur(H, r) - H, 0, None)*k for r, k in ((.008, 1.), (.03, 1.), (.09, .8))); hollow = np.clip(hollow/(np.percentile(hollow, 98) + 1e-9), 0, 1)
    raised = np.clip(H - blur(H, .010), 0, None); raised = np.clip(raised/(np.percentile(raised, 98) + 1e-9), 0, 1)

    patch = .4*noise(.03) + .35*noise(.010) + .25*noise(.004)
    area = noise(.16)                                                                     # wear gathers in places, never along every edge
    worn = step(raised*.65 + patch*.45 + area*.35, .72, 1.05)*R['edge']*allow
    want = raised*.30 + patch*.5 + area*R['gather']; level = np.percentile(want, 100 - 100*min(R['chip'], 1)*.25) if R['chip'] else 9.
    chip = step(want, level, level + .02)*allow; rim = np.clip(blur(chip, .004) - chip, 0, 1)*2
    oxide = chip*step(noise(.02) + R['rust'] - .5, .15, .45)*(R['rust'] > 0)
    # water runs down the image: a one-sided trail under each chip, broken up by thin vertical streaks
    trail = chip; decay = np.exp(-1/(.12/m)); acc = np.zeros(w); run = np.zeros_like(H)
    for _ in range(2 if 'y' in R['tile'] else 1):
        for y in range(h): acc = np.maximum(acc*decay, trail[y]); run[y] = acc
    streak = noise((.25, .004)); run = np.clip(blur(run, (.01, .002)) - chip, 0, 1)*step(streak, .35, .8)
    low = np.linspace(0, 1, h)[:, None]; mud = step(low + (noise(.05) - .5)*.25, .72, 1.05)*R['ground'] if 'y' not in R['tile'] else 0*H

    mix = lambda c, k, to: c*(1 - k[..., None]) + np.array(to)*k[..., None]
    c = c*(1 + (noise(.30) - .5)*2*R['fade'] + (noise(.02) - .5)*R['fade']*.7 + (streak - .5)*R['fade']*1.3*R['streak'])[..., None]
    dark = np.array(R['colour'])*.22 + np.array([.05, .04, .03])
    c = mix(c, np.clip(hollow*(.65 + .5*noise(.06)), 0, 1)*R['grime'], dark)
    c = mix(c, worn, np.clip(np.array(R['colour'])*1.15 + .12, 0, 1))
    c = mix(c, np.clip(rim, 0, 1)*.5*bool(R['chip']), np.array(R['colour'])*.45)
    c = mix(c, run*R['run'], [.27, .15, .08] if R['rust'] else dark)
    c = mix(c, mud, [.30, .26, .21])
    c = mix(c, chip, R['under'] or [.40, .40, .39]); flake = noise(.006)
    c = mix(c, oxide, [.36, .17, .08]); c = mix(c, oxide*step(flake, .5, .9)*.8, [.20, .09, .05])

    grain = blur(rng.standard_normal((h, w)), 1.1*m); grain /= grain.std()
    relief = H + (noise(.22) - .5)*R['dent']/1000 - chip*(.0002 if R['under'] else .0006) + grain*R['grain']/1000*(.35 + oxide*2); gy, gx = np.gradient(np.pad(relief, 1, 'wrap'), m); gy, gx = gy[1:-1, 1:-1], gx[1:-1, 1:-1]
    if 'y' not in R['tile']: gy[[0, -1]] = gy[[1, -2]]
    if 'x' not in R['tile']: gx[:, [0, -1]] = gx[:, [1, -2]]
    n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)

    rough = R['rough'] + hollow*.18 - worn*.12 + (noise(.05) - .5)*.16 + (streak - .5)*.08 + run*R['run']*.15 + mud*.3
    rough = rough*(1 - chip) + chip*(.5 if R['under'] else .42*(1 - oxide) + .88*oxide); metal = np.maximum(R['metal']*(1 - chip), chip*(1 - oxide)*(not R['under']))
    return [np.clip(v, 0, 1) for v in (c, n*.5 + .5, np.dstack([1 - np.clip(hollow, 0, 1)*R['shade'], rough, metal]))]


def read(src):
    src = Path(src); info = json.loads(src.with_suffix('.json').read_text()); H = np.asarray(Image.open(src)).astype('f8')/65535*info['depth_m']
    return H, info['width_m']/H.shape[1]


def main(src, recipe, out):
    H, m = read(src); maps = work(H, m, json.loads(Path(recipe).read_text())); out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    for tag, v in zip(('BaseColor', 'Normal', 'ORM'), maps): Image.fromarray((v*255 + .5).astype('u1')).save(f'{out}_{tag}.png', optimize=True)
    print(f'{out.name}: {H.shape[1]}x{H.shape[0]}, {1/m:.0f} texels/m, relief {np.degrees(np.arccos(np.clip(maps[1][..., 2]*2 - 1, -1, 1))).mean():.1f} degrees')


if __name__ == '__main__': main(*sys.argv[1:4])
