import bpy as b, os
from mathutils import Vector
from math import *
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.open_mainfile(filepath=os.path.abspath('Monstro.blend'))
assert all(i.packed_file for i in b.data.images if i.type=='IMAGE')
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=os.path.abspath('Monstro.glb'))
S=b.context.scene
print([(o.name,tuple(round(d*1000,2) for d in o.dimensions)) for o in S.objects])
S.render.engine='CYCLES';S.cycles.samples=4;S.cycles.use_denoising=True
S.world=b.data.worlds.new('Studio');S.world.color=(.46,.46,.46)
S.view_settings.view_transform='AgX'
S.render.resolution_percentage=100
S.render.resolution_x=360;S.render.resolution_y=640
b.ops.object.camera_add();cam=b.context.object;S.camera=cam;cam.data.type='ORTHO'
def point(o,z):o.rotation_euler=(Vector((0,0,z))-o.location).to_track_quat('-Z','Y').to_euler()
for x,y,z,p in [(-.22,-.28,.27,3),(.28,-.18,.16,1.3),(.12,.25,.27,4)]:
 b.ops.object.light_add(type='AREA',location=(x,y,z));o=b.context.object;o.data.energy=p;o.data.shape='RECTANGLE';o.data.size=.11;o.data.size_y=.38;point(o,.085)
def render(name,a=0,e=0,z=.084,w=.185):
 cam.location=(sin(a)*cos(e),-cos(a)*cos(e),z+sin(e));point(cam,z);cam.data.ortho_scale=w
 S.render.filepath=os.path.abspath(name+'.png');b.ops.render.render(write_still=True)
render('Front');render('Angle',.49,.21);render('Side',pi/2);render('Back',pi)
S.render.resolution_y=360
render('Lid',0,1.26,.163,.072)
render('Eye',0,0,.112,.05)
render('Ink',.15,0,.053,.08)
S.world.color=(.035,.035,.035);o.location=(.22,.04,.16);point(o,.084)
render('Raking',.72,0,.093,.19)
render('Distance',0,0,.084,.95)
S.view_layers[0].material_override=b.data.materials.new('Clay')
render('Neutral',.6,.32,.084,.196)
