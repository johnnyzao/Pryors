"""Validate the N1 cut on all current Porto source triangles."""
import json, sys, math
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from porto_n1_fit import clip, area, CUTS, local, world, CENTRE, INDEX

folder=root/'Assets/Maps/PortoGaia/River'
read=lambda f: json.loads((folder/f).read_text(encoding='utf8'))
b=read('layout.json')['buildings'][INDEX]
assert b['p'][0]==[-241.5,233.64] and b['p'][2]==[-284.22,283.67]
data=read('terrain.json')
p=data['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
idx=data['indices']
layers=(folder/'surfaces.bin').read_bytes()
assert len(idx)==3*len(layers)
removed=0
count=0
changed=[]
for i,k in enumerate(layers):
    tri=[v[n] for n in idx[3*i:3*i+3]]
    out=clip(tri)
    if tri==out:
        continue
    assert k==0, (i,k)
    changed.append(i)
    count+=1
    removed+=abs(area(*tri))
    for j in range(0,len(out),3):
        q=out[j:j+3]
        assert area(*q)*area(*tri)>0
        removed-=abs(area(*q))
        x,y,z=local(*(sum(row)/3 for row in zip(*q)))
        assert all(not (a<x<b and c<y<d) for a,b,c,d in CUTS)
expected=sum((b-a)*(d-c) for a,b,c,d in CUTS)
assert abs(removed-expected)<.0001,(removed,expected)
assert math.dist(local(*world(15,9,14)),(15,9,14))<1.e-9
print(f'N1 PASS {count} bank triangles affected, {removed:.4f} square metres cut, road and sidewalk unchanged')

# Pin the adapter to the exact approved shell and incident bank faces.
import gzip
src=root/'Assets/Environments/PortoN1'
assert json.loads((src/'indices.json').read_text())==changed
with gzip.open(src/'geometry.json.gz','rt') as stream:
    groups=json.load(stream)['groups']
assert set(groups)=={'Structure','Fittings'}
assert 'Amber' not in groups['Structure']
for name,materials in groups.items():
    for key,points in materials.items():
        assert len(points)%3==0
        assert all(len(q)==5 and all(map(math.isfinite,q)) for q in points)
    print(name,sum(len(p)//3 for p in materials.values()),'triangles')
approach=groups['Structure']['sidewalk']
assert max(y for x,y,z,u,v in approach)==16.4
assert min(y for x,y,z,u,v in approach)==13.49
assert all(abs(z)<.00001 for x,y,z,u,v in approach if y<=14.09)
for x,y,z,u,v in approach:
    assert -2.801<=x<=2.801 and abs(z)<=.166
for side in [-1,1]:
    for j in range(17):
        x=(j-8)*59.995/17
        for floor in range(2):
            q=world(x,side*13.525,22.927+floor*3.35)
            assert math.dist(local(*q),(x,side*13.525,22.927+floor*3.35))<1e-8
print('N1 geometry PASS')

