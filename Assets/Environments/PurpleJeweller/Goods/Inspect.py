"""Reopen the packed source for still comparisons and contact checks."""
from pathlib import Path
import bpy
import sys
from mathutils import Vector

D=Path(__file__).resolve().parent
sc=bpy.context.scene
out=D.parents[3]/'output/PurpleJeweller/Goods'
stage=sys.argv[-1] if '--' in sys.argv else 'Final'
out=out/stage
out.mkdir(exist_ok=True)
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
world=bpy.data.worlds.new('Studio')
sc.world=world
world.use_nodes=True
sky=world.node_tree.nodes.get('Background')
sky.inputs['Color'].default_value=(.35,.35,.37,1)
sky.inputs['Strength'].default_value=.65
camera=bpy.data.cameras.new('QA')
cam=bpy.data.objects.new('QA',camera)
sc.collection.objects.link(cam)
sc.camera=cam
camera.type='ORTHO'
camera.clip_start=.001
camera.clip_end=30.
def light(pos,power,size):
    data=bpy.data.lights.new('Softbox','AREA')
    o=bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(o)
    o.location=pos
    o.rotation_euler=(Vector((0,0,.1))-o.location).to_track_quat('-Z','Y').to_euler()
    data.energy=power
    data.shape='DISK'
    data.size=size
    return o
key=light((-.56,-.56,.84),14,.6)
fill=light((.5,-.4,.51),6,.46)
rim=light((.15,.42,.66),12,.48)
def view(name,look=(0,0,.13),eye=(0,-1,.29),width=.87,w=1500,h=690):
    cam.location=Vector(look)+Vector(eye)
    cam.rotation_euler=(Vector(look)-cam.location).to_track_quat('-Z','Y').to_euler()
    camera.ortho_scale=width
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

for ob in list(sc.objects):
    if ob.type!='MESH': continue
    ob.hide_render=True
    if not ob.name.endswith('_LOD0'): continue
    kind=ob.name[6:-5].replace('Stand','')
    if kind in ('Watch','Necklace','Diamonds'):
        ob.location=({'Watch':-.27,'Necklace':-.01,'Diamonds':.255}[kind],0,0)
        ob.hide_render=False
    elif kind=='LeftTray':
        ob.location=(1.95,-.43,-.6825)
        for v in ob.data.vertices:
            if abs(v.co.x+1.53)>.078 or abs(v.co.y-.43)>.11 or v.co.z < .682:
                v.co.x-=6.
        ob.hide_render=False
# Use a clean copy of the loose ring box for inspection by separating its vertices above the tray.
for ob in list(sc.objects):
    if ob.type=='MESH' and ob.name=='SM_PJ_LeftTray_LOD0':
        import bmesh
        mesh=bmesh.new()
        mesh.from_mesh(ob.data)
        bmesh.ops.delete(mesh,geom=[v for v in mesh.verts if v.co.x < -3],context='VERTS')
        mesh.to_mesh(ob.data)
        mesh.free()
        ob.location=(1.95,-.43,-.6825)
bpy.ops.mesh.primitive_plane_add(size=100)
ground=bpy.context.object
neutral=bpy.data.materials.new('Neutral')
neutral.diffuse_color=(.42,.4,.39,1)
ground.data.materials.append(neutral)
ground.location.z=-.00015
sc.view_layers[0].material_override=neutral
view('Clay',(.04,0,.134),width=.94,w=1250,h=535)
sc.view_layers[0].material_override=None
view('Front',(.04,0,.134),width=.94,w=1880,h=836)
view('Player',(.04,0,.11),eye=(-.3,-1,.58),width=2.15,w=1075,h=300)
view('Rear',(.04,0,.13),eye=(.2,1,.34),width=.97,w=1060,h=490)
view('Watch',(-.27,-.036,.11),eye=(.35,-1,.4),width=.192,w=800,h=670)
view('Pendant',(-.01,-.072,.106),eye=(.15,-1,.17),width=.132,w=800,h=650)
view('Gems',(.255,0,.048),eye=(.48,-1,.96),width=.25,w=800,h=650)
view('Ring',(.42,.01,.05),eye=(-.45,-1,.64),width=.18,w=720,h=610)
for ob in list(sc.objects):
    if ob.type=='MESH' and ob!=ground:
        ob.hide_render=not ob.name.endswith('Stand_LOD0')
view('Empty',(0,0,.12),eye=(-.1,-1,.52),width=.84,w=1260,h=612)
for ob in list(sc.objects):
    if ob.type=='MESH' and ob!=ground:
        ob.hide_render=not ob.name.startswith('SM_PJ_Necklace') or not ob.name.endswith('_LOD0')
key.data.energy=3
fill.data.energy=2
view('Profile',(-.01,0,.144),eye=(-1,-.28,.05),width=.42,w=600,h=550)
