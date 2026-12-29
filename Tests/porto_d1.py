"""Check the Porto D1 geometry, placements and access against the River plan."""
from pathlib import Path
import math, json, gzip, re

root = Path(__file__).resolve().parents[1]
folder = root/'Assets/Environments/PortoD1'
source = root/'Source/Pryors/Gameplay/Modes/Simulation'
plan = json.loads((root/'Assets/Maps/PortoGaia/River/layout.json').read_bytes())
building = plan['buildings'][492]
a,b,c = building['p'][:3]
assert all(abs((i+j)*50-value)<.01 for i,j,value in zip(a,c,(-15571.05,-47996.25)))
assert abs(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))-33.30470244)<1e-5
assert building['floors']==5 and building['base']==44.112 and building['low']==43.894
assert 3+2*int(math.dist(a,b)/3.5)*building['floors']==33
items=json.loads((folder/'Placements.json').read_text())
with gzip.open(folder/'Geometry.json.gz','rt') as f: models=json.load(f)
assert len(items)==270 and len(models)==14
assert set(models)=={'Hall'}|{row['model'] for row in items if 'dimensions' in row}
text=(source/'PryorsPortoD1Layout.inl').read_text()
assert len(re.findall(r'TEXT\("',text))==len(items)
for key,groups in models.items():
    for rows in groups.values():
        assert len(rows)%3==0 and rows and all(len(r)==8 and all(map(math.isfinite,r)) for r in rows)
points=models['Hall']['stone']
for x,z in [(-180,-23.72837),(180,-22.8037)]:
    assert any(abs(r[0]-x)<.01 and abs(r[1]-550)<.01 and abs(r[2]-z)<.01 for r in points)
    assert any(abs(r[0]-x)<.01 and abs(r[1]-300)<.01 and abs(r[2])<.01 for r in points)
sizes={'Counter':(.68,1.8),'LargeLocker':(.90,1),'Locker':(.52,.45),'ShopShelf':(.48,1.10),'WoodCrate':(.90,1.15),'CashRegister':(.40,.42)}
blocks=[]
for row in items:
    if 'dimensions' in row:continue
    name=row['model']
    assert (root/f'Content/Pryors/Environments/Interiors/SM_{name}.uasset').is_file()
    x,y=row['centerXY']
    w,d=sizes[name]
    if row['blenderYaw']%180:w,d=d,w
    blocks.append((x*100,-y*100,w*50,d*50))
for x,y1,y2 in [(0,710,-180),(-413,280,-125),(413,280,-125),(-330,-180,-420),(330,-180,-420)]:
    for side in (-53,53):
        gap=min(math.hypot(max(0,abs(x+side-u)-w),max(0,y2-v-d,v-d-y1)) for u,v,w,d in blocks)
        assert gap>40,(x,side,gap)
print('D1 PASS 33 scenery instances, 14 meshes, 270 poses, 5 paired paths and ramp contacts')
