"""Render the fourth management diagram with Blender 4.5 in background mode.
Run from the project root with --python Tools/render_fourth_plan.py.
"""
from pathlib import Path
import math
import re
import bpy

root = Path(__file__).resolve().parents[1]
source = (root / 'Source/Pryors/Visuals/PryorsNeighbourhoodFourth.inl').read_text()
output = root / 'Assets/Interface/HUD/Home/T_House_4.png'


def rows(name):
    data = source.split('Fourth' + name + '[]={', 1)[1].split('};', 1)[0]
    for row in data.strip().splitlines():
        yield row, [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', row)]


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {}


def material(color):
    if color not in materials:
        rgb = tuple((int(color[i:i+2],16)/255 + .055)**2.4 / 1.055**2.4 for i in (0,2,4))
        m = bpy.data.materials.new(color)
        m.use_nodes = True
        shader = m.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (*rgb,1)
        shader.inputs['Roughness'].default_value = .8
        materials[color] = m
    return materials[color]


def box(bounds, top, color, bottom=0, bevel=0):
    x,y,u,v = bounds[:4]
    if min(u-x,v-y,top-bottom) < .001:
        return
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x+u)/2,-(y+v)/2,(bottom+top)/2))
    obj = bpy.context.object
    obj.scale = u-x,v-y,top-bottom
    bpy.ops.object.transform_apply(location=False)
    obj.data.materials.append(material(color))
    if bevel:
        edge = obj.modifiers.new('Edges','BEVEL')
        edge.width, edge.segments = bevel, 2


# Same 84 m orthographic camera, tilt, colour and cut height as the other plans.
lot = (-29.4,-21.28,34.72,21.28)
box(lot,0,'4f6a4a',-.6,.2)
for _, b in rows('Paths'):
    box(b,.04,'a9a596')
for b in [(-29.4,-21.28,34.72,-21),(-29.4,-21,-29.12,21.28),
          (34.44,-21,34.72,21.28),(-29.12,21,-2.5,21.28),(2.5,21,34.44,21.28)]:
    box(b,1.5,'b86f4f')
box((10.55,-3.92,15.45,8.28),.08,'3a6f78')
for b in [(10.55,-3.92,10.75,8.28),(15.25,-3.92,15.45,8.28),(10.75,-3.92,15.25,-3.72)]:
    box(b,1.7,'4aa3b0')
for _, b in rows('Roofs'):
    box(b,.05,'a67c52')
colors = ['a67c52','a67c52','c9c3b4','a67c52','b08a62','a9c4cc','a9c4cc','b08a62','878b8e','8d8a82','a67c52']
for (_, b), color in zip(rows('Rooms'),colors,strict=True):
    box(b,.08,color,.05)
for _, b in rows('Walls'):
    x,y,u,v = b[:4]
    axis = int(v-y > u-x)
    start = b[axis]
    def wall(a,end,height,color='f1ece0'):
        section = b[:4]
        section[axis], section[axis+2] = a,end
        box(section,height,color)
    for i in range(4,len(b)-2,4):
        center,width,sill,_ = b[i:i+4]
        wall(start,center-width/2,1.7)
        start = center+width/2
        if sill:
            wall(center-width/2,start,sill,'9fd2e6')
    wall(start,b[axis+2],1.7)
for _, (x,y,u,v) in rows('Cuts'):
    box((x,y,u,v),.10,'30343a')
    for i in range(10):
        a,b = i/10,(i+.8)/10
        step = (x+a*(u-x),y,x+b*(u-x),v) if u-x>v-y else (x,y+a*(v-y),u,y+b*(v-y))
        box(step,.13+i*.035,'a9a596',.1)
for _, b in rows('Solids'):
    if b[4] >= 0:
        box(b,min(1.5,b[5]),'8a5f3c',.08,.05)
for name,b in rows('Yard'):
    if 'Tree' in name:
        box(b,1.5,'6b4a35')
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.5,location=(b[0]+.3,-b[1]-.3,2))
        bpy.context.object.data.materials.append(material('4f8a47'))
    else:
        box(b,min(1.9,b[4]),'4c8246' if 'Hedge' in name else '596066',.06,.06)
for _, (x,y,_) in rows('Cars'):
    box((x-1,y-2.3,x+1,y+2.3),.95,'e8ebee',.25,.18)
    box((x-.72,y-1,x+.72,y+1),1.4,'39464f',.95,.15)

scene.world = bpy.data.worlds.new('World')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.485,.597,.745,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .75
sun = bpy.data.objects.new('Light',bpy.data.lights.new('Light','SUN'))
scene.collection.objects.link(sun)
sun.data.energy, sun.data.angle, sun.data.color = 3.2,.06,(1,.94,.84)
sun.rotation_euler = (math.radians(38),math.radians(-30),0)
cam = bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type, cam.data.ortho_scale, cam.data.clip_end = 'ORTHO',84,400
cam.rotation_euler = (math.pi/6,0,0)
cam.location = (2.66,-50,math.sqrt(7500))
scene.render.engine = 'CYCLES'
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 24,True,3
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 1560,1040
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.filepath = str(output)
scene.render.threads_mode, scene.render.threads = 'FIXED',5
bpy.ops.render.render(write_still=True)
