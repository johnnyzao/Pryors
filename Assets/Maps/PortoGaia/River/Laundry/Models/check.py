import bpy,math,sys
from mathutils import Vector
from pathlib import Path
p=next(d for d in Path(__file__).resolve().parents if (d/"Pryors.uproject").is_file())/"output/porto29-detail"
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=False
scene.render.resolution_x=1350;scene.render.resolution_y=320;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Sky");scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.38,.41,.42,1)
bpy.ops.object.light_add(type='AREA',location=(1,3,5));lamp=bpy.context.object;lamp.data.energy=510;lamp.data.shape='DISK';lamp.data.size=4
lamp.rotation_euler=(Vector((0,.7,0))-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,10,1.3));cam=bpy.context.object;scene.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=9.1
for i,pos in enumerate([(0,10,1.3),(1,-10,-1)]):
 cam.location=pos;cam.rotation_euler=(Vector((0,.8,.2))-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(p/f'check{i}.png');bpy.ops.render.render(write_still=True)

scene.render.resolution_x=1024
scene.render.resolution_y=640
scene.cycles.samples=6
for item in bpy.data.objects:
 if item.name.startswith('Laundry'): item.hide_render=item.name!='LaundryEstiva'
bpy.data.objects['LaundryEstiva'].location.x=0
for label,target,ray,width in [('iron',(1.325,.82,.22),(.40,.90,.25),.70),('peg',(.268,1.158,1.03),(.13,.22,.025),.177),('full',(0,.8,.44),(2,5,1.2),3.7)]:
 cam.location=Vector(target)+Vector(ray)
 cam.rotation_euler=(-Vector(ray)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=width
 cam.data.clip_start=.001
 scene.render.filepath=str(p/f'check-{label}.png');bpy.ops.render.render(write_still=True)
