"""Build the Kouki workshop mask from the same unwrapped half as game_car.make_paint."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Tools/Atelier/CarBody'))
import game_car as game
from raster import Sheet

work = ROOT / 'output/kouki-light'
atlas = ROOT / 'Assets/Vehicles/Kouki/Atlas'
for suffix in ('', 'LOD1', 'LOD2', 'LOD3'):
    for part in ('kouki', 'koukiBay'):
        name = f'{part}{suffix}.fvc'
        assert (work / 'fleet' / name).read_bytes() == (ROOT / 'Content/Pryors/Fleet' / name).read_bytes(), name
model, slots, parts, _ = game.low(work)
mesh = game.L.take(model, game.drawn(model, slots))
slot = np.asarray(slots)[mesh['slot']]
part = np.asarray(parts)[mesh['part']]
base = np.asarray(Image.open(atlas/'T_Kouki_Base.png'))
size = base.shape[0]
uv = np.load(work/'uv.npy') * [1,-1] + [0,1]
sheet = Sheet(uv, mesh['p'], mesh['n'], size)
owner = sheet.face
panels = np.isin(part, ['Body','Front-1','Front1','Boot'])
paint = slot == 'paint'
roof = (paint & np.isin(part,['Body','Boot']))[owner] & (sheet.p[...,2] >= 114)
mirrors = paint & np.isin(part,['Front1','Front-1']) & (abs(mesh['p'][...,1].mean(1)) > 89)
trim = panels & np.isin(slot,['BayB7252C','BayB7252D'])
rims = np.char.startswith(part,'Roda_') & np.isin(slot,['WheelFace','WheelFlank','WheelLip','WheelBarrel'])
cabin = panels & np.isin(slot,['Bay414D59','Bay252D38','Bay414D5A','Bay252D39'])
mask = np.stack([roof | mirrors[owner],trim[owner],rims[owner],cabin[owner]],axis=-1) & sheet.own[...,None]
assert mask.sum(2).max() == 1
assert np.all(mask.sum((0,1)) > 100)
assert not mask[np.char.startswith(slot,'Lamp')[owner]].any()
print('Workshop pixels: secondary, trim, rims, cabin',mask.sum((0,1)))
print('Body pixels', ((base[...,3]>128) & ~mask[...,0] & sheet.own).sum())
zones = sheet.spread(mask)
dist = distance_transform_edt(zones[...,2])
y,x = np.unravel_index(dist.argmax(),dist.shape)
print('Wheel solid UV', (x+.5)/size,(y+.5)/size,'radius',dist[y,x])
# Interchange fills RGB at zero alpha. Keep the four independent mask channels intact.
packed = zones.astype('uint8')*255
packed[...,3] = np.maximum(2, 255-packed[...,3])
Image.fromarray(packed).save(atlas/'T_Kouki_Workshop.png')
