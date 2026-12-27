"""Comparable shelf measurements, studio and low angle light in Blender 4.5 Cycles."""
import json, bpy, sys, math
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
S=bpy.context.scene
R=D/'views';R.mkdir(exist_ok=True)
assert len([i for i in bpy.data.images if i.packed_file])==3
S.world=bpy.data.worlds.new('Studio');S.world.use_nodes=True
sky=S.world.node_tree.nodes['Background']
sky.inputs[0].default_value=(.85,.88,.93,1)
sky.inputs[1].default_value=.56
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=10;S.cycles.use_denoising=True;S.cycles.max_bounces=4
S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
cam=bpy.data.cameras.new('Studio')
C=bpy.data.objects.new('Camera',cam)
S.collection.objects.link(C);S.camera=C
cam.clip_start=.001;cam.lens=72;cam.sensor_width=36
center=Vector((.004,0,.037))
def area(pos,w,h,energy,tint):
    l=bpy.data.lights.new('Soft box','AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=energy;l.color=tint
    ob=bpy.data.objects.new('Box',l);S.collection.objects.link(ob)
    ob.location=pos;ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
key=area((-.217,.072,.260),.18,.19,1.9,(1,.91,.85))
fill=area((-.132,-.208,.110),.09,.21,.56,(.89,.93,1))
back=area((.24,-.058,.212),.12,.24,1.8,(1,.96,.93))
bpy.ops.mesh.primitive_plane_add(size=200)
ground=bpy.data.materials.new('Sweep')
ground.use_nodes=True
bpy.context.object.data.materials.append(ground)
M=bpy.data.materials['M_HouseCamera']
clay=bpy.data.materials.new('Porcelain');clay.use_nodes=True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.47,.45,.43,1)
def take(name,eye,aim=center,res=(760,540),lod=0,light=.62,grey=False,lens=72):
    for ob in S.objects:
        if ob.name.startswith('SM_HouseCamera'):
            ob.hide_render=not ob.name.endswith('LOD'+str(lod))
            ob.hide_set(ob.hide_render)
            ob.data.materials[0]=clay if grey else M
    ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(light,light*.975,light*.97,1)
    C.location=eye;cam.lens=lens
    C.rotation_euler=(Vector(aim)-C.location).to_track_quat('-Z','Y').to_euler()
    S.render.resolution_x,S.render.resolution_y=res;S.render.filepath=str(R/(name+'.png'))
    bpy.ops.render.render(write_still=True)

quarter=(-.305,.207,.16)
take('front',quarter,res=(1152,830))
take('back',(.362,-.012,.11))
take('profile',(-.045,.344,.127),light=.06)
take('top',(-.049,.011,.381))
take('clay',quarter,res=(1152,830),grey=True)
take('lens',(-.155,.054,.096),(-.029,-.0118,.035),(780,680))
take('grip',(-.093,.078,.073),(-.001,.038,.049),(740,570),light=.035)
take('tooth',(-.075,.052,.059),(-.024,.016,.047),(700,540),light=.09,lens=103)
for i in range(3):
    take('lod'+str(i),quarter,res=(504,364),lod=i)
    take('shelf'+str(i),(-1.3,.55,.47),res=(210,154),lod=i)
sky.inputs[1].default_value=.2;fill.data.energy=.2;back.data.energy=.34
key.data.size=.062;key.data.energy=2.1
for i in (-1,1):
    key.location=(-.072,i*.226,.121)
    key.rotation_euler=(center-key.location).to_track_quat('-Z','Y').to_euler()
    take('raking'+str(i),quarter,light=.075)
# Decode the standalone, packed GLBs with a fresh scene.
for lod in range(3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(D/f'SM_HouseCamera_LOD{lod}.glb'))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    assert all(abs(a-b)<.0006 for a,b in zip(obj.dimensions,(.08,.13,.078)))
    print('Reimport passed',lod,list(obj.dimensions))
