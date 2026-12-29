"""Regression for the V3 non-playable Porto facades, independent of the editor."""
import json
import math
import sys
from pathlib import Path
from collections import Counter

root=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
folder=root/'Assets/Maps/PortoGaia/River'
kit=folder/'Facades'
sys.path.insert(0,str(kit))
import facades

buildings=json.loads((folder/'layout.json').read_text(encoding='utf8'))['buildings']
reserved=set(json.loads((folder/'game.json').read_text())['reserved'])
meshes=json.loads((kit/'kit.json').read_text())
base=set(int(key.split('/')[0]) for key in facades.DOORS)
assert len(buildings)==561 and len(base)==539 and set(range(561))-base<=reserved
active=facades.active_lots(base,reserved)
assert 15 not in reserved and 15 not in active
assert not active.intersection(facades.RUNTIME_SITES)
assert len(active|set(facades.RUNTIME_SITES)|reserved)==561
assert not facades.active_lots({15,40,50,154,210,340,356,365,402,431,492,509,555},[])
print('Eligible scenery lots',len(active),'dedicated lots',sorted(base-active))
totals=Counter()
columns=0
varied=0
groups=set()
for i,b in enumerate(buildings):
    if i not in base:continue
    instances=list(facades.parts(i,b))
    assert instances==list(facades.parts(i,b))
    kinds=Counter(n for n,v in instances)
    assert kinds['Stone_granite']==kinds['Trim_cloud']==kinds['Gable']==1
    assert kinds['Door0']<=2
    assert kinds['Balcony']<=kinds['Window1']
    elevations={}
    for name,(x,y,z,sx,sy,sz,yaw) in instances:
        assert all(math.isfinite(a) for a in (x,y,z,sx,sy,sz,yaw))
        assert min(sx,sy,sz)>0
        assert name in meshes or name in ('Stone_granite','Trim_cloud')
        groups.add((name,x//320,y//320))
        if name.startswith('Window'):
            elevations.setdefault((x,y),set()).add(name)
    for variants in elevations.values():
        columns+=1
        varied+=len(variants)>1
    totals.update(kinds)
assert totals['Gable']==539
assert all(totals['Window'+str(i)]>0 for i in range(6))
assert varied>columns*.6
for name,faces in meshes.items():
    assert 0<len(faces)<=122
    for tri,uv in faces:
        assert len(tri)==3 and len(set(tuple(p) for p in tri))==3
        assert all(0<=v<=1023 and int(v)==v for v in uv)
print('V3 source PASS',dict(totals))
print('Mixed vertical stacks',varied,'of',columns,'groups',len(groups),'triangles before culling',sum(n*(len(meshes[k]) if k in meshes else 12) for k,n in totals.items()))
