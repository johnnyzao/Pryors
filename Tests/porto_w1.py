"""Regression checks for W1 geometry, paired lanes, grade and stock."""
import gzip,json,math,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from porto_coast import shape
folder=root/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads((folder/f).read_bytes())
plan=read('layout.json')
site=plan['buildings'][210]
a,b,c,d=site['p'][:4]
assert (a,c)==([464.661,-450.163],[483.777,-471.971])
assert site['base']==41.852 and site['floors']==4
assert math.floor(math.dist(a,b)/3.5)==6
terrain=read('terrain.json')
xyz=list(zip(*[terrain['positions'][j::3] for j in (0,2,1)]))
old=xyz.copy()
shape(xyz,terrain['indices'],(folder/'surfaces.bin').read_bytes(),(folder/'cover.bin').read_bytes(),plan['coast'][0])
assert all(p==q for p,q in zip(xyz,old) if abs(p[0]-474.219)<20 and abs(p[1]+461.067)<20)
with gzip.open(root/'Assets/Environments/PortoW1/geometry.json.gz','rt') as stream:data=json.load(stream)
assert len(data['boxes'])==99
assert len(data['groups'])==13 and sum(map(len,data['instances'].values()))==304
assert all(len(points)%3==0 for slots in data['groups'].values() for points in slots.values())
assert len(data['groups']['Entry']['granite'])==192
assert all(math.isclose(sum(v*v for v in row[:4]),1,abs_tol=2e-6) for poses in data['instances'].values() for row in poses)
for lane,middle,half,horizontal in [(0,-720,490,False),(-205,0,732,True),(-680,0,732,True),(504,0,190,False),(-504,0,190,False),(430,465,270,False),(-430,465,270,False),(736,615,180,True),(736,-615,180,True)]:
    for side in (-50,50):
        for x,y,z,w,d,h in data['boxes']:
            if z+h/2<.001 or z-h/2>1.84:continue
            u,v,du,dv=(x,y,w,d) if horizontal else (y,x,d,w)
            gap=math.hypot(max(0,abs(100*u-middle)-half-50*du),max(0,abs(100*v-lane-side)-50*dv))
            assert gap>40,(lane,side,x,y,gap)
print('W1 PASS 99 collision boxes, 304 stock parts, 13 meshes, 18 travel lanes, no coastal deformation')
