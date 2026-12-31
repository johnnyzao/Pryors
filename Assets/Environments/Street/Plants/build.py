"""The tree, cypress and hedge of the street, look A chosen by the player, in three levels each.

blender -b --factory-startup --python-exit-code 1 -P build.py. Writes fbx/ and Plants.blend. Metres, pivot on the floor.
Solid crowns with painted leaves: nothing is cut out, so they cost what their few triangles cost.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

D = Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
for name in ('Leaf', 'Pine', 'Bark'):
    m = bpy.data.materials.new('M_Plant_'+name)
    m.use_nodes = True
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(str(D/f'T_Plant_{name}.png'))
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = .85
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])


def facing(p):
    return sum((p[i].cross(p[(i+1) % len(p)]) for i in range(len(p))), Vector())


class Piece:
    def __init__(self, mats):
        self.mats, self.v, self.f, self.uv, self.n, self.m = mats, [], [], [], [], []

    def face(self, points, uvs, normals, mat):
        k = len(self.v)
        self.v += points
        self.n += normals
        self.uv += uvs
        self.f.append(tuple(range(k, k+len(points))))
        self.m.append(self.mats.index(mat))

    def solid(self, verts, faces, mat, size, soft, keep=None):
        """Leaves laid on each face from its nearest side, with normals that round the whole shape."""
        for f in faces:
            p = [verts[i] for i in f]
            if keep and not keep(sum(p, Vector())/len(p)):
                continue
            n = facing(p)
            k = max(range(3), key=lambda i: abs(n[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][k]
            self.face(p, [(q[a]/size, q[b]/size) for q in p], [soft(q) for q in p], mat)

    def limb(self, a, b, ra, rb, sides):
        axis = (b-a).normalized()
        x = axis.cross(Vector((.3, 1, .1))).normalized()
        y = axis.cross(x)
        way = [x*math.cos(i*math.tau/sides)+y*math.sin(i*math.tau/sides) for i in range(sides+1)]
        for i in range(sides):
            u, w, h = i/sides, (i+1)/sides, (b-a).length
            self.face([a+way[i]*ra, a+way[i+1]*ra, b+way[i+1]*rb, b+way[i]*rb], [(u, 0), (w, 0), (w, h), (u, h)],
                      [way[i], way[i+1], way[i+1], way[i]], 'Bark')

    def export(self, name):
        me = bpy.data.meshes.new(name)
        # Half a turn, so the front of Blender is the front of Unreal, as in the other pieces.
        me.from_pydata([(-v.x, -v.y, v.z) for v in self.v], [], self.f)
        layer = me.uv_layers.new(name='UVMap')
        for i, c in enumerate(self.uv):
            layer.data[i].uv = c
        for m in self.mats:
            me.materials.append(bpy.data.materials['M_Plant_'+m])
        for p, k in zip(me.polygons, self.m):
            p.material_index, p.use_smooth = k, True
        me.normals_split_custom_set([(-n.x, -n.y, n.z) for n in self.n])
        o = bpy.data.objects.new(name, me)
        if name.startswith(("SM_Tree_", "SM_Cypress_")):
            import sys
            sys.dont_write_bytecode = True
            sys.path.insert(0, str(D.parents[1] / "Pipas/TreesV2"))
            from wood import grow
            grow(o, name.split("_")[1].lower(), int(name[-1]), "Plants")
        S.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(D/f'fbx/{name}.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='OFF',
                                 use_tspace=False, add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE')
        return sum(len(f.vertices)-2 for f in me.polygons)


def ico(level):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=level, radius=1)
    out = [x.co.copy() for x in b.verts], [[q.index for q in x.verts] for x in b.faces]
    b.free()
    return out


LUMPS = [(0, 0, 3.55, 1.35, 1.05), (1.0, .35, 2.95, 1.0, .8), (-.95, -.3, 3.05, 1.05, .85), (.15, -1.0, 2.9, .95, .78), (-.2, .95, 2.95, .95, .8)]


def tree(lod):
    P = Piece(['Bark', 'Leaf'])
    fork = Vector((.06, .03, 1.75))
    P.limb(Vector((0, 0, -.1)), fork if lod < 2 else Vector((0, 0, 2.7)), .19, .12, (7, 5, 3)[lod])
    if lod < 2:
        P.limb(fork, Vector((0, 0, 3.3)), .1, .05, (4, 3)[lod])
    if lod == 0:
        for x, y, z, *_ in LUMPS[1:]:
            P.limb(fork, Vector((x*.7, y*.7, z-.1)), .085, .04, 4)
    # Fewer faces cut the corners of a ball, so the far levels start a little larger.
    grow = (1, 1.05, 1.12)[lod]
    v, f = ico((2, 1, 1)[lod])
    lumps = LUMPS if lod < 2 else [(0, 0, 3.5, 1.35, 1.05), (.95, -.35, 2.95, 1.05, .85), (-.9, .3, 3.0, 1.1, .85)]
    for k, (x, y, z, w, h) in enumerate(lumps):
        c = Vector((x, y, z))
        bump = lambda q: c+Vector((q.x*w, q.y*w, q.z*h))*grow*(1+.3*noise.noise(q*2.1+Vector((k*7, 0, 1))))

        def open_air(m):
            return all(Vector(o[:3]) == c or ((m.x-o[0])/o[3])**2+((m.y-o[1])/o[3])**2+((m.z-o[2])/o[4])**2 >= .36 for o in lumps)
        P.solid([bump(q) for q in v], f, 'Leaf', 1.3, lambda q: (q-c).normalized(), open_air)
    return P


def cypress(lod):
    P = Piece(['Bark', 'Pine'])
    P.limb(Vector((0, 0, -.1)), Vector((0, 0, .8)), .14, .12, (6, 4, 3)[lod])
    rings = [(.4, .22), (.8, .6), (1.6, .8), (2.8, .82), (4.1, .66), (5.4, .42), (6.4, .18), (7, .02)]
    rings = (rings, [rings[i] for i in (0, 1, 3, 5, 7)], [rings[i] for i in (0, 2, 4, 7)])[lod]
    sides, grow = (12, 8, 5)[lod], (1, 1.03, 1.1)[lod]
    v = [Vector((math.cos((i+.5*(j % 2))*math.tau/sides), math.sin((i+.5*(j % 2))*math.tau/sides), 0))*q*grow
         * (1+.2*noise.noise(Vector((i*3.1, z*.9, 2))))+Vector((0, 0, z)) for j, (z, q) in enumerate(rings) for i in range(sides)]
    f = []
    for j in range(len(rings)-1):
        for i in range(sides):
            a, b, c, d = j*sides+i, j*sides+(i+1) % sides, (j+1)*sides+i, (j+1)*sides+(i+1) % sides
            f += [(a, b, c), (b, d, c)] if j % 2 == 0 else [(a, b, d), (a, d, c)]
    P.solid(v, f, 'Pine', 1.1, lambda q: Vector((q.x, q.y, .25)).normalized())
    return P


LONG, WIDE, HIGH = 8., .8, 2.1


def hedge(lod):
    P = Piece(['Leaf'])
    nx, W, H, bend = (16, 5, 1)[lod], WIDE/2, HIGH, (.3, .24, 0)[lod]
    section = [(-W, 0), (-W, H*.5), (-W, H-.2), (-W+.16, H), (W-.16, H), (W, H-.2), (W, H*.5), (W, 0)]
    if lod: section = [section[i] for i in (0, 2, 3, 4, 5, 7)]
    if lod == 2: section = [(-W, 0), (-W, H), (W, H), (W, 0)]

    def point(i, j):
        x = -LONG/2+LONG*i/nx
        y, z = section[j]
        return Vector((x, y*(1+bend*noise.noise(Vector((x*1.4, y*3, z*1.5+3)))), z*(1+.2*bend*noise.noise(Vector((x*1.7, y*2, 9))))))
    side = lambda q: Vector((0, q.y*1.6, max(0, q.z-H*.55))).normalized() if abs(q.y) > .01 else Vector((0, 0, 1))
    k = len(section)
    v = [point(i, j) for i in range(nx+1) for j in range(k)]
    P.solid(v, [(i*k+j, (i+1)*k+j, (i+1)*k+j+1, i*k+j+1) for i in range(nx) for j in range(k-1)], 'Leaf', 1.3, side)
    for e, s in ((0, -1), (nx, 1)):
        P.solid(v, [tuple(e*k+j for j in (range(k) if s < 0 else reversed(range(k))))], 'Leaf', 1.3, lambda q: Vector((s, 0, .2)).normalized())
    return P


out = {}
for name, make in (('Tree', tree), ('Cypress', cypress), ('Hedge', hedge)):
    for lod in range(3):
        P = make(lod)
        out[f'SM_{name}_L{lod}'] = P.export(f'SM_{name}_L{lod}')
        wrong = 0
        for f in P.f:
            wrong += facing([P.v[i] for i in f]).dot(sum((P.n[i] for i in f), Vector())) <= 0
        size = [max(q[i] for q in P.v)-min(q[i] for q in P.v) for i in range(3)]
        print(f'PLANT {name} L{lod} triangles={out[f"SM_{name}_L{lod}"]} size={size[0]:.2f}x{size[1]:.2f}x{size[2]:.2f} inside_out={wrong}')
        assert not wrong, name
(D/'fbx/triangles.json').write_text(json.dumps(out, indent=1))
for i, o in enumerate(S.objects):
    o.location = ((i//3)*10, (i % 3)*7, 0)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Plants.blend'), compress=True, relative_remap=True)
