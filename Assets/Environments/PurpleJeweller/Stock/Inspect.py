"""Reopen the original stands and fit the removable stock at the same scale and light as Goods."""
from pathlib import Path
import bpy
import sys
from mathutils import Vector

here = Path(__file__).resolve().parent
scene = bpy.context.scene
out = here.parents[3] / 'output/PurpleJewellerXL/Stock' / (sys.argv[-1] if '--' in sys.argv else 'Checked')
out.mkdir(parents=True, exist_ok=True)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 6
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
world = bpy.data.worlds.new('Studio')
scene.world = world
world.use_nodes = True
sky = world.node_tree.nodes.get('Background')
sky.inputs['Color'].default_value = (.35,.35,.37,1)
sky.inputs['Strength'].default_value = .65
camera = bpy.data.cameras.new('QA')
cam = bpy.data.objects.new('QA',camera)
scene.collection.objects.link(cam)
scene.camera = cam
camera.type = 'ORTHO'
camera.clip_start = .001
camera.clip_end = 30.


def light(pos, power, size):
    data = bpy.data.lights.new('Softbox','AREA')
    o = bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector((0,0,.1))-o.location).to_track_quat('-Z','Y').to_euler()
    data.energy = power
    data.shape = 'DISK'
    data.size = size


def view(name, look=(0,0,.13), eye=(0,-1,.29), width=.87, w=1500, h=690):
    cam.location = Vector(look)+Vector(eye)
    cam.rotation_euler = (Vector(look)-cam.location).to_track_quat('-Z','Y').to_euler()
    camera.ortho_scale = width
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)


light((-.56,-.56,.84),14,.6)
light((.5,-.4,.51),6,.46)
light((.15,.42,.66),12,.48)
with bpy.data.libraries.load(str(here.parent / 'Goods/Goods.blend'), link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith(('SM_PJ_NecklaceStand_LOD','SM_PJ_WatchStand_LOD'))]
assert len(dst.objects) == 6
for ob in dst.objects:
    scene.collection.objects.link(ob)
    ob.location = (-.27 if 'Watch' in ob.name else -.01,0,0)
parts = [ob for ob in scene.objects if ob.type == 'MESH']
assert len(parts) == 21
bpy.ops.mesh.primitive_plane_add(size=100)
ground = bpy.context.object
neutral = bpy.data.materials.new('Neutral')
neutral.diffuse_color = (.42,.4,.39,1)
ground.data.materials.append(neutral)
ground.location.z = -.00015


def choose(level, empty=False):
    for ob in parts:
        ob.hide_render = not ob.name.endswith(f'_LOD{level}') or (empty and 'Stand' not in ob.name)


choose(0)
view('Front',(.04,0,.134),width=.94,w=1600,h=712)
view('Player',(.04,0,.11),eye=(-.3,-1,.58),width=2.15,w=1075,h=300)
view('Watch',(-.27,-.036,.11),eye=(.35,-1,.4),width=.192,w=800,h=670)
view('Pendant',(-.01,-.072,.106),eye=(.15,-1,.17),width=.132,w=800,h=650)
view('Bar',(.255,0,.025),eye=(.48,-1,.96),width=.25,w=800,h=650)
view('Ring',(.42,.01,.05),eye=(-.45,-1,.64),width=.18,w=720,h=610)
view('Rear',(.04,0,.13),eye=(.2,1,.34),width=.97,w=1060,h=490)
choose(0, empty=True)
view('Empty',(.04,0,.134),width=.94,w=1600,h=712)
for level in [1,2]:
    choose(level)
    view(f'Player{level}',(.04,0,.11),eye=(-.3,-1,.58),width=2.15,w=1075,h=300)
