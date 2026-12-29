"""Export metric meshes from D2_Site.blend and its four reduced display FBXs."""
import bpy as b, json, gzip
from pathlib import Path
from collections import defaultdict
base=Path(__file__).parent
src=Path(b.data.filepath).parent
def export(obj,key):
    mesh=obj.data
    mesh.calc_loop_triangles()
    rows=defaultdict(list)
    for t in mesh.loop_triangles:
        mat=mesh.materials[t.material_index]
        slot=mat.name
        if key!='Shell':
            shader=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if mat.use_nodes else None
            rgba=shader.inputs['Base Color'].default_value if shader else mat.diffuse_color
            slot='RGB'+''.join('%02x'%round(max(0,min(i,1))*255) for i in rgba[:3])
        for li in t.loops:
            loop=mesh.loops[li]
            x,y,z=mesh.vertices[loop.vertex_index].co
            a,c,d=loop.normal
            u,v=mesh.uv_layers.active.data[li].uv if mesh.uv_layers.active else (0,0)
            rows[slot].extend(round(i,6) for i in (100*x,-100*y,100*z,a,-c,d,u,1-v))
    with gzip.GzipFile(str(base/(key+'.json.gz')),'wb',mtime=0) as f:f.write(json.dumps(rows,separators=(',',':')).encode())
    print(key,len(mesh.loop_triangles),list(rows),list(obj.dimensions))
export(b.data.objects['SM_D2'],'Shell')
for k in ('torch','aid','jack','workshop'):
    b.ops.wm.read_factory_settings(use_empty=True)
    b.ops.import_scene.fbx(filepath=str(src/('SM_D2_'+k+'.fbx')))
    o,=b.context.selected_objects
    b.ops.object.transform_apply(location=False,rotation=True,scale=True)
    export(o,k)
