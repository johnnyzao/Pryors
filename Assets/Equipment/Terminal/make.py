# blender -b ../../protecao/items/source/terminal.blend -P make.py
# Light Terminal from the approved drawing: every colour, edge and key of the drawing goes into one 1024 sheet, on a few boxes.
import bpy, math, os
from mathutils import Vector
here = os.path.dirname(os.path.abspath(__file__)); U = .065                         # metres per unit of the drawing
S = bpy.context.scene; root = bpy.data.objects['root']; root.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
high, plug_high = [], []
for o in [x for x in S.objects if x.type == 'MESH']:
    w = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0 = min(v.x for v in w); x1 = max(v.x for v in w); z1 = max(v.z for v in w)
    if x1 < -.9 and z1 < 1.0: plug_high.append(o)
    elif x0 < -1.05 and z1 > 1.5: bpy.data.objects.remove(o)                        # the cable is drawn by the game
    else: high.append(o)
for o in high + plug_high:
    M = o.matrix_world.copy(); o.parent = None; o.matrix_world = M
def part(kind, loc, size, seg=0, bevel=0):
    if kind == 'box': bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    else: bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=.5, depth=1, location=loc)
    o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 1; b.limit_method = 'ANGLE'; bpy.ops.object.modifier_apply(modifier='b')
    return o
def join(l, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in l: o.select_set(True)
    bpy.context.view_layer.objects.active = l[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for f in o.data.polygons: f.use_smooth = True
    return o
low = [part('box', (0, 0, 0), (1.70, .44, 2.62), bevel=.12)]
for z in (-1.13, 1.13):
    for sx in (-1, 1): low.append(part('box', (sx * .66, -.04, z), (.36, .49, .33), bevel=.08))
low += [part('cyl', (.5, .04, 1.4), (.21, .21, .22), 8), part('cyl', (.5, .04, 1.73), (.16, .16, .52), 8, .03), part('cyl', (-.3, .04, 1.36), (.21, .21, .14), 8)]
body = join(low, 'SM_Terminal'); plug = join([part('box', (-1.12, -.04, .86), (.16, .15, .18)), part('box', (-1.12, -.04, .7), (.20, .18, .19), bevel=.02)], 'SM_Terminal_Plug')
# One sheet: Terminal and plug share it.
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); plug.select_set(True); bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=.012, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT')
mat = bpy.data.materials.new('M_Terminal'); mat.use_nodes = True; N, L = mat.node_tree.nodes, mat.node_tree.links; B = N['Principled BSDF']
for o in (body, plug): o.data.materials.clear(); o.data.materials.append(mat)
img = {k: bpy.data.images.new('T_Terminal_' + k, 1024, 1024) for k in ('BaseColor', 'Normal', 'Rough', 'AO', 'Glow')}
for k in ('Normal', 'Rough', 'AO'): img[k].colorspace_settings.name = 'Non-Color'
t = N.new('ShaderNodeTexImage'); N.active = t
S.render.engine = 'CYCLES'; S.cycles.samples = 8; S.render.bake.use_selected_to_active = True; S.render.bake.margin = 8; S.render.bake.max_ray_distance = .16; S.render.use_freestyle = False
S.render.bake.use_pass_direct = S.render.bake.use_pass_indirect = False; S.render.bake.use_pass_color = True
# Metal has no diffuse colour to bake: only the lockwork of the drawing is metal, none here matters.
for m in bpy.data.materials:
    if m.node_tree and 'Principled BSDF' in m.node_tree.nodes and m != mat: m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
for k, kind in dict(BaseColor='DIFFUSE', Normal='NORMAL', Rough='ROUGHNESS', AO='AO', Glow='EMIT').items():
    t.image = img[k]; first = True
    for o, src in ((body, high), (plug, plug_high)):
        bpy.ops.object.select_all(action='DESELECT')
        for x in src: x.select_set(True)
        o.select_set(True); bpy.context.view_layer.objects.active = o; S.render.bake.cage_extrusion = .07; bpy.ops.object.bake(type=kind, use_clear=first); first = False
import numpy as np
P = {k: np.array(i.pixels[:]).reshape(1024, 1024, 4) for k, i in img.items()}
ao = P['AO'][..., :1]; col = P['BaseColor'][..., :3] * (.55 + .45 * ao)
# Wear: edges of the drawing's own relief lose paint, corners gather dirt.
n = P['Normal'][..., :2]; e = np.abs(np.gradient(n[..., 0])[1]) + np.abs(np.gradient(n[..., 1])[0]); e = np.clip(e * 3, 0, 1)
rng = np.random.default_rng(4); g = rng.random((64, 64)); g = np.kron(g, np.ones((16, 16)));
for _ in range(3): g = (g + np.roll(g, 5, 0) + np.roll(g, -5, 0) + np.roll(g, 5, 1) + np.roll(g, -5, 1)) / 5
lit = P['Glow'][..., :3].max(-1) > .05; w = np.clip(e * (g > .5) * .5, 0, .45)[..., None] * ~lit[..., None]
col = col * (1 - w) + np.array([.42, .42, .4]) * w; col *= (1 - .1 * np.clip(g - .45, 0, 1) * 2)[..., None]
def save(name, a, data):
    i = bpy.data.images.new(name, 1024, 1024); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; q = np.ones((1024, 1024, 4)); q[..., :3] = np.clip(a, 0, 1); i.pixels = q.ravel(); i.filepath_raw = f'{here}/{name}.png'; i.file_format = 'PNG'; i.save(); return i
base = save('T_Terminal_BaseColor', col, False); nor = save('T_Terminal_Normal', P['Normal'][..., :3], True); r = np.clip(P['Rough'][..., 0] + w[..., 0] * .2 + (g - .5) * .12, .15, 1)
orm = save('T_Terminal_ORM', np.stack([ao[..., 0], r, 0 * r], -1), True); glow = save('T_Terminal_Glow', P['Glow'][..., :3], False)
N.remove(t)
def tex(i): x = N.new('ShaderNodeTexImage'); x.image = i; return x
L.new(tex(base).outputs[0], B.inputs['Base Color']); s = N.new('ShaderNodeSeparateColor'); L.new(tex(orm).outputs[0], s.inputs[0]); L.new(s.outputs[1], B.inputs['Roughness']); L.new(s.outputs[2], B.inputs['Metallic'])
nm = N.new('ShaderNodeNormalMap'); L.new(tex(nor).outputs[0], nm.inputs[1]); L.new(nm.outputs[0], B.inputs['Normal']); L.new(tex(glow).outputs[0], B.inputs['Emission Color']); B.inputs['Emission Strength'].default_value = 1
# Metres. Terminal: origin at its middle, screen towards -Y. Plug: origin 4.2 cm before its tip, Z from the tip to the hand, as the hand holds it.
for v in body.data.vertices: v.co *= U
for v in plug.data.vertices: c = v.co - Vector((-1.12, -.04, .605)); v.co = Vector((c.x * U * 1.35, c.y * U * 1.35, c.z * U * 2.35 + .042))
for o in list(S.objects):
    if o not in (body, plug): bpy.data.objects.remove(o)
for o in (body, plug): o.select_set(True); m = o.modifiers.new('t', 'TRIANGULATE'); print('TRIANGLES', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [round(d * 100, 1) for d in o.dimensions])
bpy.ops.export_scene.gltf(filepath=here + '/terminal.glb', export_apply=True, use_selection=True); bpy.ops.wm.save_as_mainfile(filepath=here + '/terminal.blend')
