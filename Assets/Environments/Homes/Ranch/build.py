"""blender -b --factory-startup --python-exit-code 1 -P build.py -- house0 | house1 | house2 | props. Writes glb/ for the page, fbx/ for the game, and Ranch_<name>.blend."""
import bpy, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import ranch, props  # noqa: E402,E401
for d in ('glb', 'fbx'): (HERE/d).mkdir(exist_ok=True)


def mesh(name, bag, mat, at=(0, 0, 0)):
    V, F, U, N, C, seen = [], [], [], [], [], {}
    for P, uv, n, t in bag.f:
        f = []
        for p, u, q, k in zip(P, uv, n, t):                              # left handed plot axes to Blender: Y turns round, the winding too
            key = tuple(round(c*1e4) for c in p); i = seen.setdefault(key, len(V)); V.append((p[0], -p[1], p[2])) if i == len(V) else None; f.append((i, u, (q[0], -q[1], q[2]), k))
        f = f[::-1]; F.append([v[0] for v in f]); U += [v[1] for v in f]; N += [v[2] for v in f]; C += [v[3] for v in f]
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); assert len(m.loops) == len(U), name; m.uv_layers.new(name='UVMap'); m.color_attributes.new('Tone', 'BYTE_COLOR', 'CORNER')
    m.uv_layers[0].data.foreach_set('uv', [k for u in U for k in u]); m.color_attributes[0].data.foreach_set('color', [k for c in C for k in (*[min(v, 1.) for v in c], 1)])
    for p in m.polygons: p.use_smooth = True
    m.normals_split_custom_set(N); m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); o = bpy.data.objects.new(name, m); o.location = (at[0], -at[1], at[2]); bpy.context.scene.collection.objects.link(o); return o


def pick(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects: o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def out(name, objects, lod):
    pick(objects); bpy.ops.export_scene.gltf(filepath=str(HERE/f'glb/{name}_LOD{lod}.glb'), use_selection=True, export_tangents=True, export_vertex_color='ACTIVE', export_materials='EXPORT', export_yup=True)
    for o in objects:
        at = o.location.copy(); o.location = (0, 0, 0); pick([o]); bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{o.name}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF', use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', colors_type='LINEAR'); o.location = at
    return {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objects}


bpy.ops.wm.read_factory_settings(use_empty=True); key = sys.argv[sys.argv.index('--') + 1]; info = {}
if key.startswith('house'):
    lod = int(key[-1]); bags, doors = ranch.house(lod); info['tris'] = out('SM_Ranch', [mesh(f'SM_Ranch_{n}_LOD{lod}', b, f'M_Ranch{n}') for n, b in bags.items() if b.f], lod); info['doors'] = doors
else:
    for lod in range(3):
        info |= out('SM_RanchDoor', [mesh(f'SM_RanchDoor_LOD{lod}', ranch.leaf(lod), 'M_RanchParts')], lod); info |= out('SM_RanchGate', [mesh(f'SM_RanchGate_{n}_LOD{lod}', b, 'M_RanchProps', at) for n, (b, at) in ranch.gate(lod).items()], lod)
        for n, (sheet, f) in props.ALL.items(): info |= out(f'SM_Ranch{n}', [mesh(f'SM_Ranch{n}_LOD{lod}', f(lod), f'M_Ranch{sheet}')], lod)
(HERE/f'glb/{key}.json').write_text(json.dumps(info)); bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f'Ranch_{key}.blend')); print('DONE', key, info if key == 'props' else info['tris'])
