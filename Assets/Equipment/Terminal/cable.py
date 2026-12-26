"""blender -b --factory-startup -P cable.py: the cable of the Terminal, a straight tube 10 cm along X that the game bends as one
spline mesh. Writes fbx/SM_Terminal_Cable_L0..2.fbx."""
import bpy, math, os
here = os.path.dirname(os.path.abspath(__file__))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for lod, (rings, sides) in enumerate(((24, 7), (12, 5), (6, 4))):
    ring = [(math.cos(2*math.pi*k/sides)*.0034, math.sin(2*math.pi*k/sides)*.0034) for k in range(sides)]
    v = [(.1*i/rings, a, b) for i in range(rings + 1) for a, b in ring]
    f = [(i*sides + k, i*sides + (k + 1) % sides, (i + 1)*sides + (k + 1) % sides, (i + 1)*sides + k) for i in range(rings) for k in range(sides)]
    m = bpy.data.meshes.new(f'SM_Terminal_Cable_L{lod}'); m.from_pydata(v, [], f)
    uv = m.uv_layers.new()
    for p in m.polygons:
        p.use_smooth = True
        for l in p.loop_indices: c = m.vertices[m.loops[l].vertex_index].co; uv.data[l].uv = (c.x*10, math.atan2(c.z, c.y)/6.2832 + .5)
    m.materials.append(bpy.data.materials.get('M_Terminal_Cable') or bpy.data.materials.new('M_Terminal_Cable'))
    o = bpy.data.objects.new(m.name, m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    for x in bpy.data.objects: x.select_set(x == o)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    t = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t'); print('TRIANGLES', o.name, len(o.data.polygons))
    # An open tube has no inside: the outer side must face away from its axis.
    assert all(p.normal.y*p.center.y + p.normal.z*p.center.z > 0 for p in o.data.polygons)
    bpy.ops.export_scene.fbx(filepath=f'{here}/fbx/{o.name}.fbx', use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False, apply_scale_options='FBX_SCALE_NONE')
