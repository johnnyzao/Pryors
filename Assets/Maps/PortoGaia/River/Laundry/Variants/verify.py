"""Check static assets independently from the game import."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parent
models=json.loads((root/'kit.json').read_text())
normals=json.loads((root/'normals.json').read_text())
assert set(models)==set(normals)=={'Laundry'+name for name in ('Denim','Bath','Pegs','Linen','Sparse','Briefs')}
for name,items in models.items():
    rail=name in ('LaundryDenim','LaundryBath')
    xyz=np.array([p for p,u in items])
    uv=np.array([u for p,u in items])
    n=np.array(normals[name])
    assert len(items)<900
    assert xyz.shape==n.shape and np.allclose(np.linalg.norm(n,axis=2),1,atol=.00001)
    assert uv.min()>0 and uv.max()<1
    assert np.min(np.abs(np.linalg.det(uv[:,1:]-uv[:,:1])))>1e-8
    a,b=(xyz[:,1:]-xyz[:,:1]).transpose(1,0,2)
    cross=np.cross(b,a)
    assert np.min(np.linalg.norm(cross,axis=1))>1e-8
    assert np.all((cross*n.mean(axis=1)).sum(axis=1)>0)
    low=xyz.min(axis=(0,1))
    high=xyz.max(axis=(0,1))
    print(name,len(items),low,high)
    assert np.all(low>=[-1.331,.7699 if rail else -.0305,-.24 if rail else -.8])
    assert np.all(high<=[1.331,1.26 if rail else .74,1.17 if rail else .38])
    for sign in (-1,1):
        assert np.min(np.linalg.norm(xyz[:,:,:2]-[1.30*sign,.8004 if rail else 0],axis=2))<.05
    # Every triangle must fit one atlas region inside its 12-pixel safety margin.
    regions=[(i%3*672,i//3*672,672,672) for i in range(6)]+[(i*408,1344,408,384) for i in range(5)]
    pixel=uv*2048
    valid=np.zeros(len(items),dtype=bool)
    for x,y,w,h in regions:
        valid|=((pixel>=[x+11.99,y+11.99])&(pixel<=[x+w-11.99,y+h-11.99])).all(axis=(1,2))
    assert valid.all()
atlas=root.parent/'Models'
for f in ['DX','BaseColor','Normal','ORM']:
    assert Image.open(atlas/(f+'.png')).size==(2048,2048)
normal,dx=[np.asarray(Image.open(atlas/(x+'.png'))) for x in ('Normal','DX')]
assert np.all(dx[:,:,1]==255-normal[:,:,1]) and np.all(dx[:,:,::2]==normal[:,:,::2])
print('All checks passed',sum(map(len,models.values())))
