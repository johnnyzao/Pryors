import bpy as b, bmesh, sys, json
from pathlib import Path
from mathutils import Vector
B=Path(__file__).parent.resolve()
counts={}
for o in b.context.scene.objects:
    if o.type!='MESH':continue
    mesh=o.data
    mesh.calc_loop_triangles()
    uv=mesh.uv_layers.active.data
    bad=0
    for tri in mesh.loop_triangles:
        a,c,d=[uv[i].uv for i in tri.loops]
        bad+=abs((c-a).cross(d-a))<1e-12
    if bad:counts[o.name]=bad
print('Singular UV',counts)
(B/'uv.json').write_text(json.dumps(counts,indent=2))

