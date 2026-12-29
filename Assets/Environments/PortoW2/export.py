"""Blender background export of the graded shell with Unreal coordinates in cm."""
from pathlib import Path
import bpy, gzip, json
from collections import defaultdict
folder=Path(__file__).resolve().parent
bpy.ops.import_scene.fbx(filepath=str(folder/'SM_W2_Shell.fbx'))
obj,=[o for o in bpy.context.selected_objects if o.type=='MESH']
mesh=obj.data
mesh.calc_loop_triangles()
streams=defaultdict(list)
for tri in mesh.loop_triangles:
    key=mesh.materials[tri.material_index].name
    for i in tri.loops:
        p=obj.matrix_world@mesh.vertices[mesh.loops[i].vertex_index].co
        u,v=mesh.uv_layers.active.data[i].uv
        streams[key].append([round(q,5) for q in (-100*p.x,100*p.y,100*p.z,u,1-v)])
assert len(streams)==8
assert all(len(stream)%3==0 for stream in streams.values())
(folder/'geometry.json.gz').write_bytes(gzip.compress(json.dumps(streams,separators=(',',':')).encode(),mtime=0))
print('W2 export', {k:len(v)//3 for k,v in streams.items()})
