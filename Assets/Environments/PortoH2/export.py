"""Run in Blender on the furnished H2 source. Keep model XY. Reverse winding for Unreal."""
import bpy, json, gzip, collections
from pathlib import Path
out=Path(__file__).resolve().parent
scene=Path(bpy.data.filepath).parent
rows=collections.defaultdict(list)
live={'DrawerChest','Wardrobe','SmallSafe'}
bounds=json.loads((scene/'bounds.json').read_text())
walls=json.loads((scene/'clearance.json').read_text())['rectangles_cm']
boxes=[]
for name,(a,b,c,d) in walls.items():
    if name in live:continue
    if name in bounds:
        parent=bpy.data.objects[name]
        h=max((o.matrix_world@v.co).z*100 for o in parent.children_recursive if o.type=='MESH' for v in o.data.vertices)
    else:h=300
    boxes.append([a,b,0,c,d,round(h,2)])
for s in [-1,1]:
    boxes.append([-150,640*s-10,260,150,640*s+10,300])
    for t in [-1,1]:boxes.append([170*t-10,360*s-150,260,170*t+10,360*s+150,300])
boxes.extend([[-800,-630,-22,800,630,0],[-800,-650,300,800,650,314]])
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.name.startswith('Study ground'):continue
    root=o
    while root.parent:root=root.parent
    if root.name in live:continue
    m=o.data
    m.calc_loop_triangles()
    uv=m.uv_layers.active.data
    world=o.matrix_world
    xyz=[world@v.co for v in m.vertices]
    normal=world.to_3x3().inverted().transposed()
    level=0 if root!=o and o.dimensions.length<1 else 1 if root!=o or o.name.startswith(('Louvre','Skirting','Baseboard','Oak')) else 2
    for tri in m.loop_triangles:
        key=m.materials[tri.material_index].name.split('.')[0]
        row=rows[key]
        n=(normal@tri.normal).normalized()
        if not n.length:continue
        row.append(level)
        for i in reversed(tri.loops):
            x,y,z=xyz[m.loops[i].vertex_index]
            u,v=uv[i].uv
            row.extend(round(t,5) for t in (100*x,100*y,100*z,*n,u,1-v))
print('H2',list(rows),len(boxes),sum(len(r)//25 for r in rows.values()))
(out/'boxes.json').write_text(json.dumps(boxes,indent=1))
with gzip.open(out/'geometry.json.gz','wt') as f:json.dump(rows,f,separators=(',',':'))
