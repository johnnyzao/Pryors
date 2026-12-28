"""Blender readback of independent FBX and GLB levels, including original support placement."""
import bpy
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / 'output/PurpleJewellerXL/Stock'
manifest = json.loads((HERE / 'fbx/geometry.json').read_text())
report = {}


def read(with_fbx, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if with_fbx:
        bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False, use_image_search=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    data = {}
    for ob in bpy.context.scene.objects:
        assert ob.type == 'MESH'
        ob.data.calc_loop_triangles()
        points = np.array([ob.matrix_world.to_3x3() @ vertex.co for vertex in ob.data.vertices]) * 100
        assert np.isfinite(points).all()
        assert len(ob.data.uv_layers) and len(ob.material_slots) == 1
        if with_fbx:
            assert ob.location.length < .00001
            points[:, 1] *= -1
        data[ob.name] = (points, len(ob.data.loop_triangles))
    return data


def matches(data, key):
    points, count = data
    source = manifest[key]
    assert count == source['tris'], (key, count, source)
    for check, corner in (('lo', points.min(0)), ('hi', points.max(0))):
        assert np.allclose(corner, source[check], atol=.002), (key, corner, source)
    assert count <= 600, (key, count)


for level in range(3):
    previous = read(False, HERE.parent / f'Goods/SM_PJ_LOD{level}.glb')
    current = read(False, HERE / f'SM_PJStock_LOD{level}.glb')
    checks = {}
    assert len(current) == 5
    for name in ('SteelWatch','PearlNecklace','Ring','RingStand','GoldBar'):
        key = f'SM_PJ_{name}_L{level}'
        source = current[f'SM_PJStock_{name}_LOD{level}']
        matches(source, key)
        reimport = read(True, HERE / f'fbx/{key}.fbx')
        assert len(reimport) == 1
        matches(next(iter(reimport.values())), key)
        if name == 'RingStand':
            continue
        support = {'SteelWatch':'WatchStand','PearlNecklace':'NecklaceStand','Ring':'RingStand'}.get(name)
        points = source[0]
        if support:
            stand = (current[f'SM_PJStock_{support}_LOD{level}'][0] if support == 'RingStand'
                     else previous[f'SM_PJ_{support}_LOD{level}'][0])
            assert .5 < points[:,2].min() < stand[:,2].max()
            assert np.all(points.min(0) < stand.max(0)) and np.all(points.max(0) > stand.min(0))
            points = np.vstack([points, stand])
        low, high = points.min(0), points.max(0)
        assert np.all(low >= [-14.001,-11.501,-.001]) and abs(low[2]) < .001, (name, low)
        assert np.all(high <= [14.001,11.501,30.001]), (name, high)
        checks[name] = dict(lo=low.round(3).tolist(), hi=high.round(3).tolist())
    report[level] = checks

(OUT/'Readback.json').write_text(json.dumps(report,indent=2))
print('STOCK_READBACK PASS 15 FBX, 3 GLB, 3 Goods GLB', report[0])
