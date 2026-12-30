"""Reopen the packed source and each FBX. Supply the actual triangles for the walk test."""
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent/'Pryors.uproject').is_file())
OUT = ROOT / 'output/porto-stationhall-team29/expanded'
OUT.mkdir(exist_ok=True, parents=True)
INFO = json.loads((HERE/'hall.json').read_bytes())
LIGHTS = json.loads((HERE/'lights.json').read_bytes())


def points(obj):
    m = obj.data
    xyz = np.empty(3*len(m.vertices),dtype='f')
    m.vertices.foreach_get('co',xyz)
    transform = np.array(obj.matrix_world)
    return (xyz.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]) * [1,-1,1]


def triangles(obj):
    m = obj.data
    m.calc_loop_triangles()
    index = np.empty(3*len(m.loop_triangles),dtype='i')
    m.loop_triangles.foreach_get('vertices',index)
    uv = np.empty(len(m.loops)*2,dtype='f')
    assert len(m.uv_layers)==1
    m.uv_layers[0].data.foreach_get('uv',uv)
    assert np.isfinite(uv).all()
    return points(obj)[index.reshape(-1,3)]


def bounds(obj):
    verts = points(obj)
    return np.array([verts.min(axis=0), verts.max(axis=0)])


bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Assets/Environments/SaoBento/SaoBento.blend'))
original, = bpy.context.scene.objects
before = bounds(original)
def high_faces(obj):
    p = points(obj)
    return {(f.material_index, tuple(map(tuple,p[list(f.vertices)].round(4))))
            for f in obj.data.polygons if min(p[v,2] for v in f.vertices)>4.06 and min(p[v,1] for v in f.vertices)>5.6}
reference = high_faces(original)
bpy.ops.wm.open_mainfile(filepath=str(HERE/'SaoBentoHall.blend'))
packed, = bpy.context.scene.objects
missing = reference - high_faces(packed)
assert not missing, list(missing)[:3]
print('Retained upper faces',len(reference))
before[0,1] -= 15.82
assert np.allclose(before,bounds(packed),atol=.0002), (before,bounds(packed))
assert all(im.packed_file for im in bpy.data.images)
assert len(bpy.data.images) == 42
assert len(triangles(packed)) == INFO['triangles'][0]
print('PACKED', len(bpy.data.images), 'BOUNDS', before.tolist())
for lod,count in enumerate(INFO['triangles']):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(HERE/f'SM_SaoBentoHall_L{lod}.fbx'))
    obj, = bpy.context.scene.objects
    assert np.allclose(before,bounds(obj),atol=.0002), (lod,bounds(obj))
    data = triangles(obj)
    assert len(data)==count and np.isfinite(data).all()
    assert [s.name for s in obj.data.materials]==list(INFO['materials'])
    assert set(p.material_index for p in obj.data.polygons)==set(range(len(INFO['materials'])))
    tree = BVHTree.FromPolygons(data.reshape(-1,3).tolist(),
                                np.arange(data.size//3).reshape(-1,3).tolist(),all_triangles=True)
    for pt in LIGHTS:
        hit = tree.ray_cast(pt,(0,0,1),.3)
        assert hit[0] and abs(hit[3]-.14)<.001, (lod,pt,hit)
        assert tree.find_nearest(pt)[3] > .125
    for x in (-7.6,0,7.6):
        assert not tree.ray_cast((x,7.45,1.3),(0,-1,0),3)[0]
    for s in (-1,1):
        assert not tree.ray_cast((s*18.15,-1.27,1.3),(-s,0,0),3)[0]
        assert not tree.ray_cast((s*18.15,-17.09,1.3),(-s,0,0),3)[0]
        for i in (-1,0,1):
            # The wing cornice cannot drop over the windows below it.
            loc = (13.4*s+i*1.93+.18,9.,5.2)
            hit = tree.ray_cast(loc,(0,-1,0),2)
            assert hit[0] and 7.635<hit[0].y<7.755,(lod,loc,hit)
    np.save(OUT/f'triangles{lod}.npy',data)
    print('FBX',lod,len(data),'triangles',len(obj.data.materials),'slots')
