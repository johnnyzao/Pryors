"""Turn detail modelled in Blender into height maps, so it can live in the texture and not in the game mesh.

One panel:   blender -b detail.blend --python-exit-code 1 -P height.py -- out/panel WIDTH_M HEIGHT_M [PIXELS_WIDE]
Many panels: blender -b detail.blend --python-exit-code 1 -P height.py -- out
             one collection per panel, with the custom property "panel" = [width_m, height_m, pixels_wide]

Lay each panel flat, facing +Z, centred on the origin, X to the right and Y up. For a tile, model past the borders.
Writes <panel>.png, 16 bit, and <panel>.json with the size and the real depth in metres. surface.py reads both.
"""
import bpy, json, sys
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; s = bpy.context.scene; out = Path(a[0]).resolve()
mat = bpy.data.materials.new('height'); mat.use_nodes = True; n = mat.node_tree; n.nodes.clear()
g, x, r, e, o = [n.nodes.new('ShaderNode' + t) for t in ('NewGeometry', 'SeparateXYZ', 'MapRange', 'Emission', 'OutputMaterial')]
for p, q in ((g.outputs['Position'], x.inputs[0]), (x.outputs['Z'], r.inputs['Value']), (r.outputs['Result'], e.inputs['Color']), (e.outputs[0], o.inputs['Surface'])): n.links.new(p, q)
s.view_layers[0].material_override = mat
cam = bpy.data.cameras.new('height'); cam.type = 'ORTHO'; cam.clip_start = .001; c = bpy.data.objects.new('height', cam); s.collection.objects.link(c); s.camera = c
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 16; s.cycles.use_denoising = False; s.cycles.max_bounces = 0
s.render.dither_intensity = 0; s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.render.film_transparent = False; s.render.resolution_percentage = 100
s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'PNG', 'BW', '16'


def shoot(file, objects, w, h, px):
    zs = []; dg = bpy.context.evaluated_depsgraph_get()
    for k in objects:
        if k.type == 'MESH':
            v = k.evaluated_get(dg); m = v.to_mesh(); zs += [(k.matrix_world @ p.co).z for p in m.vertices]; v.to_mesh_clear()
    lo, hi = min(zs), max(zs); assert hi - lo > 1e-6, f'{file.name} is flat: nothing to record'
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = lo, hi
    c.location = (0, 0, hi + 1); cam.clip_end = hi - lo + 2; cam.ortho_scale = max(w, h)
    s.render.resolution_x, s.render.resolution_y = px, round(px*h/w); s.render.filepath = str(file.with_suffix('.png')); bpy.ops.render.render(write_still=True)
    file.with_suffix('.json').write_text(json.dumps(dict(width_m=w, height_m=h, depth_m=hi - lo))); print('HEIGHT', file.name, f'{hi - lo:.4f} m deep')


for k in s.objects:
    if k.type in ('LIGHT', 'CAMERA') and k != c: k.hide_render = True
if len(a) > 1: shoot(out, [k for k in s.objects if not k.hide_render], float(a[1]), float(a[2]), int(a[3]) if len(a) > 3 else 1024)
else:
    panels = [k for k in bpy.data.collections if 'panel' in k]; assert panels, 'No collection has the property "panel"'
    for k in panels:
        for q in panels: q.hide_render = q != k
        w, h, px = k['panel']; shoot(out/k.name, k.all_objects, w, h, int(px))
