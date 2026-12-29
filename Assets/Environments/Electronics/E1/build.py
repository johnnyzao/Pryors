import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
s=bpy.context.scene
def axis(x):
    a=abs(x)
    return x+math.copysign(min(3,max(0,a-3.75)*3/7.8),x)
def depth(y):
    return y-math.copysign(min(2.5,abs(y)*.25),y)
def offset(x,y):
    if abs(y)>10.55:return (0,-math.copysign(2.5,y))
    if abs(x)>10:return (math.copysign(3,x),0)
    if abs(y)>5:return (math.copysign(1.3,x),-math.copysign(1.25,y))
    return (math.copysign(1.3,x),0)
def center(o):
    return o.matrix_world @ (sum((Vector(p) for p in o.bound_box),Vector())/8)
for o in list(s.objects):
    x,y,z=center(o)
    if o.type=='CAMERA':continue
    if o.type=='LIGHT':
        if o.data.type!='SUN':
            o.location.x=axis(o.location.x)
            o.location.y=depth(o.location.y)
        continue
    if o.name.startswith('Residential entrance'):
        bpy.data.objects.remove(o,do_unlink=True)
        continue
    if o.name.startswith(('Storefront ','Upper floor ','Fascia ','Street ','Interior lights ','Residential services ','Services ')):
        upper=o.name.startswith(('Upper floor ','Residential services '))
        if upper:
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(o.data)
            drop=[f for f in bm.faces if 6.87<f.calc_center_median().z<12.24 and max(v.co.z for v in f.verts)-min(v.co.z for v in f.verts)<5]
            bmesh.ops.delete(bm,geom=drop,context='FACES')
            bm.to_mesh(o.data)
            bm.free()
            if not len(o.data.polygons):
                bpy.data.objects.remove(o,do_unlink=True)
                continue
        for v in o.data.vertices:
            p=o.matrix_world@v.co
            if upper:
                p.x=(p.x-.6)*30/25.2
                if p.z>12.23:p.z-=5.36
            elif o.name.startswith(('Services ','Street ')):
                p.x=(p.x-.6)*30/25.2
            else:p.x=axis(p.x)
            p.y=depth(p.y)
            v.co=o.matrix_world.inverted()@p
        o.data.update()
    elif o.name.startswith('Translated') or o.type=='FONT':
        o.location.y+=2.5
    else:
        dx,dy=offset(x,y)
        if o.name.startswith(('Wall10_','Wall11_','Wall12_','Wall9_','Win','Repairs','Technician','StaffClock','SecurityCamera','Invoices','RepairBench','ToolWall')) and abs(y)>8:
            dx,dy=0,-math.copysign(2.5,y)
        o.location+=Vector((dx,dy,0))
bpy.context.view_layer.update()
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100
s.cycles.samples=4
s.cycles.use_denoising=True
s.render.image_settings.file_format='PNG'
s.render.threads_mode='FIXED'
s.render.threads=3
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'E1.blend'))
import bpy,json,math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
s=bpy.context.scene
fixtures={}
products={}
bpy.ops.object.select_all(action='DESELECT')
for o in s.objects:
    if o.type!='MESH' or o.name.startswith(('Street ','Translated')):continue
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    b=[round(f(p[i] for p in pts),4) for f in (min,max) for i in range(3)]
    if o.get('goods'):
        products[o.name]=dict(bounds=b,display=o.get('display'),kind=o.get('goods'),front=o.get('front'),xyz=list(o.location))
    else:
        o.select_set(True)
        if not o.name.startswith(('Upper floor ','Storefront ','Residential ','Services ','Interior lights ','Fascia ')):
            fixtures[o.name]=b
(D/'fixtures.json').write_text(json.dumps(fixtures,indent=1))
(D/'merchandise.json').write_text(json.dumps(products,indent=1))
for key,b in fixtures.items():
    if b[2]<.1:print(key,b)
print('Product count',len(products))
