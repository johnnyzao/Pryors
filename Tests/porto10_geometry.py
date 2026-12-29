"""Check Bolhao geometry and the same pedestrian paths used by the native test."""
import ast
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'Assets/Maps/PortoGaia/Bolhao'
layout = json.loads((ART.parent/'River/layout.json').read_bytes())
lot = layout['buildings'][229]
assert lot['kind']=='scenery' and lot['base']==lot['low']==45
assert 229 not in json.loads((ART.parent/'River/game.json').read_bytes())['reserved']
a,b,c = lot['p'][:3]
width,depth = math.dist(a,b), math.dist(b,c)
assert abs(width-33)<.002 and abs(depth-20)<.002
materials = json.loads((ART/'materials.json').read_bytes())
for name,path in materials.items():
    assert (ROOT/(path.replace('/Game/','Content/')+'.uasset')).is_file(), name
hulls = json.loads((ART/'collision.json').read_bytes())
boxes = []
for hull in hulls:
    bounds = [(min(axis),max(axis)) for axis in zip(*hull)]
    for (lo,hi),limit in zip(bounds,[width/2,depth/2]):
        assert -limit<lo<hi<limit, hull
    boxes.append(bounds)

# Isolate the pure route generator from the editor-only module.
tree = ast.parse((ROOT/'Tools/porto10.py').read_text())
route = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='routes')
ns = {}
exec(compile(ast.Module(body=[route],type_ignores=[]),'routes','exec'),ns)
paths = list(ns['routes']())
samples = 0
for path in paths:
    for start,end in zip(path,path[1:]):
        steps = math.ceil(math.dist(start,end)/5)
        for i in range(steps+1):
            x,y,z = [(p+(q-p)*i/steps)/100 for p,q in zip(start,end)]
            support = abs(y)>9.32
            for (l,r),(bottom,top),(low,high) in boxes:
                dx,dy = max(l-x,x-r,0), max(bottom-y,y-top,0)
                if math.hypot(dx,dy)>.42:
                    continue
                if bottom==-3 and top==3 and abs(high-low-3.68)<.01:
                    high = low+.08+.6*(min(top,max(bottom,y))+3)
                if dx==dy==0 and abs(high-z)<.15:
                    support=True
                cap = math.sqrt(max(0,.42**2-dx**2-dy**2))
                assert high<=z+.71-cap or low>=z+1.67+cap,(x,y,z,l,r,bottom,top,low,high)
            assert support,(x,y,z)
            samples+=1
print('PASS',len(paths),'paths',samples,'samples',len(hulls),'hulls',len(materials),'materials')

