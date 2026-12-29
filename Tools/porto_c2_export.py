"""Extract C2 as grouped Unreal triangles in local metres. Run in Blender."""
import bpy, gzip, json
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
src=root/'output/porto-C2-life'
dest=root/'Assets/Environments/PortoC2'
bpy.ops.wm.open_mainfile(filepath=str(src/'C2_Fitted.blend'))
scene=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
groups=defaultdict(lambda:defaultdict(list))
palette={}
for obj in scene.objects:
    if obj.type!='MESH':continue
    name=obj.name.split('.')[0]
    part='Structure' if name in {'Foundation','Floor','Wall','Ceiling','Gable','Glazing','Capital','Mullion','Sill','Roof','Lintel','Counter','PlasticChair','PlasticTable','MarketBay','MarketCooler','Service cabinet','Approach','Side apron','Apron','Rear terrace','Rear retaining face','Side retaining face','Rear parapet','Side parapet','Side grade','Dado','Lining','Beam','Portal','Suspended shelf'} else 'Fittings'
    ev=obj.evaluated_get(graph)
    mesh=ev.to_mesh()
    mesh.calc_loop_triangles()
    uv=mesh.uv_layers.active
    for face in mesh.loop_triangles:
        mat=mesh.materials[face.material_index]
        if mat.name not in palette:
            p=mat.node_tree.nodes.get('Principled BSDF')
            palette[mat.name]=[list(p.inputs['Base Color'].default_value)[:3],p.inputs['Roughness'].default_value,p.inputs['Metallic'].default_value]
        # Map coordinates keep XY. Reverse winding for Unreal and invert texture V.
        for i in reversed(face.loops):
            v=ev.matrix_world@mesh.vertices[mesh.loops[i].vertex_index].co
            u,t=uv.data[i].uv if uv else (0.,0.)
            groups[part][mat.name].append([round(q,6) for q in (*v,u,1-t)])
    ev.to_mesh_clear()
with gzip.open(dest/'geometry.json.gz','wt',compresslevel=5) as f:
    json.dump(dict(groups=groups,palette=palette),f,separators=(',',':'))
print({k:(sum(map(len,g.values()))//3,list(g)) for k,g in groups.items()})
