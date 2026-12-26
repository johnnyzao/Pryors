"""The first house as few meshes: one per texture sheet, for the shell, the rooms and the litter, plus the two door leaves.
blender -b --factory-startup --python-exit-code 1 -P build.py. Reads the approved pieces of output/bairro/primeira-casa/modelo,
writes fbx/ and plan/build.json. Origin: inner corner of the house at the street, left seen from the street. The importer of
Unreal turns Y round, so the meshes come in with +Y towards the gate, like the plots."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix
HERE = Path(__file__).resolve().parent; SRC = HERE.parents[3]/'output/bairro/primeira-casa/modelo'
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(SRC)); import lugar  # noqa: E402
D = bpy.data; info = {}
SX, SY, SW, SH = json.loads((SRC/'folhas/room_regions.json').read_text())['screen']


def read(name, lod):
    if name in {'OldHouseSiding','OldBoxOpen','OldBoxShut','OldKitchen','OldDesk','OldLocker','OldDresser','OldBed'}:
        from fixtures import rebuild
        return [(rebuild(name, lod, SRC), Matrix.Identity(4))]
    was = set(D.objects); bpy.ops.import_scene.gltf(filepath=str(SRC/f'pecas/{name}/SM_{name}_LOD{lod}.glb')); new = [o for o in D.objects if o not in was]
    got = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']; [D.objects.remove(o) for o in new]; return got


def turn(f, a): return Matrix.Rotation(math.atan2(f[1], f[0]) - math.pi + math.radians(a), 4, 'Z')


def join(name, parts, sheet):
    """parts: mesh and matrix. Custom normals are kept: the matrices only turn, move and widen a window."""
    V, F, U, N, G = [], [], [], [], []
    for m, w in parts:
        n3 = w.to_3x3().inverted().transposed(); flip = w.determinant() < 0; k = len(V); V += [w @ v.co for v in m.vertices]; uv = m.uv_layers[0].data
        for p in m.polygons:
            L = list(p.loop_indices)[::-1 if flip else 1]; F.append([k + m.loops[i].vertex_index for i in L]); q = [tuple(uv[i].uv) for i in L]; U += [(u, v*3.2) for u, v in q] if sheet == 'OldSiding' else q
            N += [(n3 @ m.corner_normals[i].vector).normalized() for i in L]
            c = (sum(a for a, _ in q)/len(q), sum(b for _, b in q)/len(q)); G += [float(sheet == 'OldRoom' and SX/1024 < c[0] < (SX + SW)/1024 and 1 - (SY + SH)/2048 < c[1] < 1 - SY/2048)]*len(L)
    d = D.meshes.new(name); d.from_pydata(V, [], F); assert len(d.loops) == len(U), name; d.uv_layers.new(name='UVMap'); d.uv_layers[0].data.foreach_set('uv', [k for u in U for k in u])
    d.color_attributes.new('Glow', 'BYTE_COLOR', 'CORNER').data.foreach_set('color', [k for g in G for k in (g, g, g, 1)])
    for p in d.polygons: p.use_smooth = True
    d.normals_split_custom_set(N); d.materials.append(D.materials.get(f'M_{sheet}') or D.materials.new(f'M_{sheet}')); o = D.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    selected = '--fixtures' not in sys.argv or name.startswith(('SM_FirstRooms_Room_', 'SM_FirstRooms_Litter_', 'SM_FirstShell_Siding_', 'SM_FirstShell_House_'))
    if selected and ('--room-only' not in sys.argv or name.startswith('SM_FirstRooms_Room_')):
        bpy.ops.export_scene.fbx(filepath=str(HERE/f'fbx/{name}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF', use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', colors_type='LINEAR')
    box = [[round(f(v[i] for v in V), 3) for i in range(3)] for f in (min, max)]; info[name] = dict(sheet=sheet, tris=sum(len(f) - 2 for f in F), box=box, glow=int(sum(G)))


bpy.ops.wm.read_factory_settings(use_empty=True); (HERE/'fbx').mkdir(exist_ok=True); leaves = {}; safe = None
for lod in range(3):
    seen, bags = {}, {}
    placements = lugar.places(0., 0.)
    # Match the two additional light sources in FirstLamps.
    placements.extend(('OldLamp', x, y, 3., lugar.B, 0, 'in') for x,y in ((2.,4.9),(1.5,1.5)))
    for name, x, y, z, f, a, part, *k in placements:
        if name == 'OldPathSlab': z = -.035  # The game lawn is at zero, not the study's -13 cm.

        if name == 'SmallSafe': safe = [x, y, z]; continue                       # already in the game
        sheet = json.loads((SRC/f'pecas/{name}/prop.json').read_text())['family']
        if name not in seen: seen[name] = read(name, lod)
        if part == 'door':                                                        # hinge at the origin, shut
            bags[f'SM_First{name[3:]}'] = (sheet, [(m, turn(f, a) @ l) for m, l in seen[name]]); leaves[f'SM_First{name[3:]}'] = [x, y, z]; continue
        group = {'out': 'Shell', 'roof': 'Shell', 'litter': 'Litter'}.get(part, 'Rooms')
        w = Matrix.Translation((x, y, z)) @ turn(f, a) @ Matrix.Diagonal((1, k[0] if k else 1, 1, 1))
        if name == 'OldLamp':
            # Keep the worn shade above the third-person camera in these small rooms.
            w = w @ Matrix.Diagonal((.68, .68, .53, 1))
        bags.setdefault(f'SM_First{group}_{sheet[3:]}', (sheet, []))[1].extend((m, w @ l) for m, l in seen[name])
    for name, (sheet, parts) in bags.items(): join(f'{name}_LOD{lod}', parts, sheet)
(HERE/'plan/build.json').write_text(json.dumps(dict(meshes=info, leaves=leaves, safe=safe), indent=1)); print('FIRST_BUILD PASS', {n: v['tris'] for n, v in info.items() if n.endswith('0')})
