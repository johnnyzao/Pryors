"""Extract the approved packed Blender assembly, preserving UVs and separating dressing."""
import bpy as b, json, gzip, math
from pathlib import Path
P=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(P/'N1.blend'))
groups={}
lights=[]
for o in b.context.scene.objects:
    if o.type=='LIGHT' and o.data.type=='AREA':
        lights.append(list(o.location))
    if o.type!='MESH' or o.name.startswith('Survey_'):
        continue
    mesh=o.data
    uv=mesh.uv_layers.active.data
    key=o.name.split('.')[0]
    corners=[o.matrix_world@v.co for v in mesh.vertices]
    low=min(p.z for p in corners)
    high=max(p.z for p in corners)
    solid=key in ('Approach','Slab','Cap','Return','RetainingSide','RetainingRear','FrontPlinth','Counter','Table','Sofa','wall') or (high>.1 and low<2.1 and key not in ('Bottle','Sill')) or high>6.8
    for t in mesh.loop_triangles:
        mat=mesh.materials[t.material_index].name
        layer='Structure' if solid else 'Fittings'
        batch=groups.setdefault(layer,{}).setdefault(mat,[])
        for i in t.loops:
            p=corners[mesh.loops[i].vertex_index]
            u,v=uv[i].uv
            batch.append([round(n,6) for n in (p.x,-p.y,p.z,u,1-v)])
assert len(groups)==2
for k,g in groups.items():
    print('N1',k,{m:len(v)//3 for m,v in g.items()})
with gzip.open(P/'geometry.json.gz','wt',encoding='utf8') as f:
    json.dump(dict(groups=groups,lights=lights),f,separators=(',',':'))
