"""Run in Blender with the packed A1.blend. Local Unreal +X faces the street."""
import bpy, json, gzip
from pathlib import Path
from collections import defaultdict
dst=Path(__file__).resolve().parent
parts=defaultdict(lambda:defaultdict(list))
dg=bpy.context.evaluated_depsgraph_get()
for obj in bpy.context.scene.objects:
    if obj.type!='MESH' or obj.name.startswith('StudyGround'):
        continue
    ev=obj.evaluated_get(dg)
    mesh=ev.to_mesh()
    mesh.calc_loop_triangles()
    uv=mesh.uv_layers.active
    norm=ev.matrix_world.to_3x3().inverted().transposed()
    for tri in mesh.loop_triangles:
        name=mesh.materials[tri.material_index].name.split('.')[0]
        part='Ramp' if obj.name=='Approach' else 'Hall'
        buf=parts[part][name]
        for j in tri.loops:
            loop=mesh.loops[j]
            x,y,z=ev.matrix_world@mesh.vertices[loop.vertex_index].co
            nx,ny,nz=(norm@mesh.corner_normals[j].vector).normalized()
            u,v=uv.data[j].uv if uv else (x,z)
            buf.append([round(k,5) for k in (-100*y,-100*x,100*z,u,1-v,-ny,-nx,nz)])
    ev.to_mesh_clear()
print({p:{k:len(v)//3 for k,v in m.items()} for p,m in parts.items()})
assert len(parts['Hall']['Oil'])>0 and 'Ramp' in parts
with gzip.open(dst/'geometry.json.gz','wt') as f:
    json.dump(parts,f,separators=(',',':'))
