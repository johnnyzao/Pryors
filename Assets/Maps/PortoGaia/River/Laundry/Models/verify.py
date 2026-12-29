import json,numpy as np
from PIL import Image
from pathlib import Path
models=json.load(open("kit.json"))
normals=json.load(open("normals.json"))
for name,items in models.items():
 xyz=np.array([p for p,u in items]);uv=np.array([u for p,u in items]);n=np.array(normals[name])
 assert xyz.shape==n.shape and np.allclose(np.linalg.norm(n,axis=2),1,atol=.00001)
 assert uv.min()>0 and uv.max()<1
 assert np.min(np.abs(np.linalg.det(uv[:,1:]-uv[:,:1])))>1e-8
 a,b=(xyz[:,1:]-xyz[:,:1]).transpose(1,0,2)
 cross=np.cross(b,a)
 assert np.min(np.linalg.norm(cross,axis=1))>1e-8
 assert np.all((cross*n.mean(axis=1)).sum(axis=1)>0)
 print(name,len(items),xyz.min(axis=(0,1)),xyz.max(axis=(0,1)))
normal,dx=[np.asarray(Image.open(x+".png")) for x in ["Normal","DX"]]
assert np.all(dx[:,:,1]==255-normal[:,:,1]) and np.all(dx[:,:,::2]==normal[:,:,::2])
for f in ["DX.png","BaseColor.png","ORM.png"]:assert Image.open(f).size==(2048,2048)
print("Shared atlas bytes:",sum(Path(f).stat().st_size for f in ["DX.png","BaseColor.png","ORM.png"]))


# Check the host lot against the V3 source instead of assuming a generic balcony.
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import laundry
anchor=next(r for r in laundry.anchors() if r[0]==271)
scale=np.array(anchor[4][3:6])
assert np.allclose(scale,[.82,.92,1])
original=json.loads((laundry.RIVER/"Facades/kit.json").read_text())["Balcony"]
host=np.array([tri for tri,_ in original])*scale
outer=np.array([tri for tri,_ in models["LaundryEstiva"]])
assert np.allclose(host.max(axis=(0,1)),[1.558,.8234,1.08])
assert .004<outer[0:28,:,1].max()-host[:,:,1].max()<.012
for x in np.arange(-9,10)*.164:
    for height in (.235,1.055):
        bolts=outer[(abs(outer[:,:,0]-x)<.013)&(abs(outer[:,:,2]-height)<.013)&(outer[:,:,1]>.84)]
        assert len(bolts)>=6
tip=outer[(abs(outer[:,:,0]-.2684)<.03)&(abs(outer[:,:,1]-1.158)<.035)&(outer[:,:,2]>1.060)]
assert len(tip)>10
print("Lot 271 dimensions, slab cover, 38 iron fasteners and front peg verified.")
