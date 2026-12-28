"""Blender: one dressed character to body.npz for cloth_sight.py, and the poses recorded in a match to poses.npz.
blender -b --factory-startup [file.blend] --python-exit-code 1 -P cloth_body.py -- body.npz [--fbx file.fbx] [--cloth Outfit,Jacket] [--skin Skin] [--poses match.npz]
A triangle is cloth or skin when its material or object name contains one of the words. Everything else is "other"."""
import argparse, sys
from pathlib import Path
import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument('out')
p.add_argument('--fbx'), p.add_argument('--poses'), p.add_argument('--cloth', default='Outfit'), p.add_argument('--skin', default='Skin')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
if a.fbx:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(Path(a.fbx).resolve()), use_anim=False, use_image_search=False)
arm, = [o for o in bpy.data.objects if o.type == 'ARMATURE']
names = [b.name for b in arm.data.bones]
V, W, J, T, K, at = [], [], [], [], [], 0
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups and not o.hide_render and not o.name.endswith(('_LOD1', '_LOD2'))]:
    m = o.data
    m.calc_loop_triangles()
    V.append(np.array([o.matrix_world @ v.co for v in m.vertices]))
    w, j = np.zeros((len(m.vertices), 4)), np.zeros((len(m.vertices), 4), int)
    for v in m.vertices:
        g = sorted(((x.weight, names.index(o.vertex_groups[x.group].name)) for x in v.groups if o.vertex_groups[x.group].name in names), reverse=True)[:4]
        for k, (x, b) in enumerate(g):
            w[v.index, k], j[v.index, k] = x, b
    assert w.sum(1).min() > 0, f'{o.name}: points without a bone'
    W.append(w / w.sum(1, keepdims=True)), J.append(j)
    for t in m.loop_triangles:
        label = o.name + ' ' + (m.materials[t.material_index].name if m.materials and m.materials[t.material_index] else '')
        T.append([x + at for x in t.vertices])
        # The material decides first; the object name only when the material says nothing.
        K.append(next((k for text in (label[len(o.name):], o.name) for k, words in ((1, a.cloth), (0, a.skin)) if any(x in text for x in words.split(','))), 2))
    at += len(m.vertices)
V, K = np.concatenate(V), np.array(K)
V = V * (100 if np.ptp(V[:, 2]) < 10 else 1) * [1, -1, 1]
assert (K == 0).any() and (K == 1).any(), 'no skin or no cloth found: check --skin and --cloth'
np.savez(a.out, V=V, W=np.concatenate(W), J=np.concatenate(J), T=np.array(T), K=K, names=np.array(names))
print('CLOTH body', len(V), 'points', {k: int((K == i).sum()) for i, k in enumerate(('skin', 'cloth', 'other'))})
if a.poses:
    z = np.load(Path(__file__).resolve().parents[2] / 'pryors-character/data/poses.npz')
    own, up = [str(n) for n in z['names']], {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
    pick = []
    for n in names:
        while n and n not in own:
            n = up[n]
        pick.append(own.index(n) if n else -1)
    M = np.concatenate([np.swapaxes(z['M'][:, :, :3], 2, 3), z['M'][:, :, 3, :, None]], 3)
    M = np.concatenate([M, np.broadcast_to(np.eye(3, 4), (len(M), 1, 3, 4))], 1)[:, pick]
    np.savez(a.poses, names=np.array(names), tags=z['keys'], M=M)
    print('CLOTH poses', [str(k) for k in z['keys']])
