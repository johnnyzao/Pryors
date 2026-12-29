"""Export the packed M1 model in site metres, keeping the source intact."""
import bpy as b, csv, json, math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
boxes=[]
def block(x,y,z,w,d,h,roll=0,pitch=0):
    boxes.append([x,y,z,w,d,h,roll,pitch])
for obj in list(b.context.scene.objects):
    if obj.data.uv_layers:obj.data.uv_layers[0].name='UVMap'
    key=obj.name.split('.')[0]
    if key in ['Ground','Gallery','Footing','Wall','Portal','Roof','Tread','Lintel','Guard','String']:
        x,y,z=obj.location
        w,d,h=obj.dimensions
        if key=='Guard' and d<.2:z,h=4.17,1.1
        if key=='String':z,h=z+.48,h+.96
        block(x,-y,z,w,d,h)
    if key=='Pitch':
        block(obj.location.x,-obj.location.y,obj.location.z,37,9.31,.15,math.degrees(obj.rotation_euler.x))
    for slot in obj.material_slots:
        m=slot.material
        if not m:continue
        family=m.name.split('.')[0]
        if (D.parent/'Homes'/'pieces'/key/'prop.json').exists():
            family=json.loads((D.parent/'Homes'/'pieces'/key/'prop.json').read_bytes())['family']
        slot.material=b.data.materials.get('M1_'+family) or b.data.materials.new('M1_'+family)
for sign in [-1,1]:
    for x in [-10,10]:block(x,sign*8.875,3.52,17,.25,7)
    block(0,sign*8.875,5.32,3,.25,3.4)
    angle=math.atan(.02/.25)
    block(0,sign*(8.875-.05*math.sin(angle)),.01-.05*math.cos(angle),3,math.hypot(.25,.02),.1,sign*math.degrees(angle))
for n,x,y,w,d,z,h in csv.reader((D/'bounds.csv').open()):
    x,y,w,d,z,h=map(float,(x,y,w,d,z,h))
    if n=='HomePendant':continue
    block(x+w/2-18.5,y+d/2-9,z+.02+h/2,w,d,h)
(D/'collision.json').write_text(json.dumps(boxes,indent=1))
b.ops.object.select_all(action='SELECT')
b.context.view_layer.objects.active=next(iter(b.context.scene.objects))
b.ops.object.join()
obj=b.context.object
b.ops.object.transform_apply(location=True,rotation=True,scale=True)
obj.name='SM_M1'
# Clip the outer roof lip at the legal site plane and repair collapsed UV faces.
import bmesh
bm=bmesh.new()
bm.from_mesh(obj.data)
for v in bm.verts:
    v.co.y=max(-9,min(9,v.co.y))
bmesh.ops.triangulate(bm,faces=list(bm.faces))
bm.normal_update()
uv=bm.loops.layers.uv.active
repaired=0
for f in bm.faces:
    a,b0,c=[l[uv].uv.copy() for l in f.loops]
    if abs((b0-a).cross(c-a))>1e-10:continue
    axis=max(range(3),key=lambda j:abs(f.normal[j]))
    for l in f.loops:
        l[uv].uv=tuple(l.vert.co[j] for j in range(3) if j!=axis)
    repaired+=1
print('M1 UV faces repaired',repaired)
bm.to_mesh(obj.data)
bm.free()
obj.data.update()
print('M1 materials', [m.name for m in obj.data.materials],len(boxes))
b.ops.export_scene.fbx(filepath=str(D/'SM_M1.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',bake_anim=False,path_mode='STRIP')

