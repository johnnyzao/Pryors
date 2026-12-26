"""blender -b --factory-startup --python-exit-code 1 -P build.py -- f1 [f2 f3 dono doors]. Writes glb/ for the page, fbx/ for the game and Homes_<name>.blend."""
import bpy, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); import homes  # noqa: E402
for d in ('glb', 'fbx'): (HERE/d).mkdir(exist_ok=True)


def mesh(name, bag, mat):
    V, F, U, N, C = [], [], [], [], []; at = {}
    for P, uv, n, t in bag.f:
        f = []
        for p, u, q, k in zip(P, uv, n, t):
            # Left handed plot axes to Blender: Y turns round, so the winding does too.
            key = tuple(round(c*1e4) for c in p); i = at.setdefault(key, len(V)); V.append((p[0], -p[1], p[2])) if i == len(V) else None; f.append((i, u, (q[0], -q[1], q[2]), k))
        f = f[::-1]; F.append([v[0] for v in f]); U += [v[1] for v in f]; N += [v[2] for v in f]; C += [v[3] for v in f]
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); assert len(m.loops) == len(U), name; m.uv_layers.new(name='UVMap'); m.color_attributes.new('Tone', 'BYTE_COLOR', 'CORNER')
    m.uv_layers[0].data.foreach_set('uv', [k for u in U for k in u]); m.color_attributes[0].data.foreach_set('color', [k for c in C for k in (c, c, c, 1)])     # looked up again: a new layer moves the others
    for p in m.polygons: p.use_smooth = True
    m.normals_split_custom_set(N); m.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat)); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o


def pick(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects: o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def out(name, objects, lod):
    pick(objects); bpy.ops.export_scene.gltf(filepath=str(HERE/f'glb/{name}_LOD{lod}.glb'), use_selection=True, export_tangents=True, export_vertex_color='ACTIVE', export_materials='PLACEHOLDER', export_yup=True)
    for o in objects: pick([o]); bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{o.name}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF', use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', colors_type='LINEAR')


MAT = dict(f1=('Raw', 'Old'), f2=('Smooth', 'Clean'), f3=('Smooth', 'Clean'), dono=('Smooth', 'Clean')); NAME = dict(f1='HomeOne', f2='HomeTwo', f3='HomeThree', dono='HomeOwner'); info = {}
for key in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); info = {}
    for lod in range(3):
        if key == 'doors':
            for kind, n in (('boards', 'HomeDoor_Boards'), ('panels', 'HomeDoor_Panels')): o = mesh(f'SM_{n}_LOD{lod}', homes.door(kind, lod), 'M_HomeParts'); out(f'SM_{n}', [o], lod); info[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
            continue
        bags, doors = homes.home(key, lod); wall, roof = MAT[key]; objs = [mesh(f'SM_{NAME[key]}_{part}_LOD{lod}', bag, f'M_Home{dict(Walls=wall, Roof=roof, Trim="Parts")[part]}') for part, bag in bags.items()]; out(f'SM_{NAME[key]}', objs, lod)
        for o in objs: info[o.name] = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if lod == 0: info['doors'] = doors
    (HERE/f'glb/{key}.json').write_text(json.dumps(info)); bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f'Homes_{key}.blend')); print('DONE', key, {k: v for k, v in info.items() if k != 'doors'})
