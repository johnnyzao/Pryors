"""Run in Blender with the D1 source open. Coordinates in Unreal centimetres."""
import bpy, gzip, json
from pathlib import Path
from mathutils import Matrix
root=Path(__file__).resolve().parents[1]
folder=root/'Assets/Environments/PortoD1'
rows={}
done=set()
for obj in list(bpy.context.scene.objects):
    key=obj.name.split('.')[0]
    stock=key.startswith('Stock_')
    if not stock and key in ('EquipmentSign','Counter','ShopShelf','Locker','LargeLocker','WoodCrate','CashRegister'): continue
    name=key[6:] if stock else 'Hall'
    if stock:
        if name in done: continue
        done.add(name)
        obj.modifiers.new('Display','DECIMATE').ratio=min(1.,1050/max(1,len(obj.data.polygons)))
    geo=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    geo.calc_loop_triangles()
    m=Matrix.Identity(4) if stock else obj.matrix_world
    n=m.to_3x3().inverted().transposed()
    uv=geo.uv_layers.active
    for tri in geo.loop_triangles:
        mat=geo.materials[tri.material_index].name.split('.')[0]
        stream=rows.setdefault(name,{}).setdefault(mat,[])
        for i in tri.loops:
            p=m@geo.vertices[geo.loops[i].vertex_index].co
            norm=(n@geo.corner_normals[i].vector).normalized()
            u,v=uv.data[i].uv if uv else (0,0)
            stream.append([round(q,5) for q in (p.x*100,-p.y*100,p.z*100,norm.x,-norm.y,norm.z,u,1-v)])
for k,slots in rows.items():print(k,sum(map(len,slots.values()))//3,list(slots))
assert len(rows)==14
with gzip.open(folder/'Geometry.json.gz','wt') as f:json.dump(rows,f,separators=(',',':'))
