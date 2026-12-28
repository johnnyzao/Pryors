"""Reopen the packed model, then import the standalone GLB into a clean scene and raycast the actual tops."""
import json,re,bpy
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
root=here.parent
src=root/'Assets/Environments/CollectorHouse'
plan=(root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsValuablesPlan.h').read_text()
items=[list(map(int,p)) for p in re.findall(r'\{(\d+), Centre\+FVector\(([-\d]+),([-\d]+),([-\d]+)\),[-\d.]+f,(\d+)\}',plan)]
assert len(items)==228
tables=json.loads((src/'tables.json').read_text())
kinds=set(row[0] for row in items)
checks=[]
for i in range(2):
    if i==0:
        bpy.ops.wm.open_mainfile(filepath=str(src/'CollectorHouse.blend'))
        imgs=[pic for pic in bpy.data.images if pic.type=='IMAGE' and pic.source=='FILE']
        assert len(imgs)>=30 and all(pic.packed_file for pic in imgs)
        print('PACKED',len(imgs))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(src/'CollectorHouse.glb'))
    spots=[]
    for o in bpy.data.objects:
        if o.type!='MESH':continue
        assert o.location.length<.0001 and o.data.uv_layers
        o.data.calc_loop_triangles()
        print('REOPEN',o.name,len(o.data.loop_triangles),list(o.dimensions))
        if 'Gallery' not in o.name:continue
        tree=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
        used=set()
        for kind,x,y,z,n in items+[[0,-440,-810,94,1]]:
            matches=[t[0] for t in tables if abs(x-t[1])<t[4]/2 and abs(y-t[2])<t[5]/2 and z==t[3]]
            assert len(matches)==1
            used.add(matches[0])
            hit,norm,face,dist=tree.ray_cast(Vector((-x*.01,y*.01,z*.01+.10)),Vector((0,0,-1)),.12)
            if hit is None or abs(hit.z*100-z)>.025 or norm.z<.99:spots.append([kind,x,y,z,str(hit)])
        assert len(used)==26
        checks.append([o.name,spots])
print('RAYCAST',checks)
assert len(checks)==4 and all(not row[1] for row in checks)
result=dict(real_contacts=len(checks)*(len(items)+1),surfaces=len(tables),loose=len(items),kinds=len(kinds),cash=sum(n for k,x,y,z,n in items if k==67),downstairs=sum(z<450 for k,x,y,z,n in items),upstairs=sum(z>450 for k,x,y,z,n in items))

print('COLLECTOR_REOPEN PASS',result)
