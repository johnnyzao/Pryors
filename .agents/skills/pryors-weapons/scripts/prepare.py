"""Reads an approved HD weapon once. blender -b --factory-startup -P prepare.py -- <HD .blend> <weapon folder> <+x|-x>
The last word is where the barrel points in that .blend (see finish_<W>_hd.py). Nothing is written over the source.
src/<W>_HD.blend: copy with the barrel on -X, as bake.py and views.py expect it.
src/<object>.npz: vertices, triangles and normals in weapon space (cm, muzzle +X, Z up, origin in the palm)."""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix
hd, W, way = sys.argv[sys.argv.index('--') + 1:][:3]
assert way in ('+x', '-x')
W = os.path.abspath(W); os.makedirs(W + '/src', exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(hd))
bpy.ops.file.make_paths_absolute()
turn = Matrix.Rotation(math.pi, 4, 'Z') if way == '+x' else Matrix.Identity(4)
lo, hi = [], []
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    if len(o.data.polygons) < 100: print('LEFT OUT', o.name, len(o.data.polygons)); continue
    M = turn @ o.matrix_world; o.parent = None
    if o.data.users > 1: o.data = o.data.copy()
    o.data.transform(M); o.matrix_world = Matrix.Identity(4)
    m = o.data; m.calc_loop_triangles()
    v = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('co', v)
    n = np.empty(len(m.vertices) * 3, 'f4'); m.vertices.foreach_get('normal', n)
    t = np.empty(len(m.loop_triangles) * 3, 'i4'); m.loop_triangles.foreach_get('vertices', t)
    v = (v.reshape(-1, 3) * (-100, -100, 100)).astype('f4'); n = (n.reshape(-1, 3) * (-1, -1, 1)).astype('f4')
    np.savez(f'{W}/src/{o.name}.npz', v=v, t=t.reshape(-1, 3), n=n); lo.append(v.min(0)); hi.append(v.max(0))
    print('PIECE', o.name, len(t) // 3, 'tris', v.min(0).round(2), v.max(0).round(2))
print('BOX', np.min(lo, 0).round(2), np.max(hi, 0).round(2), '<- must match the box of the weapon in the game')
bpy.ops.wm.save_as_mainfile(filepath=f'{W}/src/{os.path.basename(W)}_HD.blend', copy=True)
