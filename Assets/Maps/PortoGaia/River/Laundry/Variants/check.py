"""Inspect a reopened source without saving any changes to the packed scene."""
import bpy
from pathlib import Path
from mathutils import Vector
out=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())/'output/porto29-city'
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
assert len(scene.objects)==6
assert all(len(o.material_slots)==1 and o.material_slots[0].material.name=='M_Laundry' for o in scene.objects)
images=[n.image for n in bpy.data.materials['M_Laundry'].node_tree.nodes if n.type=='TEX_IMAGE']
assert len(images)==3 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images)
assert sorted(i.colorspace_settings.name for i in images)==['Non-Color','Non-Color','sRGB']
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.use_denoising=False
scene.render.resolution_x=1536
scene.render.resolution_y=550
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Sky')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.38,.41,.42,1)
bpy.ops.object.light_add(type='AREA',location=(1,3,5))
lamp=bpy.context.object
lamp.data.energy=510
lamp.data.shape='DISK'
lamp.data.size=4
lamp.rotation_euler=(Vector((0,.7,0))-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,10,1.3))
cam=bpy.context.object
scene.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=9.35
for i,pos in enumerate([(0,10,1.3),(1,-10,-1)]):
    cam.location=pos
    cam.rotation_euler=(Vector((0,.8,.50))-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/f'variant-check-{i}.png')
    bpy.ops.render.render(write_still=True)
