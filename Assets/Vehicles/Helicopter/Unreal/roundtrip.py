"""Reopen the exported FBXs and validate the on-disk geometry before import."""
from pathlib import Path
import os
import json
import bpy

work = Path(os.environ['PRYORS_FLIGHT_OUTPUT'])
source = json.loads((work/'manifest.json').read_text())
result = {}
for name, part in source['parts'].items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(work/(name+'.fbx')), use_image_search=False, use_anim=False)
    objects = list(bpy.context.scene.objects)
    assert len(objects)==1
    o = objects[0]
    mesh = o.data
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles)==part['triangles']
    assert set(mat.name for mat in mesh.materials)==set(part['materials'])
    uv = mesh.uv_layers.active.data
    singular = 0
    for tri in mesh.loop_triangles:
        assert tri.area>1e-10
        a,b,c = (uv[loop].uv for loop in tri.loops)
        if abs((b-a).cross(c-a)) < 1e-11:
            singular += 1
    coords = [(v.x*100,-v.y*100,v.z*100) for v in (o.matrix_world@vertex.co for vertex in mesh.vertices)]
    for actual, expected in ((map(min,zip(*coords)),part['minimum']), (map(max,zip(*coords)),part['maximum'])):
        assert all(abs(n-t)<.03 for n,t in zip(actual,expected)),name
    result[name] = dict(triangles=len(mesh.loop_triangles), uv_singular=singular, materials=len(mesh.materials))
    print(name,result[name])
(work/'fbx_verified.json').write_text(json.dumps(result,indent=2))
assert all(d['uv_singular']==0 for d in result.values())

