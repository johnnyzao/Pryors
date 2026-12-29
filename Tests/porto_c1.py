"""Check the C1 triangle stream and its compatibility with the shared ground composer."""
import gzip
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
from porto_ground_cuts import compose

river=ROOT/'Assets/Maps/PortoGaia/River'
src=ROOT/'Assets/Environments/PortoC1'
read=lambda p: json.loads(p.read_text(encoding='utf8'))
b=read(river/'layout.json')['buildings'][15]
assert b['p'][0]==[-148.07,-190.25] and b['base']==9.561
assert 15 not in read(river/'game.json')['reserved']
terrain=read(river/'terrain.json')
xyz=iter(terrain['positions'])
v=[(x,y,z) for x,z,y in zip(xyz,xyz,xyz)]
patch=read(src/'ground.json')
assert len(patch['replace'])==137
combined=compose(v,terrain['indices'],(river/'surfaces.bin').read_bytes(),(river/'cover.bin').read_bytes(),
                 [('C1',patch),('F1',read(src.parent/'Pharmacy/F1/ground.json'))])
assert len(combined[1])==3*len(combined[2])
def area(t):
    a,b,c=t
    return ((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2
removed=0
for row in patch['replace'].values():
    original=area(row['source'])
    assert all(area(t)*original>0 for t in row['outside'])
    removed+=abs(original)-sum(abs(area(t)) for t in row['outside'])
assert abs(removed-798.0294)<.001
with gzip.open(src/'geometry.json.gz','rt') as f:
    groups=json.load(f)['groups']['Structure']
assert len(groups)==7
floor=[]
for name,vs in groups.items():
    assert len(vs)%3==0
    for i in range(0,len(vs),3):
        t=vs[i:i+3]
        if name=='stone' and max(abs(p[2]) for p in t)<.14 and area(t)<0: floor.append(t)
assert abs(sum(abs(area(t)) for t in floor)-((41.997563-.6)*(19.001803-.6)+9.6*.3-.0288))<.1
print('C1 PASS',len(patch['replace']),'faces',removed,'square metres',sum(len(g)//3 for g in groups.values()),'triangles')
