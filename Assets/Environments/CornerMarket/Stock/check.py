"""Static fixture checks for the combined shop mesh. Run from the project with Python and NumPy."""
import json
import struct
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
info=json.loads((HERE/'manifest.json').read_text())
boxes=np.array(info['boxes'])
loot=np.array([[-400,-385,180,65],[-200,-385,180,65],[-542,-100,90,110],[543,-300,80,90],[400,100,110,270]])
for i,row in enumerate(boxes):
    collision=np.abs(loot[:,:2]-row[:2])-(row[3:5]+loot[:,2:])/2
    assert (np.amax(collision,axis=1)>0).all(),(i,collision)
    assert row[2]-row[5]/2>=4
    if row[1]<380 and row[1]>-300:
        assert abs(row[0])-row[3]/2>90
    for other in boxes[:i]:
        assert np.any(np.abs(row[:3]-other[:3])>=(row[3:]+other[3:])/2)
print('All',len(boxes),'simple collisions preserve the interactive fixture envelopes and the main aisle.')

cost=[]
for lod in range(3):
    binary=(HERE/f'SM_CornerStock_LOD{lod}.glb').read_bytes()
    length=struct.unpack_from('<I',binary,12)[0]
    doc=json.loads(binary[20:20+length])
    def read(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        n={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        offset=28+length+view.get('byteOffset',0)+a.get('byteOffset',0)
        dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(binary,dtype=dt,offset=offset,count=n*a['count']).reshape(-1,n)
    assert len(doc['meshes'])==1
    assert len(doc['meshes'][0]['primitives'])==1
    primitive=doc['meshes'][0]['primitives'][0]
    attrs=primitive['attributes']
    v=read(attrs['POSITION']).astype('f8')
    uv=read(attrs['TEXCOORD_0'])
    n=read(attrs['NORMAL'])
    tangent=read(attrs['TANGENT'])
    indices=read(primitive['indices']).reshape(-1,3)
    assert (uv>=0).all() and (uv<=1).all()
    assert np.isfinite(tangent).all()
    vertices=v[indices]
    texcoords=uv[indices]
    cross=np.cross(vertices[:,1]-vertices[:,0],vertices[:,2]-vertices[:,0])
    assert np.all(np.linalg.norm(cross,axis=1)>2e-8)
    facing=np.sum(cross*n[indices].sum(axis=1),axis=1)
    assert np.min(facing)>0,vertices[facing<=0][:4]
    e=texcoords[:,1]-texcoords[:,0]
    f=texcoords[:,2]-texcoords[:,0]
    assert np.min(np.abs(e[:,0]*f[:,1]-f[:,0]*e[:,1]))>2e-9
    # In this market the Blender Y axis points toward the back room.
    cm=100*v[:,[0,2,1]]
    print('LOD',lod,len(indices),'triangles. UE bounds',cm.min(axis=0).round(2),cm.max(axis=0).round(2))
    assert np.isclose(cm[:,2].min(),4,atol=.01)
    assert np.logical_or(cm[:,1]<430, np.logical_and(cm[:,0]<-170,cm[:,0]>=-460)).all()
    assert len(indices)==info['levels'][lod]['triangles']
    # Uniqueness of emitted triangles, with normals preserved to ignore opposed faces at contacts.
    seen=set()
    doubles=[]
    for tri in np.rint(vertices*100000).astype('i8'):
        start=np.lexsort((tri[:,2],tri[:,1],tri[:,0]))[0]
        key=tri[start:].tobytes()+tri[:start].tobytes()
        if key in seen:
            doubles.append(tri)
        seen.add(key)
    assert not doubles,doubles[:3]
    cost.append(len(indices))
assert cost[1]<cost[0]*.6 and cost[2]<cost[0]*.35,cost
print('PASS',cost)
