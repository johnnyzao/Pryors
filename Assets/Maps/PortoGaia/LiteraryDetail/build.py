"""Blender background authoring for the two Porto street fronts, local UE centimetres."""
import bpy
import bmesh
import gzip
import json
import math
import sys
from math import cos, sin, tau, pi
from mathutils import Vector
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import detail_literary as detail


def material(key):
    """The source file references the same tile sets as the runtime materials."""
    stone = key in ('Quoin', 'Basalt')
    tile = 'stone' if stone else 'lamp'
    obj = bpy.data.materials.new(key)
    obj.use_nodes = True
    tree = obj.node_tree
    bs = tree.nodes.get('Principled BSDF')
    link = tree.links.new
    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x, y
        return n
    def sample(suffix, y):
        tex = node('TexImage', -970, y)
        path = ROOT/'Assets/Shared/Materials/Dock07'/tile/(tile+'_'+suffix+'.png')
        tex.image = bpy.data.images.load(str(path), check_existing=True)
        if suffix != 'basecolor':
            tex.image.colorspace_settings.name = 'Non-Color'
        return tex.outputs[0]
    # Blender proxy tints only. The shared Unreal shaders supply positional wear.
    mix = node('MixRGB', -410, 470)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.
    tint = {'Quoin': (.86,.87,.88), 'Basalt': (.41,.44,.47),
            'Iron': (1.3,1.,.92), 'Bronze': (3.2,2.1,1.42)}[key]
    mix.inputs[2].default_value = (*tint, 1)
    link(sample('basecolor', 530), mix.inputs[1])
    link(mix.outputs[0], bs.inputs['Base Color'])
    split = node('SeparateColor', -400, 50)
    link(sample('orm', 120), split.inputs[0])
    link(split.outputs[1], bs.inputs['Roughness'])
    link(split.outputs[2], bs.inputs['Metallic'])
    normal = node('NormalMap', -370, -300)
    link(sample('normal', -260), normal.inputs[1])
    link(normal.outputs[0], bs.inputs['Normal'])
    return obj


class Front:
    """Profile sweeps. U runs across the elevation, D projects towards the pavement."""
    def __init__(self, name, lod):
        self.name, self.lod = name, lod
        self.slots = list(detail.SLOTS[name])
        self.verts, self.faces, self.indices = [], [], []
        self.groups = {}
        self.front = False

    def group(self, label):
        self.groups[label] = len(self.verts)

    def point(self, u, d, z):
        if self.name == 'Bookshop':
            return (u-212.5, d, z)
        return (-1250-d, u, z) if self.front else (u, 600+d, z)

    def sweep(self, key, ribs, closed=False):
        k, n = len(ribs[0]), len(ribs)
        start = len(self.verts)
        for rib in ribs:
            assert len(rib) == k
            self.verts.extend(self.point(*p) for p in rib)
        old = len(self.faces)
        for i in range(n if closed else n-1):
            a, b = start+i*k, start+((i+1) % n)*k
            for j in range(k):
                h = (j+1) % k
                self.faces.append((a+j, a+h, b+h, b+j))
        if not closed:
            self.faces.extend([tuple(range(start,start+k)), tuple(range(start+(n-1)*k,start+n*k))])
        self.indices.extend([self.slots.index(key)]*(len(self.faces)-old))

    def band(self, key, a, b, back, profile):
        # A continuous section, including the throat below a drip edge.
        section = [(back,profile[0][0])] + [(d,z) for z,d in profile] + [(back,profile[-1][0])]
        self.sweep(key, [[(x,d,z) for d,z in section] for x in (a,b)])

    def box(self, key, a, b, d, e, z, t):
        assert min(b-a,e-d,t-z) > .01
        self.band(key, a,b,d, [(z,e),(t,e)])

    def post(self, key, x, d, rings, sides=8):
        angles = [tau*i/sides for i in range(sides)]
        self.sweep(key, [[(x+r*cos(a), d+r*sin(a), z) for a in angles] for z,r in rings])

    def boss(self, key, x, d, z, r, depth, sides=6):
        self.sweep(key, [[(x+radius*cos(tau*j/sides), y, z+radius*sin(tau*j/sides))
                          for j in range(sides)] for y,radius in ((d,r),(d+depth,r*.73))])

    def bar(self, key, pts, d, e, width, closed=False):
        """One ribbon around a curve. The section follows the tangent bisector."""
        ribs = []
        for i, (x,z) in enumerate(pts):
            prev = pts[i-1] if i or closed else (x,z)
            nxt = pts[(i+1)%len(pts)] if closed or i+1<len(pts) else (x,z)
            a,b = nxt[0]-prev[0],nxt[1]-prev[1]
            r = width*.5/math.hypot(a,b)
            u,v = -b*r, a*r
            ribs.append([(x+u,d,z+v),(x-u,d,z-v),(x-u,e,z-v),(x+u,e,z+v)])
        self.sweep(key, ribs, closed)

    def dressed(self, key, a, b, d, e, low, high, cut=1.5, chip=0):
        """Dressed front arrises with different spalls at exposed corners."""
        def section(v, c, nick):
            x,y = a+c, b-c
            z,t = low+c, high-c
            return [(x+2+nick,v,z),(y-2,v,z),(y,v,z+2),(y,v,t-2),
                    (y-2,v,t),(x+2,v,t),(x,v,t-2),(x,v,z+2+nick*.65)]
        self.sweep(key,[section(d,0,0),section(e-cut,0,0),section(e,cut,chip)])

    def mesh(self, mats):
        mesh = bpy.data.meshes.new(f'SM_Literary{self.name}_LOD{self.lod}')
        mesh.from_pydata([tuple(q*.01 for q in p) for p in self.verts], [], self.faces)
        assert not mesh.validate(), mesh.name
        for key in self.slots:
            mesh.materials.append(mats[key])
        for p,index in zip(mesh.polygons, self.indices):
            p.material_index = index
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold for e in bm.edges)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert all(e.is_contiguous for e in bm.edges)
        assert all(f.calc_area() > 1e-8 for f in bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.hide_render = obj.hide_viewport = self.lod != 0
        starts = list(self.groups.values())+[len(mesh.vertices)]
        for label,lo,hi in zip(self.groups, starts, starts[1:]):
            if hi > lo:
                obj.vertex_groups.new(name=label).add(list(range(lo,hi)),1.,'REPLACE')
        uv = mesh.uv_layers.new(name='Metric')
        for p in mesh.polygons:
            key = self.slots[p.material_index]
            n = p.normal
            u = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
            v = n.cross(u)
            span = .8 if key in ('Quoin','Basalt') else 1.
            for i in p.loop_indices:
                a = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (a.dot(u)/span, a.dot(v)/span)
        mesh.calc_tangents()
        assert all(l.tangent.length > .98 for l in mesh.loops)
        return obj


def buffers(obj):
    m = obj.data
    rows = {mat.name: [] for mat in m.materials}
    uv = m.uv_layers[0]
    for tri in m.loop_triangles:
        for i in tri.loops:
            v = m.vertices[m.loops[i].vertex_index].co
            u,t = uv.data[i].uv
            rows[m.materials[tri.material_index].name].extend(
                [round(x*100,4) for x in v]+[round(x,6) for x in (*tri.normal,u,1-t)])
    assert all(rows.values()), m.name
    return rows


Q, I, B, D = 'Quoin', 'Iron', 'Bronze', 'Basalt'


def vent(f, u, d, z, width, stone):
    """A recessed grille within a frame on the solid plinth. No opening in the wall."""
    a,b = u-width/2, u+width/2
    f.box(I, a,b,d-1,d+2,z-12,z+12)
    if f.lod < 2:
        for x in (a,b):
            f.box(stone,x-2.7,x+2.7,d-1.6,d+6,z-13,z+13)
        for h in (z-14,z+14):
            f.band(stone,a-4,b+4,d-1.4,[(h-2.5,d+6),(h+1,d+7),(h+2.5,d+4)])
        for j in range(1,8):
            x = a+j*width/8
            f.box(I,x-1.2,x+1.2,d+1,d+5,z-12.5,z+12.5)
        if not f.lod:
            for h in (z-8,z+8):
                f.box(I,a+2,b-2,d+2.8,d+5.8,h-1.3,h+1.3)
                for x in (a+5,b-5):
                    f.boss(I,x,d+5,h,1.35,1.8)


def shop(f):
    f.group('Continuous drip')
    f.band(Q,-655,655,987,[(405,994),(412,994),(416,997),(421,997),(426,991)])
    if f.lod < 2:
        # Cast scrolls on the solid timber header, above the clear opening.
        for side in (-1,1):
            curve = [(2,366),(18,372),(28,382),(45,387),(60,383),(74,371),
                     (87,366),(97,370),(98,378),(93,382),(87,380)]
            f.bar(B,[(side*x,z) for x,z in curve],977,985,4.4)
            if not f.lod:
                f.bar(B,[(side*x,z) for x,z in [(26,380),(40,373),(44,363),(39,355),
                       (31,355),(27,360),(31,364)]],977.5,986,3.8)
                f.boss(B,side*87,978,380,4,9)
        f.boss(B,0,981,369,10,7,8)
        f.boss(I,0,987,369,4.8,4,8)
    for sign in (-1,1):
        def span(a,b):
            return sorted((sign*a,sign*b))
        f.group(f'Granite sill {sign}')
        for a,b in [(151,374),(406,622)]:
            x,y = span(a,b)
            f.band(Q,x,y,972,[(53,979),(60,982),(63,988),(67,988),(73,978)])
            if f.lod < 2:
                for i in range(3):
                    t = (y-x)/3
                    f.dressed(Q,x+i*t+.5,x+(i+1)*t-.5,972,979,10,52,1.8,
                              (0,0,4,0,1)[(i+sign+int(a))%5])
        x,y = span(128,658)
        f.band(Q,x,y,973,[(-2,988),(6,988),(11,981)])
        for x in (260,514):
            f.group(f'Air grille {sign*x}')
            vent(f,sign*x,978 if f.lod<2 else 974,33,78,Q)
        for centre in (138,390,638):
            f.group(f'Engaged shaft {sign*centre}')
            x = sign*centre
            if f.lod == 2:
                f.box(Q,x-9,x+9,984,994,4,332)
                continue
            # Keep all material beyond the existing inner reveal at +/- 118.
            rings = [(2,12),(51,12),(60,10),(80,12),(86,8),(290,8),(310,12),(328,12)]
            if not f.lod:
                rings = [(-.5,13),(13,13),(19,11),(54,11),(62,14),(70,13),(74,11),
                         (79,13),(84,13),(92,8),(287,8),(290,10),(296,10),(300,8),
                         (314,14),(324,14),(329,12)]
            f.post(Q,x,984,rings,8 if not f.lod else 6)
            if not f.lod:
                for s in (-1,1):
                    f.post(Q,x+s*9.2,985,[(84,4.6),(95,3.8),(289,3.8),(307,5.6)],6)
                f.post(B,x,984,[(90,10.4),(94,10.4)],8)
                for z in (36,316):
                    f.boss(B,x,992,z,5.8,7.2,8)
        for x in (260,514):
            u = sign*x
            f.group(f'Paired lancets {u}')
            if f.lod < 2:
                # The existing walnut transom tops out at z=232. A second,
                # narrower pair of cusps opens into the plaster arch above.
                for side in (-1,1):
                    arc = [(0,228),(0,246),(5,264),(17,280),(35,294),(51,306),
                           (67,294),(85,280),(97,264),(102,246),(102,228)]
                    if f.lod:
                        arc = [arc[i] for i in (0,2,5,8,10)]
                    f.bar(I,[(u+side*(2.2+x*.98),z) for x,z in arc],966,974,3.9)
                    if not f.lod:
                        for k in (-1,1):
                            f.bar(I,[(u+side*(51+k*x),z) for x,z in
                                [(46,264),(31,261),(21,265),(18,273),(21,281)]],970,975.5,3)
                        f.boss(B,u+side*51,970,303,5.2,6)
                f.boss(I,u,967,227,11.4,8,8)
                f.boss(B,u,974,227,5.2,4,8)
                count = 16 if not f.lod else 10
                f.bar(I,[(u+19*cos(tau*j/count),306+19*sin(tau*j/count))
                         for j in range(count)],966,975,4,True)
                if not f.lod:
                    f.bar(B,[(u+11*cos(pi*j/2),306+16*sin(pi*j/2))
                             for j in range(4)],971,977,3.6,True)
            f.group(f'Carved apex {u}')
            f.sweep(Q,[[(u-r,975,z),(u+r,975,z),(u+r,d,z),(u-r,d,z)]
                       for z,r,d in [(348,6,988),(365,13,995),(380,12,990)]])
            f.boss(B,u,990,365,7.4,6,8 if not f.lod else 5)
            # Ogee corbels only on the solid lintel, between the original
            # brass struts. Keep the door and the full height of its reveal.
            for offset in ((184,305) if x==260 else (475,592)):
                p = sign*offset
                f.band(Q,p-7,p+7,976,[(374,980),(392,986),(400,994),(410,992)])
                if not f.lod:
                    f.boss(B,p,981,388,4,7)
        # The closed street wings have different widths and window counts.
        a,b = (-1487.5,-660) if sign<0 else (660,1912.5)
        count = round((b-a)/230)
        for j in range(count):
            u = a+(j+.5)*(b-a)/count
            f.group(f'Wing {sign} bay {j}')
            f.band(Q,u-77,u+77,949,[(292,974),(299,979),(304,979),(310,970)])
            if f.lod < 2:
                f.sweep(Q,[[(u-r,948,z),(u+r,948,z),(u+r,d,z),(u-r,d,z)]
                           for z,r,d in [(288,8,979),(313,13,982)]])
                if j in ((1,) if sign<0 else (1,4)):
                    vent(f,u,962,50,73,Q)
                if not f.lod:
                    for side in (-1,1):
                        t = u+side*53
                        f.band(Q,t-6,t+6,949,[(62,965),(76,969),(83,980),(88,981)])


def portal(f, a, b, top, main):
    centre = (a+b)/2
    for u in (a,b):
        f.group(f'Portal jamb {u}')
        # Stay inside the existing granite jamb. The door furniture stops at D=19.
        f.band(D,u-10.5,u+10.5,22,[(16,32),(37,32),(42,28),(56,29),(61,25)])
        f.band(D,u-10.5,u+10.5,22,[(top-34,26),(top-22,29),(top-14,35),(top-2,35)])
        if f.lod < 2:
            # A half column seats 1 cm into the existing 24 cm granite,
            # keeping even the hidden back outside the hardware envelope.
            n = 6 if not f.lod else 4
            f.sweep(Q,[[(u+r*cos(pi*j/n),23+r*sin(pi*j/n),z) for j in range(n+1)]
                       for z,r in [(55,6.6),(65,5.3),(top-37,5.3),(top-27,7.8)]])
            if not f.lod:
                for s in (-1,1):
                    f.box(D,u+s*8-1.6,u+s*8+1.6,22.5,27.8,58,top-24)
                for z in (51,top-24):
                    f.band(Q,u-10,u+10,23.5,[(z-2,31),(z+2,31)])
                f.boss(D,u,33,top-9,5.7,5.1,8)
    f.group(f'Portal hood {centre}')
    f.band(D,a-27,b+27,26,[(top+16,31),(top+19,37),(top+24,40),(top+28,40),(top+30,35)])
    if f.lod < 2:
        f.band(Q,a-16,b+16,27,[(top+1,31),(top+6,30)])
        for k in (-1,1):
            t = centre+k*(b-a)*.32
            f.band(D,t-8,t+8,26.8,[(top+2,29),(top+13,36),(top+19,35)])
    if not main:
        return
    # The source pediment ends above the lintel. Join its feet back to the
    # cornice and stop the rolled mouldings either side of the carved key.
    for sign in (-1,1):
        m = centre+sign*132
        f.band(D,m-10,m+10,24,[(480,37),(491,36),(502,32),(518,34)])
        n = (11,7,4)[f.lod]
        angles = [.35+(1.46-.35)*i/n for i in range(n+1)]
        f.bar(D,[(centre+sign*148*cos(t),481+93*sin(t)) for t in angles],29,38,8)
        if f.lod < 2:
            f.bar(Q,[(centre+sign*138*cos(t),481+84*sin(t)) for t in angles],30,36,4)
        if not f.lod:
            f.bar(D,[(m+sign*x,z) for x,z in [(7,509),(12,504),(11,497),
                  (5,493),(-3,493),(-8,497),(-8,502),(-5,505),(-1,504)]],32,39,4.2)
            for t in (.63,1.04):
                p = centre+sign*142*cos(t)
                z = 481+88*sin(t)
                f.bar(D,[(p-sign*8*cos(t),z-8*sin(t)),(p+sign*8*cos(t),z+8*sin(t))],
                      30,40,9)
    f.group('Fluted key')
    f.sweep(D,[[(centre-r,29,z),(centre+r,29,z),(centre+r,d,z),(centre-r,d,z)]
               for z,r,d in [(542,9,38),(564,17,42),(575,17,42)]])
    if f.lod<2:
        for i in range(-2,3):
            f.bar(Q,[(centre+2.6*i,548),(centre+6.6*i,570-abs(i))],37,44,3.8)
        f.boss(D,centre,36,547,7,10,8)


def pipe(f, u):
    """The host supplies the riser and straps. Model only a socket and shoe."""
    if f.lod:
        return
    f.group(f'Cast shoe {u}')
    # A kick-out from the existing 6 cm radius drain to a matching stone socket.
    f.band(D,u-11,u+11,19,[(2,31),(16,31),(20,28)])
    f.post(I,u,24,[(7,7.5),(15,7.5),(19,6.8),(31,6.8),(33,8.5),(38,8.5),(40,6.5)],10)
    f.box(I,u-9,u+9,20,31.8,24,29)
    for s in (-1,1):
        f.boss(I,u+s*6.8,31,26.5,1.5,2.1)
    f.boss(I,u,30,10,5.7,3.5,10)
    for i in (-1,0,1):
        f.box(I,u+i*2.2-.5,u+i*2.2+.5,32,34.4,6.8,13.2)


def sacristy(f):
    f.group('Sacristy guard')
    u = 1055
    for z in (280,414):
        f.band(D,u-62,u+62,22,[(z-6,29),(z+1,29),(z+5,25)])
    for i in range(-3,4):
        x = u+13*i
        f.box(I,x-1.4,x+1.4,13,16,283,409)
        if not f.lod:
            for z in (319,378):
                f.post(I,x,14.4,[(z-7,1.9),(z-3,3.5),(z+3,3.5),(z+7,1.9)],4)
    if f.lod<2:
        for z in (319,378):
            f.box(I,u-55,u+55,15,19,z-2.2,z+2.2)
            for side in (-1,1):
                f.boss(I,u+side*53,17,z,3.7,4)
        if not f.lod:
            for side in (-1,1):
                f.bar(I,[(u+side*x,z) for x,z in [(0,330),(9,335),(17,345),
                      (20,354),(18,362),(12,365),(7,362),(7,357),(10,355)]],16,20,2.6)
            f.boss(I,u,15,331,4,6)


def chapel(f):
    f.front = True
    portal(f,-511,-336,342,False)
    portal(f,37,274,451,True)
    f.group('Tower pier')
    for h in (30,111,276,457):
        f.band(D,-224,-174,18,[(h-10,23),(h-6,27),(h+3,27),(h+9,21)])
    for a,b in [(-325,-225),(-173,25),(286,545),(-588,-524)]:
        f.band(D,a,b,10,[(16,18),(26,18),(32,13)])
        f.band(D,a,b,10,[(105,15),(111,19),(115,19),(120,14)])
    f.front = False
    f.group('Nave base')
    # Both cappings stop at the projecting corner stones. The uppermost point
    # is below the first visible tile joint (122 cm).
    for a,b in [(-1195,365),(475,1194)]:
        f.band(D,a,b,10,[(3,18),(15,18),(20,16),(24,12)])
        f.band(Q,a,b,10,[(97,15),(101,18),(103,18),(106,21),(111,21),(117,18),(120,16)])
        if f.lod == 0:
            # Alternate the bond at the lower course. Each front arris can
            # lose a little more material near the pavement than at the top.
            for row,(lo,hi) in enumerate([(23,58),(59,97)]):
                edges = [a]+list(range(a+(63 if row else 111),b-52,109))+[b]
                for i,(l,r) in enumerate(zip(edges,edges[1:])):
                    nick = (0,0,2,1,0,4,0,0,6,0,1)[i%11] if not row else 0
                    f.dressed(D,l+.5,r-.5,10,15+(i*7%5)*.24,lo,hi,1.3,nick)
    for u in (-945,-226,653):
        f.group(f'Nave vent {u}')
        vent(f,u,15 if not f.lod else 11,67,86,Q)
    for u in (-1210,402,1223):
        pipe(f,u)
    sacristy(f)
    for u,z in [(-610,661),(179,661),(819,545)]:
        f.group(f'Nave sill {u}')
        f.band(D,u-81,u+81,22,[(z-8,30),(z-2,31),(z+6,26)])
        if not f.lod:
            f.band(Q,u-80,u+80,26,[(z-4,32),(z-2,33),(z+1,32)])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    mats = {k: material(k) for k in [Q,D,I,B]}
    groups, sites = {}, {}
    for name, make in [('Bookshop',shop), ('Chapel',chapel)]:
        levels = []
        for lod in range(3):
            f = Front(name,lod)
            make(f)
            obj = f.mesh(mats)
            levels.append(buffers(obj))
            if not lod:
                bounds = [[round(op(p[i] for p in f.verts),3) for i in range(3)] for op in (min,max)]
        groups[name] = levels
        counts = [sum(len(slot)//24 for slot in row.values()) for row in levels]
        sites[name] = dict(host=detail.source(name), asset=detail.asset(name), slots=detail.SLOTS[name],
                           bounds_cm=bounds, triangles=counts)
        print(name, counts, bounds, flush=True)
    # Keep one local origin for each level. Only the bookshop is visible on open.
    for o in bpy.data.objects:
        if 'Chapel' in o.name:
            o.hide_render = o.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Literary.blend'),compress=True,relative_remap=True)
    payload = json.dumps(groups,separators=(',',':')).encode()
    (HERE/'Literary.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    manifest = dict(blender=bpy.app.version_string, units='cm', tag=detail.TAG,
                    screen_sizes=detail.SCREEN, draw_distance_cm=detail.LIMIT, sites=sites)
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    build()
