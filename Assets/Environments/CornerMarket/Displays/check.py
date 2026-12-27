"""Audit the 19 source meshes and their UE placement envelope in centimetres."""
import json
from pathlib import Path
import struct
import numpy as np

HERE=Path(__file__).resolve().parent
pieces=json.loads((HERE/'manifest.json').read_text())['pieces']
assert len(pieces)==19
assert len(list(HERE.glob('SM_Market*.fbx')))==57


def unpack(lod):
    b=(HERE/f'MarketDisplays_LOD{lod}.glb').read_bytes()
    length=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+length])
    def data(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        cols={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        offset=28+length+view.get('byteOffset',0)+a.get('byteOffset',0)
        dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(b,dtype=dt,offset=offset,count=cols*a['count']).reshape(-1,cols)
    assert [m['name'] for m in doc['materials']]==['CornerStock']
    assert len(doc['meshes'])==19
    for m in doc['meshes']:
        name=m['name'].removesuffix(f'_LOD{lod}')
        assert len(m['primitives'])==1
        q=m['primitives'][0]
        attrs=q['attributes']
        v=data(attrs['POSITION']).astype('f8')
        uv=data(attrs['TEXCOORD_0'])
        n=data(attrs['NORMAL'])
        t=data(attrs['TANGENT'])
        idx=data(q['indices']).reshape(-1,3)
        assert np.isfinite(t).all() and (uv>=0).all() and (uv<=1).all(),(name,'UV')
        assert len(idx)==pieces[name]['triangles'][lod],(name,lod,'count')
        p=v[idx]
        g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        assert (np.linalg.norm(g,axis=1)>1.e-9).all(),(name,lod,'area')
        facing=np.sum(g*n[idx].sum(axis=1),axis=1)
        assert (facing>0).all(),(name,lod,'winding',p[facing<=0][:1])
        a,c=uv[idx[:,1]]-uv[idx[:,0]],uv[idx[:,2]]-uv[idx[:,0]]
        assert (np.abs(a[:,0]*c[:,1]-a[:,1]*c[:,0])>1.e-10).all(),(name,lod,'UV area')
        cm=v[:,[0,2,1]]*100
        assert abs(cm[:,2].min())<.01,(name,lod,'floor')
        assert np.max(np.abs(cm[:,:2].max(axis=0)+cm[:,:2].min(axis=0)))<.02,(name,lod,'pivot')
        assert np.allclose(np.ptp(cm,axis=0),pieces[name]['size_cm'],atol=.01),(name,lod,'size')
        yield name,cm[idx]


for l in range(3):
    all_meshes=dict(unpack(l))
    for name,piece in pieces.items():
        slots=np.array(piece['slots_cm'])
        if not len(slots):
            assert not piece['boxes']
            continue
        tx=all_meshes[name]
        # Check the horizontal footprint of every possible product at each slot.
        size=np.maximum.reduce([p['size_cm'] for p in pieces.values() if not p['boxes']])
        envelope=size[:2]/2
        minimum,maximum=tx.min(axis=1),tx.max(axis=1)
        for x,y,z in slots:
            low=np.array([x-envelope[0],y-envelope[1],z+.02])
            high=np.array([x+envelope[0],y+envelope[1],z+size[2]-.02])
            overlap=np.logical_and((maximum>low).all(axis=1),(minimum<high).all(axis=1))
            assert not overlap.any(),(name,l,(x,y,z),'obstruction',tx[overlap][:1])
            support=(np.abs(minimum[:,2]-z)<.01)&(np.abs(maximum[:,2]-z)<.01)
            on_board=(minimum[:,0]<x)&(maximum[:,0]>x)&(minimum[:,1]<=y)&(maximum[:,1]>=y)
            assert (support&on_board).any(),(name,l,(x,y,z),'missing board')
            offsets=np.abs(slots-np.array([x,y,z]))
            assert ((offsets<size).all(axis=1)).sum()==1,(name,l,'overlapping goods')
        print('PASS',name,l,len(slots),'slots, footprint and clearance')
print('PASS 19 meshes at 3 levels')
