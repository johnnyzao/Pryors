"""Calibrated views of the packed model. Run with blender -b Valuables.blend -P capture.py."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
D=Path(bpy.data.filepath).parent
args=sys.argv[sys.argv.index('--')+1:]
out=D/args[0]
out.mkdir(exist_ok=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Studio light')
sc.world.use_nodes=True
world=sc.world.node_tree.nodes.get('Background')
world.inputs[0].default_value=(.51,.49,.468,1)
world.inputs[1].default_value=.82
def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object
cam.data.clip_start=.001
cam.data.lens=82
def light(pos,w,power):
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object
    o.data.energy=power
    o.data.shape='DISK'
    o.data.size=w
    point(o,(0,0,.065))
    return o
key=light((-.28,.26,.56),.4,4.0)
fill=light((-.10,-.45,.3),.45,2.4)
bpy.ops.mesh.primitive_plane_add(size=10,location=(0,0,-.00015))
mat=bpy.data.materials.new('Matte grey')
mat.diffuse_color=(.42,.405,.395,1)
bpy.context.object.data.materials.append(mat)
def view(name,angle=0,elev=33,width=.43,target=(.030,0,.119),res=900,h=675):
    a=math.radians(angle)
    e=math.radians(elev)
    cam.location=Vector(target)+Vector((-math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)))*(width*cam.data.lens/36)
    point(cam,target)
    sc.render.resolution_x=res
    sc.render.resolution_y=h
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
print('PACKED',[(i.name,bool(i.packed_file)) for i in bpy.data.images])
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
view('front',0,33,.495,res=1152,h=864)
if 'brief' in args:quit()
view('profile',85,21,.5)
view('back',161,26,.52)
view('timepiece',3,63,.146,(-.005,.091,.053))
view('stone',0,52,.122,(-.026,-.087,.044))
view('setting',19,21,.075,(0,.0017,.049))
view('hasp',0,14,.118,(-.094,0,.026))
for i in [0,1,2]:
    for j in [0,1,2]:bpy.data.collections['LOD'+str(j)].hide_render=i!=j
    view('range'+str(i),11,32,1.87,res=880,h=495)
    view('angle'+str(i),24,37,.52)
for j in [0,1,2]:bpy.data.collections['LOD'+str(j)].hide_render=bool(j)
for o in bpy.data.objects:
    if o.name.startswith('SM_Valuables_') and '_Case_' not in o.name:o.hide_render=True
view('empty',8,40,.50)
for o in bpy.data.objects:
    if o.name.startswith('SM_Valuables_'):o.hide_render=False
mat.diffuse_color=(.025,.022,.021,1)
for side in [-1,1]:
    key.location=(-.19,.44*side,.17)
    point(key,(0,0,.06))
    fill.data.energy=1.5
    view('rake'+str(side),-8,30,.49)
sc.view_layers[0].material_override=bpy.data.materials.new('Ceramic control')
view('neutral',0,33,.495)

