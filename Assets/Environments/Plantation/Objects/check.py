"""Reads every GLB and FBX again: blender -b --factory-startup --python-exit-code 1 -P check.py -- 0 (even files) and -- 1 (odd files), at the same time."""
import bpy, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; R = json.loads((H/'report.json').read_text()); half = int(sys.argv[-1]); bad = n_ = 0; LAMP = ('Light', 'LightPlus', 'Tripod', 'Process', 'Guns')
for n, r in list(R.items())[half::2]:
    piece, lod = n[13:].split('_LOD'); mats_ = ['M_PlantationProps'] + ['M_PlantationPropsLamp']*(piece in LAMP and not (piece == 'Process' and lod == '2'))
    for f in (H/f'{n}.glb', H/f'fbx/{n}.fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True); (bpy.ops.import_scene.gltf if f.suffix == '.glb' else bpy.ops.import_scene.fbx)(filepath=str(f)); o = [k for k in bpy.data.objects if k.type == 'MESH']; me = o[0].data; me.calc_loop_triangles(); P = [(o[0].matrix_world @ v.co)*100 for v in me.vertices]; lo = [min(p[k] for p in P) for k in range(3)]; size = [max(p[k] for p in P) - lo[k] for k in range(3)]
        why = [w for w, k in dict(mesh=len(o) == 1, triangles=len(me.loop_triangles) == r['triangles'], place=all(abs(a - b) < .15 for a, b in zip(lo, r['low'])), size=all(abs(a - b) < .15 for a, b in zip(size, r['cm'])), old_size=all(abs(a - b) < 3.2 for a, b in zip(r['cm'], r['old_cm'])), materials=[m.name.split('.')[0] for m in me.materials] == mats_, uv=len(me.uv_layers) == 1 and not r['uv_out'], empty=not r['empty'], lighter=r['triangles'] < r['old_triangles']).items() if not k]
        n_ += 1; bad += bool(why); why and print('BAD', f.name, why, size, [m.name for m in me.materials])
print('CHECK', n_, 'files,', bad, 'bad')
