"""Street coverage, winding and material regression check for both Porto banks."""
from pathlib import Path
import json
import numpy as np

root = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/River'
terrain = json.loads((root/'terrain.json').read_text())
layers = np.fromfile(root/'surfaces.bin','u1')
vertices = np.asarray(terrain['positions']).reshape(-1,3)[:,[0,2,1]]
source = vertices[np.asarray(terrain['indices']).reshape(-1,3)[layers>0]]


def normals(faces):
    return np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])


expected = -normals(source)[:,2].sum()/2
area = 0
samples = []
with (root/'streets.bin').open('rb') as stream:
    for label in ('Road','Walk','Granite','White','Iron','Patch'):
        count = int.from_bytes(stream.read(4),'little')
        assert count > 0
        faces = np.fromfile(stream,'<f4',count=9*count).reshape(count,3,3).astype(float)
        assert np.isfinite(faces).all()
        assert faces[:,:,1].min() < -200 and faces[:,:,1].max() > 200
        n = normals(faces)
        assert (n[:,2]<0).all(),label
        area -= n[:,2].sum()/2
        # Flat crossing C60. Keep only the nearby faces for the profile check.
        samples.append(faces[(faces[:,:,0].max(axis=1)>230) & (faces[:,:,0].min(axis=1)<248)
                             & (faces[:,:,1].max(axis=1)>-712) & (faces[:,:,1].min(axis=1)<-704)])
        print(label,count)
    assert not stream.read(1)
print('Projected area difference (square metres)',area-expected)
assert abs(area-expected)<.5

# Test the actual collision triangles, including the painted top, in both directions.
start,end = np.array([[229.43385,-710.29692],[248.76796,-705.17907]])
triangles = np.concatenate(samples)
for offset in np.linspace(-7,7,57):
    p = (start+end)/2 + (end-start)*offset/20
    edges_xy = triangles[:,1:,:2]-triangles[:,:1,:2]
    weights = np.linalg.solve(edges_xy.transpose(0,2,1),(p-triangles[:,0,:2])[...,None])[:,:,0]
    bary = np.column_stack((1-weights.sum(axis=1),weights))
    hit = (bary>=-1e-6).all(axis=1)
    z = (triangles[hit,:,2]*bary[hit]).sum(axis=1)
    t = np.clip((abs(offset)-1.6)/5.4,0,1)
    assert z.size and np.max(abs(z-(45+.09*(1-t)**2*(1+2*t))))<.003, (offset,z)

# The north exit must clear the intersection and join the existing apron.
import sys
from math import dist, radians, sin, cos
sys.path.insert(0,str(root.parents[3]/'Tools'))
from porto_north import deck, edges

access = json.loads((root/'layout.json').read_text())['access']
assert sum(r['p'][0] == [31,-728] for r in access) == 1
for road in access:
    slabs = list(deck(road))
    north = road['p'][0] == [31,-728]
    assert len(slabs) == 1 + north
    length = dist(road['p'][0],road['p'][-1]) - (12 if north else 0)
    assert all(abs(part[4]-length)<1e-6 for part in [slabs[0],*edges(road)])
    if north:
        _,x,y,z,span,width,h,yaw,pitch = slabs[1]
        top = z + h*cos(radians(pitch))/2
        rise = span*sin(radians(pitch))
        assert abs(top+rise/2-road['z'])<1e-6
        assert abs(top-rise/2-44.935)<.002
        assert width == road['w'] and 0 < pitch < 1.3
