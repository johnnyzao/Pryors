"""Inventory pictures of the money, drawn from the bundle of the game: blender -b --factory-startup -P render.py -- 5k|10k|25k|50k"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
H = Path(__file__).resolve().parent; tier = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=str(H.parents[2] / 'Equipment/Cash/CashStack.blend')); S = bpy.context.scene
src = bpy.data.objects['SM_CashStack']; bpy.data.objects.remove(bpy.data.objects['SM_CashBrick']); G = 1.5; T = .018 * G
# x, y, floor, turn, height: one bundle, a thick one, two, and a heap of five.
SETS = {'5k': [(0, 0, 0, 0, 1)], '10k': [(0, 0, 0, 0, 1.9)], '25k': [(.006, -.006, 0, 2, 1), (-.004, .004, 1, -3, 1)],
        '50k': [(-.062, .03, 0, 4, 1), (.064, .034, 0, -5, 1), (.012, -.052, 0, 3, 1), (.045, -.012, 1, -24, 1), (-.022, .004, 2, 5, 1)]}
for x, y, floor, turn, tall in SETS[tier]:
    o = src.copy(); S.collection.objects.link(o); o.location = (x, y, floor * T); o.rotation_euler.z = math.radians(turn); o.scale = (1, 1, G * tall)
bpy.data.objects.remove(src); bpy.context.view_layer.update()
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_start = .01
d = Vector((-.62, -.86, .92)).normalized(); R = d.to_track_quat('Z', 'Y'); cam.rotation_euler = R.to_euler(); q = R.inverted()
p = [q @ (o.matrix_world @ Vector(c)) for o in S.objects if o.type == 'MESH' for c in o.bound_box]; lo, hi = [Vector(f(v[i] for v in p) for i in range(2)) for f in (min, max)]
cam.location = R @ Vector((*(lo + hi) / 2, 0)) + d; cam.data.ortho_scale = max(hi - lo) * 512 / {'5k': 420, '10k': 420, '25k': 430, '50k': 460}[tier]
W = S.world = bpy.data.worlds.new('w'); W.use_nodes = True; W.node_tree.nodes['Background'].inputs[1].default_value = .95; W.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); S.collection.objects.link(l); l.data.energy = 2.6; l.data.angle = .3; l.rotation_euler = Vector((-.7, -.15, 1)).to_track_quat('Z', 'Y').to_euler()
S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = True; S.render.threads_mode = 'FIXED'; S.render.threads = 4; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'
S.render.resolution_x = S.render.resolution_y = 1024; S.render.image_settings.color_mode = 'RGBA'; S.render.use_freestyle = True; S.render.line_thickness = 1
v = bpy.context.view_layer; v.use_freestyle = True; f = v.freestyle_settings; f.crease_angle = math.radians(120); s = f.linesets[0] if f.linesets else f.linesets.new('ink')
s.select_silhouette = s.select_border = s.select_crease = True; s.linestyle = s.linestyle or bpy.data.linestyles.new('ink'); s.linestyle.color = (.02, .018, .016); s.linestyle.thickness = 3.2
S.render.filepath = str(H.parents[3] / f'output/pryors-nome/dinheiro/icone-{tier}.png'); bpy.ops.render.render(write_still=True)
