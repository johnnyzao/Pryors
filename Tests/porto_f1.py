"""Exercise both Porto bank paths and reject duplicate and stale source faces."""
from pathlib import Path
import json, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
import porto_ground_cuts as cuts
import porto_coast

river = root/'Assets/Maps/PortoGaia/River'
data = json.loads((river/'terrain.json').read_text())
p = data['positions']
v = list(zip(p[::3],p[2::3],p[1::3]))
t = data['indices']
l = (river/'surfaces.bin').read_bytes()
cover = (river/'cover.bin').read_bytes()
coast = json.loads((river/'layout.json').read_text(encoding='utf8'))['coast'][0]
patch = json.loads((root/'Assets/Environments/Pharmacy/F1/ground.json').read_text())
assert len(patch['replace'])==128
for coastal in [False,True]:
    points = v.copy()
    slots = porto_coast.shape(points,t,l,cover,coast)[0] if coastal else cover
    vertices,indices,layers,materials=cuts.apply(points,t,l,slots,('F1','C1','C2','N1','T1'))
    assert vertices[:len(v)]==points
    for layer in (1,2):
        def signature(a,b,c):
            return [(a[i*3:i*3+3],c[i]) for i,k in enumerate(b) if k==layer]
        assert signature(t,l,slots)==signature(indices,layers,materials)
    print('PASS Porto bank coastal',coastal,'delta',len(layers)-len(l))
    for args in [(points,t,l,slots,[('a',patch),('b',patch)]),(vertices,indices,layers,materials,[('a',patch)])]:
        try: cuts.compose(*args)
        except ValueError: pass
        else: raise AssertionError('Conflicting patch accepted')
print('PASS F1 preserved road and pavement, rejected conflicting cuts')
