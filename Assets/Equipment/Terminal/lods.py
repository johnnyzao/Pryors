"""blender -b terminal.blend -P lods.py: lighter levels of the Terminal and its plug, same sheet. Writes terminal_LOD1/2.glb and fbx/, and check.png with the three side by side."""
import bpy, math, os
here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(here + '/fbx', exist_ok=True); C = bpy.context
base = [o for o in bpy.data.objects if o.type == 'MESH']; shown = []
for lod, k in enumerate((1, .5, .24)):
    out = []
    for o in base:
        q = o.copy(); q.data = o.data.copy(); q.modifiers.clear(); C.scene.collection.objects.link(q); C.view_layer.objects.active = q
        for x in C.view_layer.objects: x.select_set(x == q)
        t = q.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t')
        if k < 1: d = q.modifiers.new('d', 'DECIMATE'); d.ratio = max(k, 12/len(q.data.polygons)); bpy.ops.object.modifier_apply(modifier='d')
        q.name = f'{o.name}_L{lod}'; out.append(q); print('TRIANGLES', q.name, len(q.data.polygons), [round(v*100, 1) for v in q.dimensions])
        bpy.ops.export_scene.fbx(filepath=f'{here}/fbx/{q.name}.fbx', use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, apply_scale_options='FBX_SCALE_NONE')
    for x in C.view_layer.objects: x.select_set(x in out)
    if lod: bpy.ops.export_scene.gltf(filepath=f'{here}/terminal_LOD{lod}.glb', use_selection=True)
    for q in out: q.location.x += lod*.17 + (.10 if 'Plug' in q.name else 0)*0 - .17
    shown += out
for o in base: o.hide_render = True
for q in shown:
    if 'Plug' in q.name: q.location.z -= .15
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); C.scene.collection.objects.link(cam); C.scene.camera = cam; cam.location = (.25, -.75, .12); cam.rotation_euler = (math.radians(83), 0, math.radians(18)); cam.data.lens = 50
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 3; sun.rotation_euler = (.7, .3, .4); C.scene.collection.objects.link(sun)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .63, .66, 1); C.scene.world = w
R = C.scene.render; R.engine = 'BLENDER_EEVEE_NEXT'; R.resolution_x, R.resolution_y, R.filepath = 1100, 700, here + '/check.png'; R.resolution_percentage = 100; bpy.ops.render.render(write_still=True)
