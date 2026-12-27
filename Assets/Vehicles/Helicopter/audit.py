from pathlib import Path
import bpy as b, math, json
from mathutils import Vector
B=Path(__file__).parent.resolve()
results={}
for file in ['Helicopter.blend','Helicopter.glb']:
    b.ops.wm.read_factory_settings(use_empty=True)
    if file.endswith('blend'):b.ops.wm.open_mainfile(filepath=str(B/file))
    else:b.ops.import_scene.gltf(filepath=str(B/file))
    b.context.view_layer.update()
    objs=[o for o in b.context.scene.objects if o.type=='MESH']
    assert all(o.data.uv_layers for o in objs)
    tri=sum(len(p.vertices)-2 for o in objs for p in o.data.polygons)
    assert 35000<=tri<=75000
    low=min((o.matrix_world@v.co).z for o in objs for v in o.data.vertices)
    assert abs(low)<1e-4,low
    hub=b.data.objects['MainRotor']
    tail=b.data.objects['TailRotor']
    assert (hub.matrix_world.translation-Vector((0,0,3.05))).length<.001
    assert (tail.matrix_world.translation-Vector((-683/120,.31,226/120))).length<.001
    angles=[]
    for o in hub.children:
        if not o.name.startswith('Airfoil'):continue
        vs=[o.matrix_world@v.co-hub.matrix_world.translation for v in o.data.vertices]
        if min(v.length for v in vs)<3:continue
        p=sum(vs,Vector())/len(vs)
        angles.append(math.degrees(math.atan2(p.y,p.x))%360)
    angles.sort()
    assert len(angles)==3,angles
    gaps=[(angles[(i+1)%3]-v)%360 for i,v in enumerate(angles)]
    assert all(abs(g-120)<.05 for g in gaps),gaps
    results[file]=dict(triangles=tri,meshes=len(objs),minimum_z=low,blade_gaps=gaps,materials=len(b.data.materials))
    print(results[file])
(B/'geometry.json').write_text(json.dumps(results,indent=2))
