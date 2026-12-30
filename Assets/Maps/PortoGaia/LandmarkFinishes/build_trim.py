"""Blender 4.5. Author reversible details in the original landmark frames."""
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trim

ASSETS = HERE.parents[2]
ENV = ASSETS/'Environments'
SOURCES = {
    'Clerigos': ENV/'Clerigos/Clerigos.blend',
    'Cathedral': HERE.parent/'Cathedral/Cathedral.blend',
    'SaoBento': ENV/'SaoBento/SaoBento.blend',
    'Porto09_Hall': HERE.parent/'Porto09/Porto09.blend',
    'PalacioBolsa': HERE.parent/'PalacioBolsa/PalacioBolsa.blend',
    'Carmo': HERE.parent/'Carmo/Carmo.blend',
}
STONE, IRON = trim.MATERIALS


class Detail:
    """Closed lofts following the existing Porto 04 and 13 construction."""
    def __init__(self, lod):
        self.lod = lod
        self.verts, self.faces, self.slots, self.pins = [], [], [], []

    def loft(self, key, rings, closed=False):
        start = len(self.verts)
        n = len(rings[0])
        for row in rings:
            assert len(row) == n
            self.verts.extend(row)
        if not closed:
            self.faces.append(tuple(reversed(range(start, start+n))))
        for step in range(len(rings) if closed else len(rings)-1):
            for i in range(n):
                a = start+step*n+i
                b = start+step*n+(i+1)%n
                offset = n if step+1 < len(rings) else -step*n
                self.faces.append((a, b, b+offset, a+offset))
        if not closed:
            end = len(self.verts)
            self.faces.append(tuple(range(end-n, end)))
        self.slots.extend([key]*(len(self.faces)-len(self.slots)))

    def box(self, key, u, v, z, w, d, h):
        self.levels(key, u, [(v, z-h/2, w, d), (v, z+h/2, w, d)])

    def levels(self, key, u, profile):
        self.loft(key, [[(u+i*w/2, v+j*d/2, z) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]
                        for v, z, w, d in profile])

    def rod(self, points, radius, sides=6):
        # A constant binormal keeps the section from twisting around the bend.
        path = [Vector(p) for p in points]
        closed = (path[-1]-path[0]).length < 1e-6
        if closed:
            path.pop()
        axis = Vector((0,1,0))
        rings = []
        for j, p in enumerate(path):
            prev = path[j-1] if closed else path[max(0,j-1)]
            following = path[(j+1)%len(path)] if closed else path[min(j+1,len(path)-1)]
            tangent = (following-prev).normalized()
            direction = tangent.cross(axis).normalized()
            assert direction.length > .99
            rings.append([p+radius*(axis*math.cos(t) + direction*math.sin(t))
                          for t in (math.tau*i/sides for i in range(sides))])
        self.loft(IRON, rings, closed)

    def channel(self, u, v, z, projection, back):
        """Open stone rain trough with falling bed, drip throat and a corbel."""
        self.pins.append((u, v, z))
        if self.lod == 2:
            self.box(STONE, u, v+projection*.47, z, .39, projection*1.10, .23)
            return
        rows = []
        for y, h, width in ((v-.095, z, .24), (v+projection, z-.085, .186)):
            rows.append([(u+x, y, h+dz) for x, dz in
                         ((-width,.145),(-width,-.06),(-width+.055,-.119),(width-.055,-.119),
                          (width,-.06),(width,.145),(width-.07,.145),(width-.07,-.018),
                          (-width+.07,-.018),(-width+.07,.145))])
        self.loft(STONE, rows)
        self.levels(STONE, u, [(v-back*.5, z-.54, .23, back+.07),
                              (v-back*.5+.14, z-.20, .34, back+.35),
                              (v-back*.5+.16, z-.08, .39, back+.39)])
        if not self.lod:
            self.box(STONE, u, v+projection-.11, z-.202, .287, .065, .061)
            self.box(STONE, u, v-back*.5+.17, z-.231, .39, back+.405, .055)

    def drain(self, u, face, pipe, lip, z):
        """Socketed cast-iron downpipe, eaves hopper, straps and flared foot."""
        self.pins.extend(((u, face, 1.4), (u, lip, z-.08)))
        blocks = max(3, round(z/2.95))
        n = (8,6,4)[self.lod]
        self.rod([(u,pipe,.03),(u,pipe,z-.29)], .072, n)
        self.levels(IRON, u, [(pipe,z-.37,.136,.14), (pipe,z-.19,.339,.244),
                              ((pipe+lip)/2,z-.025,.36,pipe-lip+.282)])
        if self.lod == 2:
            self.box(STONE, u, (face+pipe)/2, .119, .40, pipe-face+.24, .229)
            return
        self.box(IRON, u, (pipe+lip)/2, z-.055, .42, pipe-lip+.317, .069)
        self.box(IRON, u, (pipe+face)/2, .19, .23, pipe-face+.17, .30)
        self.levels(STONE, u, [((face+pipe)/2,.01,.46,pipe-face+.24),
                               ((face+pipe)/2,.16,.46,pipe-face+.24),
                               ((face+pipe)/2,.24,.34,pipe-face+.20)])
        for k in range(blocks):
            h = 1.4 + (z-2.8)*k/(blocks-1)
            self.box(IRON, u, (pipe+face)/2, h, .081, pipe-face+.04, .07)
            self.rod([(u,pipe,h-.044), (u,pipe,h+.044)], .098, n)
            if not self.lod:
                self.box(IRON, u, face+.019, h, .185, .052, .148)
                self.box(IRON, u+.096, pipe, h, .047, .092, .066)
        if not self.lod:
            for h in (.40, .52, z-.44):
                self.rod([(u,pipe,h), (u,pipe,h+.048)], .091, n)

    def shoe(self, u, v, z, width):
        """Rebated plinth on an existing stone pier, flush at the tread."""
        self.pins.append((u, v, z+.10))
        tiers = [(v+.007,z,width,.147), (v+.007,z+.18,width,.147),
                 (v-.01,z+.245,width-.072,.115)]
        if self.lod == 0:
            tiers += [(v-.01,z+.32,width-.072,.115), (v,z+.359,width-.03,.155),
                      (v-.019,z+.41,width-.09,.102)]
        self.levels(STONE, u, tiers)

    def hinge(self, outer, inner, v, z):
        """A narrow strap fixed to the horizontal stile, clear of the pull."""
        self.pins.append((outer, v, z))
        side = 1 if outer > 0 else -1
        x = outer - .13*side
        shape = [(outer,z+.046),(x,z+.046),(inner+.10*side,z+.020),
                 (inner,z),(inner+.10*side,z-.020),(x,z-.046),(outer,z-.046)]
        self.loft(IRON, [[(u, v+y, h) for u, h in shape] for y in (-.009,.028)])
        if not self.lod:
            self.rod([(outer,v+.016,z-.084),(outer,v+.016,z+.084)], .045)
            for t in (.11,.42,.71):
                self.box(IRON, outer+t*(inner-outer), v+.034, z, .036, .020, .034)

    def fan(self, u, v, z, r, half):
        """A smaller concentric arc tied into the existing radial or vertical bars."""
        self.pins.append((u, v, z))
        if self.lod == 2:
            self.box(IRON, u, v+.012, z, .127,.048,.116)
            return
        n = (10 if half else 20) if not self.lod else (6 if half else 10)
        angles = [(math.pi if half else math.tau)*i/n for i in range(n+1)]
        self.rod([(u+r*math.cos(a), v+.012, z+r*math.sin(a)) for a in angles], .023, 4)
        self.box(IRON, u, v+.021, z, .124, .06, .107)
        if not self.lod:
            for s in (-1,1):
                self.rod([(u, v+.034, z),(u+s*r*.924, v+.034, z+r*.383)], .019, 4)
            self.box(IRON, u, v+.063, z, .062, .046, .056)

    def grille(self, u, v, z):
        self.pins.append((u,v,z))
        self.box(IRON, u, v+.009, z, .91, .043, .295)
        if self.lod == 2:
            return
        for sign in (-1,1):
            self.box(STONE, u, v+.017, z+.175*sign, 1.08, .122, .078)
            self.box(STONE, u+.477*sign, v+.019, z, .087, .108, .282)
        if not self.lod:
            for i in range(-4,5):
                self.box(IRON, u+i*.094, v+.045, z, .024,.045,.29)
            self.box(IRON, u, v+.059, z, .915,.032,.021)

    def orient(self, nx, ny):
        # Local U runs along the wall and V points out of its face.
        def direct(p):
            u, v, z = p
            return ny*u+nx*v, -nx*u+ny*v, z
        self.verts = [direct(p) for p in self.verts]
        self.pins = [direct(p) for p in self.pins]


def architecture(name, lod):
    wall = Detail(lod)
    if name == 'Clerigos':
        for s in (-1,1):
            wall.shoe(s*1.26, 12.63, 1.28, .43)
            wall.channel(s*4.37, 13.045, 13.475, .69, .67)
        wall.fan(0., 12.53, 3.96, .72, True)
        wall.orient(1, 0)
    elif name == 'Cathedral':
        for s in (-1,1):
            for offset in (-1.24, 1.24):
                wall.channel(s*6.66+offset, 11.46, 16.06, .91, .28)
            for h in (1.915, 3.875):
                wall.hinge(s*1.39, s*.48, 11.115, h)
        wall.orient(-1, 0)
        # The cathedral source bakes its setback and orientation before FBX.
        def setback(points):
            return [(.94*x,-.94*y-.80,.94*z) for x,y,z in points]
        wall.verts, wall.pins = setback(wall.verts), setback(wall.pins)
    elif name == 'Carmo':
        for s in (-1,1):
            for u in (3.53, 7.73):
                wall.channel(s*u, 14.55, 15.252, .79, .76)
            for h in (1.565,3.155,4.675):
                wall.hinge(s*1.72,s*.50,13.823,h)
        wall.orient(-1, 0)
    elif name == 'SaoBento':
        for s in (-1,1):
            for u in (10.14, 16.66):
                wall.drain(s*u,7.77,7.91,7.98,11.67)
        for j in range(-2,3):
            wall.grille(j*3.8, 6.40, .346)
    elif name == 'Porto09_Hall':
        for s in (-1,1):
            wall.drain(s*15.22,7.455,7.725,7.74,13.12)
            wall.shoe(s*5.77,9.705,.025,.59)
        wall.fan(0.,6.655,3.19,.47,True)
    elif name == 'PalacioBolsa':
        for s in (-1,1):
            wall.channel(s*14.64,7.07,10.185,.68,.39)
            for x in (1.32,3.96):
                wall.shoe(s*x,8.365,.815,.751)
        for x in (-2.64,0.,2.64):
            wall.fan(x,7.926,3.34,.48,False)
    else:
        raise ValueError(name)
    yield wall
    if name in ('Clerigos','Carmo'):
        for side in (-1,1):
            wing = Detail(lod)
            if name == 'Clerigos':
                wing.drain(-8.53*side, 4.70, 4.833, 4.75, 9.48)
            else:
                for x in (-13.03,14.61):
                    wing.drain(side*x, 9.97, 10.079, 9.985, 15.58)
            wing.orient(0, side)
            yield wing


def check_contacts():
    """Use the packed sources as an independent surface test at every fixing."""
    for name, path in SOURCES.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(path)) as (source, target):
            target.objects = [k for k in source.objects if name != 'Porto09_Hall' or
                              k.startswith(('Hall_', 'Joinery_'))]
        polys, coords = [], []
        for o in target.objects:
            if o.type != 'MESH':
                continue
            start = len(coords)
            polys.extend([start+i for i in p.vertices] for p in o.data.polygons)
            for v in o.data.vertices:
                x, y, z = o.matrix_world @ v.co
                coords.append((x, y if name == 'Porto09_Hall' else -y, z))
        tree = BVHTree.FromPolygons(coords, polys)
        errors = [(tree.find_nearest(Vector(p))[3], p) for wall in architecture(name,0) for p in wall.pins]
        print('TRIM ANCHORS', name, len(errors), max(errors))
        assert max(errors)[0] < .012, [e for e in errors if e[0] >= .012]


def material(key):
    label = 'stone' if key == STONE else 'lamp'
    path = ASSETS/'Shared/Materials/Dock07'/label
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = []
    for j, suffix in enumerate(('basecolor','normal','orm')):
        n = nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(str(path/f'{label}_{suffix}.png'))
        n.location = (-900, 360-j*350)
        n.image.colorspace_settings.name = 'Non-Color' if j else 'sRGB'
        maps.append(n.outputs[0])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-470, 0)
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-470, -300)
    link(maps[0], shader.inputs['Base Color'])
    link(maps[1], normal.inputs['Color'])
    link(normal.outputs[0], shader.inputs['Normal'])
    link(maps[2], split.inputs[0])
    link(split.outputs[1], shader.inputs['Roughness'])
    link(split.outputs[2], shader.inputs['Metallic'])
    return m


def export(name, lod, mats, collection):
    vertices, indices, slots = [], [], []
    for wall in architecture(name, lod):
        start = len(vertices)
        vertices.extend(wall.verts)
        indices.extend(tuple(start+i for i in p) for p in wall.faces)
        slots.extend(wall.slots)
    mesh = bpy.data.meshes.new(f'Trim_{name}_LOD{lod}')
    mesh.from_pydata(vertices, [], indices)
    for m in mats.values():
        mesh.materials.append(m)
    for face, key in zip(mesh.polygons,slots):
        face.material_index = list(mats).index(key)
    assert not mesh.validate(), name
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj.hide_viewport = obj.hide_render = lod != 0
    collection.objects.link(obj)
    rows = {key: [] for key in mats}
    uv = mesh.uv_layers.new(name='Metric')
    for face in mesh.polygons:
        assert face.area > 1e-8, (name, face.index)
        key = list(mats)[face.material_index]
        n = face.normal
        t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
        b = n.cross(t)
        span = .80 if key == STONE else 1.
        for index in face.loop_indices:
            p = mesh.vertices[mesh.loops[index].vertex_index].co
            u,v = p.dot(t)/span,p.dot(b)/span
            uv.data[index].uv = (u,v)
            rows[key].extend(round(q,6) for q in (*[k*100 for k in p],*n,u,1-v))
    assert all(rows.values()), (name,lod)
    return rows


def build():
    check_contacts()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    mats = {k: material(k) for k in trim.MATERIALS}
    data = {}
    for i, name in enumerate(trim.HOSTS):
        collection = bpy.data.collections.new(name)
        collection.hide_render = collection.hide_viewport = i != 0
        bpy.context.scene.collection.children.link(collection)
        data[name] = [export(name, lod, mats, collection) for lod in range(3)]
        counts = [sum(len(slot)//24 for slot in level.values()) for level in data[name]]
        print('TRIM TRIANGLES', name, counts)
        assert counts[0] > counts[1] > counts[2] > 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Trim.blend'),compress=True)
    source = json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    (HERE/'Trim.json.gz').write_bytes(gzip.compress(source,mtime=0))


if __name__ == '__main__':
    build()
