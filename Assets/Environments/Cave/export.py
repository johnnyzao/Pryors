"""The approved models of the basement as FBX. blender -b --factory-startup --python-exit-code 1 -P export.py
Reads the GLB of the study in output/cave, writes models/ and models/models.json with the triangles and the size in the game.
The GLB holds Unreal (-x, y, z)/100: half a turn gives what the FBX import of Unreal expects."""
import json
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[2] / 'output/cave'
report = {}
for folder, family in (('sala', 'CaveRoom'), ('porta', 'CaveDoor'), ('viver', 'CaveHome'), ('trabalho', 'CaveWork')):
    for first in sorted((STUDY / folder).glob('SM_*_LOD0.glb')):
        name, tris = first.stem[:-5], []
        for lod in range(3):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(first.with_name(f'{name}_LOD{lod}.glb')))
            points, faces, normals, layers, flat = [], [], [], {}, 0
            for o in [o for o in bpy.data.objects if o.type == 'MESH']:
                me, w = o.data, o.matrix_world
                turn = w.to_3x3().inverted().transposed()
                for p in me.polygons:
                    corner = [w @ me.vertices[v].co for v in p.vertices]
                    if any((corner[k] - corner[k - 1]).length < 2e-6 for k in range(len(corner))):
                        flat += 1                        # a face without area, at the closed end of a round part
                        continue
                    faces.append(list(range(len(points), len(points) + len(p.vertices))))
                    for i in p.loop_indices:
                        q, n = w @ me.vertices[me.loops[i].vertex_index].co, (turn @ me.corner_normals[i].vector).normalized()
                        points.append((-q.x, -q.y, q.z))
                        normals.append((-n.x, -n.y, n.z))
                        for k, layer in enumerate(me.uv_layers): layers.setdefault(k, []).append(layer.data[i].uv.copy())
            assert len(layers) == (2 if family == 'CaveRoom' else 1) and all(len(v) == len(points) for v in layers.values()), (name, lod)
            me = bpy.data.meshes.new(name)
            me.from_pydata(points, [], faces)
            me.materials.append(bpy.data.materials.new('M_' + family))
            for k, uvs in layers.items():
                layer = me.uv_layers.new(name=('UVMap', 'Light')[k])
                for i, uv in enumerate(uvs): layer.data[i].uv = uv
            for p in me.polygons: p.use_smooth = True
            me.normals_split_custom_set(normals)
            o = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(o)
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.export_scene.fbx(filepath=str(HERE / f'models/{name}_L{lod}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF',
                                     use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE')
            tris.append(sum(len(f) - 2 for f in faces))
            if flat: print('FLAT', name, lod, flat)
            if not lod:
                u = [(p[0]*100, -p[1]*100, p[2]*100) for p in points]
                size = [[round(f(p[i] for p in u), 2) for i in range(3)] for f in (min, max)]
        report[name] = dict(family=family, tris=tris, low=size[0], high=size[1])
(HERE / 'models/models.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
print('CAVE_EXPORT DONE', len(report))
