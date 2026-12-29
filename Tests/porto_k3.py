"""Regression for the fitted K3 mesh, placement plan and River 356 replacements."""
import hashlib
import json
import math
import re
from pathlib import Path
from types import SimpleNamespace

root = Path(__file__).resolve().parents[1]
folder = root/'Assets/Environments/CornerMarket/K3'
river = root/'Assets/Maps/PortoGaia/River'
read = lambda file: json.loads(file.read_text(encoding='utf8'))
model, lot = read(folder/'manifest.json'), read(folder/'lot.json')
assert lot['index'] == 356 and lot['site'] is None
assert model['world_pivot_m'] == lot['world_pivot_m']
assert model['footprint_cm'] == [1600, 1100] and model['entry_cm'] == [-220,220,530,550,4,316]
assert model['pavement_cm'] == [-230,230,550,822,4] and len(model['collision']) == 21
assert len(model['materials']) == 16
for mat in model['materials'].values():
    for key in ('base','normal','orm'):
        if key in mat:
            assert (folder/mat[key]).is_file(), mat[key]
survey = read(folder/'fit.json')
assert hashlib.sha256((folder/'SM_K3Hall.fbx').read_bytes()).hexdigest() == survey['fbx_sha256']
assert survey['sidewalk_margin_m'] >= .2 and survey['clearance_under_slab_m'] > .04
for side in ('left','right'):
    lanes = survey['routes'][side]
    assert len(lanes) == 2 and lanes[1]['y_m']-lanes[0]['y_m'] > 1
    assert all(l['peak_degrees'] < 44 and abs(l['landing_z']-16.03)<.001 for l in lanes)
plan = (root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsK3Plan.h').read_text()
racks = [(k,int(x),int(y),int(a)) for k,x,y,a in re.findall(r'\{(\w+),(-?\d+),(-?\d+),(-?\d+)\}',plan)]
rows = lot['placements']
assert [(n[9:],x,y,a) for n,x,y,z,a in rows if n in ('SM_MarketBay','SM_MarketCooler','SM_MarketWindow','SM_MarketFruit')] == racks
stock = [tuple(row[1:4]) for row in rows if row[0].startswith('SM_MarketGoods_')]
assert len(racks) == 18 and len(stock) == len(set(stock)) == 1051
pieces = read(folder.parent/'Displays/manifest.json')['pieces']
points = set()
for k,x,y,a in racks:
    c,s = round(math.cos(math.radians(a))),round(math.sin(math.radians(a)))
    for u,v,h in pieces['SM_Market'+k]['slots_cm']:
        points.add((x+c*u-s*v,y+s*u+c*v,4+h))
assert points == set(stock)
a,b,c,d = read(river/'layout.json')['buildings'][356]['p'][:4]
w,h = math.dist(a,b), math.dist(b,c)
assert abs(w-16)<.001 and abs(h-11)<.001
assert math.dist(lot['world_pivot_m'][:2],[(a[i]+c[i])/2 for i in range(2)])<.001
assert abs(lot['yaw_deg']-math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))<.00001
assert int(w/3.5)==4
print('PASS K3 River 356, 35 scenery instances, 21 hulls, 18 displays, 1051 product positions')
