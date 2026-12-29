"""Convert the measured cafe boundary into a verified bank replacement."""
import json, math, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
from porto_coast import shape
from porto_ground_cuts import compose
src=root/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads(f.read_text('utf8'))
terrain=read(src/'terrain.json')
p=terrain['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
ids=terrain['indices']
layers=(src/'surfaces.bin').read_bytes()
slots,_,_=shape(v,ids,layers,(src/'cover.bin').read_bytes(),read(src/'layout.json')['coast'][0])
patch={'replace':{},'insert':[]}
angle=math.radians(15.676459038262687)
c,s=math.cos(angle),math.sin(angle)
def world(x,y,z):
    return [189.37+x*c-y*s,236.46+x*s+y*c,z]
def area(a,b,c):
    return ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
removed=0
for i,remaining in read(root/'output/porto-C2-life/cut.json'):
    orig=[v[j] for j in ids[3*i:3*i+3]]
    outside=[]
    for poly in remaining:
        for j in range(1,len(poly)-1):
            t=[world(*q) for q in (poly[0],poly[j],poly[j+1])]
            if abs(area(*t))<1e-8:continue
            assert area(*t)*area(*orig)>0
            outside.append(t)
    removed+=abs(area(*orig))-sum(abs(area(*t)) for t in outside)
    patch['replace'][str(i)]={'source':orig,'outside':outside}
assert abs(removed-1125.6)<.0001
combined=[('F1',read(root/'Assets/Environments/Pharmacy/F1/ground.json')),('C2',patch)]
a,b,g,h=compose(v,ids,layers,slots,combined)
assert [i for i in g if i]==[i for i in layers if i]
(root/'Assets/Environments/PortoC2/ground.json').write_text(json.dumps(patch,separators=(',',':')))
print('PASS F1 + C2 after shape',len(patch['replace']),removed,len(g))
