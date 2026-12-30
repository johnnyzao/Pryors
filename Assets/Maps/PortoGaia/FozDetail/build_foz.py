"""Blender background authoring. Metres from the pier crest, +Y towards the wall."""
import gzip
import json
from math import cos, sin, tau, pi
from pathlib import Path
import random

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
DOCK = HERE.parents[2] / 'Shared/Materials/Dock07'
X, FRONT = 52.5, 49.04
G, D, I, S = 'Granite', 'Damp', 'Iron', 'Steel'
# The dark stone tracks the plinth of the installed lighthouse.
SURFACES = {
    G: ('stone', .8, (.8, .77, .73), 'Environments/PortoBridge/M_Bridge_Granite'),
    D: ('stone', .8, (.26, .29, .31), 'Art/Town/MI_Town_Stone_garage'),
    I: ('lamp', 1., (.066, .068, .069), 'Environments/PortoBridge/M_Bridge_Iron'),
    S: ('steel', 1., (.36, .35, .32), 'Environments/Interiors/PortoD2/M_Bridge_steel'),
}


class Parts:
    """Closed castings, profiled blocks and fixings. Keep each contact editable."""
    def __init__(self, lod):
        self.lod = lod
        self.v, self.f, self.slots = [], [], []
        self.graded = False

    def loft(self, mat, rings):
        n = len(rings[0])
        start = len(self.v)
        for ring in rings:
            assert len(ring) == n
            for x, y, z in ring:
                self.v.append((x, y, z + (min(0., x)*.89/22 if self.graded else 0)))
        self.f.append(tuple(range(start, start+n)))
        self.f.append(tuple(range(len(self.v)-n, len(self.v))))
        for j in range(len(rings)-1):
            o = start+j*n
            for i in range(n):
                u, v = o+i, o+(i+1)%n
                self.f.append((u, v, v+n, u+n))
        self.slots.extend([mat]*(2+n*(len(rings)-1)))

    def block(self, mat, x, y, z, w, d, h, lip=0., angle=0.):
        def level(k, bevel):
            a, b = w/2-bevel, d/2-bevel
            return [(x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle), k)
                    for u, v in [(-a,-b), (a,-b), (a,b), (-a,b)]]
        rings = [level(z-h/2, 0), level(z+h/2-lip, 0)]
        if lip:
            rings.append(level(z+h/2, lip))
        self.loft(mat, rings)

    def bar(self, mat, a, b, r, sides=6):
        axis = (Vector(b)-Vector(a)).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        self.loft(mat, [[Vector(p)+r*(u*cos(i*tau/sides)+v*sin(i*tau/sides))
                         for i in range(sides)] for p in (a, b)])

    def sector(self, mat, profile, a, b):
        self.loft(mat, [[(X+r*cos(t), r*sin(t), z) for r,z in profile] for t in (a,b)])

    def collar(self, mat, r, z, h, n, phase=0.):
        # The inside stays embedded. Each sector leaves a short drainage joint.
        for j in range(n):
            self.sector(mat, [(r-.074,z), (r,z), (r,z+h), (r-.074,z+h)],
                        phase+j*tau/n+.0009, phase+(j+1)*tau/n-.0009)

    def grating(self, x, y, span, width):
        # A flush cast lid and narrow ribs at the low edge of the paving.
        self.block(I, x,y,.002,span,width,.012)
        for side in (-1,1):
            self.block(S, x,y+side*(width/2-.014),.008,span-.012,.021,.009)
        if self.lod == 0:
            for j in range(10):
                self.block(S, x+span*(j-4.5)/10,y,.009,.023,width-.055,.009)

    def sluice(self, x):
        # Inner hood with a splayed sill, matching outlet on the exposed side.
        self.block(G, x,2.139,.298,.61,.143,.093,.014)
        self.block(I, x,2.139,.136,.452,.065,.222)
        for s in (-1,1):
            self.block(G, x+s*.251,2.14,.127,.073,.105,.254,.008)
        if self.lod < 2:
            for i in range(-2,3):
                self.block(S, x+i*.078,2.098,.133,.022,.028,.202)
            self.grating(x, 1.94, .61, .271)
        self.block(D, x,3.257,-.22,.667,.201,.382,.018)
        self.block(I, x,3.346,-.216,.472,.06,.212)
        self.block(S, x,3.373,-.108,.509,.035,.04)
        self.block(G, x,3.332,-.364,.603,.242,.091,.012)
        if self.lod == 0:
            for i in (-1,0,1):
                self.block(S, x+i*.119,3.371,-.213,.029,.03,.199)

    def anchor(self, x, z):
        # A through tie has a matching outer washer on the sea face.
        self.bar(I, (x,2.17,z), (x,2.105,z), .143, 8)
        self.bar(S, (x,2.11,z), (x,2.084,z), .077, 8)
        self.bar(I, (x,3.234,z), (x,3.291,z), .143, 8)
        self.bar(S, (x,3.285,z), (x,3.326,z), .064, 6)
        if self.lod == 0:
            self.bar(I, (x,2.09,z), (x,2.05,z), .043, 6)
            for s in (-1,1):
                self.bar(S, (x+s*.111,2.11,z), (x+s*.111,2.09,z), .012, 6)

    def brace(self, x, sign):
        # Riveted knee inside the thickness of the original guard.
        y = -3.1
        self.bar(I, (x,y,.128), (x+sign*.435,y,.482), .023)
        self.bar(I, (x+sign*.36,y,.48), (x+sign*.51,y,.48), .04, 8)
        self.bar(I, (x-.119,y,1.02), (x+.119,y,1.02), .052, 8)
        if self.lod == 0:
            for s in (-1,1):
                t = x+s*.098
                self.bar(S, (t-.01,y,1.02), (t+.01,y,1.02), .057, 8)
            self.bar(S, (x,y,.115), (x,y,.142), .064, 8)

    def parapet(self):
        self.graded = True
        for start,end,n in [(-17.16,0,11),(0,44,28)]:
            step = (end-start)/n
            for j in range(n):
                x = start+step*(j+.5)
                # Recessed drip course under the existing crown. The lip
                # remains behind the front arris of the coping.
                self.block(D, x,2.162,1.854,step-.021,.096,.092,.008 if not self.lod else 0)
                if self.lod < 2:
                    self.block(D, x,3.231,1.854,step-.021,.111,.092)
                if j in (3,10,16,24) and self.lod < 2:
                    xx = x-step/2
                    self.block(I, xx,2.123,1.952,.097,.054,.204)
                    self.block(I, xx,2.7,2.077,.097,1.197,.02)
                    self.block(I, xx,3.277,1.952,.097,.054,.204)
                    if self.lod == 0:
                        self.bar(S,(xx,2.11,1.982),(xx,2.078,1.982),.025)
                if self.lod == 0:
                    self.block(D, x,2.143,.046,step-.018,.121,.092,.018)
        for x in (-12.48,-4.68,4.71,12.57,23.57,33.,40.86):
            self.sluice(x)
        if self.lod < 2:
            for x in (-13.97,-7.67,1.52,10.64,19.96,29.89,38.82,43.32):
                self.anchor(x, 1.326)
            for x in (-19+2*19/8,-19+6*19/8):
                self.brace(x,1)
            for j in (0,4,8,13,17):
                self.brace(.08+(44-.08)*j/18, 1 if j != 17 else -1)
        self.graded = False
        # The landward return is open, including the first 3 m of the ramp.
        for j in range(5):
            self.block(D if j == 0 else G,44.002,2.7,.19+j*.38,.065,1.139,.354,.017)
        if self.lod < 2:
            for t in (-1,1):
                self.bar(I,(43.98,2.7+t*.29,1.327),(44.061,2.7+t*.29,1.327),.085,8)

    def skirt(self):
        # Profiles cut across the existing vertical courses, including the
        # expanding head. Keep the end of the pier inside station 864.
        rng = random.Random(253)
        edge = [(0,-3.25),(44,-3.25)] + [
            (X+5.5*cos(j*pi/32), 5.5*sin(j*pi/32)) for j in range(-16,17)
        ] + [(44,3.25),(0,3.25)]
        for a,b in zip(edge, edge[1:]):
            p,q = Vector(a),Vector(b)
            t = (q-p).normalized()
            n = Vector((t.y,-t.x))
            count = max(1, round((q-p).length/(1.56 if self.lod < 2 else 4.4)))
            for j in range(count):
                u,v = p.lerp(q,j/count)+.007*t, p.lerp(q,(j+1)/count)-.007*t
                # Return the two courses into the original end blocks. Scale
                # the depth before cutting the bevel to retain a clean facet.
                if max(u.x,v.x) > 57.98:
                    continue
                limit = min(57.999-max(u.x,v.x),5.58-max(abs(u.y),abs(v.y)))
                def dress(mat,section):
                    ratio = min(1.,limit/max(d for d,_ in section))
                    profile = [(d if d<0 else d*ratio,h) for d,h in section]
                    self.loft(mat, [[(pt.x+n.x*d,pt.y+n.y*d,z)
                                     for d,z in profile] for pt in (u,v)])
                # Pitched face with a shadow break under the cantilever.
                band = [(-.042,-.205),(.075,-.205),(.116,-.151),(.116,-.068),(.081,-.024),(-.042,-.024)]
                if self.lod:
                    band = [(-.042,-.205),(.103,-.205),(.103,-.024),(-.042,-.024)]
                dress(D if j%11 == 5 else G, band)
                if self.lod < 2:
                    # An irregular toe in the splash zone. The original wave
                    # sheet cuts each block at local -2.25 m.
                    h = rng.uniform(-1.876,-1.799)+.047*cos(u.x+u.y)
                    r = rng.uniform(.092,.18)
                    dress(G if rng.random()<.095 else D,
                           [(-.043,-2.49),(r,-2.49),(r,h-.06),(r-.046,h),(-.043,h)])
        if self.lod == 0:
            # Small drain mouths through the low wall beneath the handrail.
            for x in (2.66, 10.91, 20.25, 30.75, 38.55, 43.1):
                self.block(D, x,-3.281,-.52,.496,.14,.351,.012)
                self.bar(I,(x,-3.34,-.53),(x,-3.387,-.53),.134,10)
                self.bar(S,(x,-3.38,-.53),(x,-3.407,-.53),.097,10)
                self.bar(I,(x,-3.40,-.53),(x,-3.415,-.53),.074,10)
                self.grating(x,-2.828,.479,.259)

    def breakwater(self):
        self.parapet()
        self.skirt()

    def porch(self):
        # The elliptical arch rises from the head of the existing frame.
        # The weather moulding returns down both sides to meet the tower.
        x = FRONT
        n = 15 if self.lod < 2 else 9
        for j in range(n):
            key = j == n//2
            front = x-(.178 if key else .125)
            def arch(t):
                return [(p,w*cos(t),2.937+h*sin(t)) for p,w,h in [
                    (x+.036, .898, .379), (front,.898,.379),
                    (front,1.074,.527+key*.052), (x+.036,1.074,.527+key*.052)]]
            self.loft(G if j not in (0,n-1) else D, [arch(j*pi/n+.005),arch((j+1)*pi/n-.005)])
        for s in (-1,1):
            self.block(G, x+.975,s*1.019,2.904,2.21,.17,.111,.018)
            self.block(D, x+.97,s*1.021,2.811,2.139,.11,.08)
            self.block(G, x-.082,s*.618,2.681,.179,.269,.111,.018)
            self.block(D, x-.067,s*.625,.657,.16,.217,.289,.016)
            if self.lod < 2:
                for k in (.935,1.818,2.51):
                    self.block(D,x-.101,s*.608,k,.032,.17,.022)
                self.block(D, x+.8,s*1.01,.36,1.716,.156,.086,.02)
                self.block(G, x+.04,s*.896,.181,.178,.296,.351,.015)
        if self.lod == 2:
            return
        # Vent in the fixed masonry above the closed leaf. Its louvres are
        # flush with the fanlight, below the raised stone key.
        self.bar(I, (x-.028,0,3.094), (x-.092,0,3.094), .143, 16)
        self.bar(S, (x-.088,0,3.094), (x-.104,0,3.094), .124, 16)
        self.bar(I, (x-.096,0,3.094), (x-.114,0,3.094), .107, 16)
        for i in range(-2,3):
            self.block(S,x-.117,0,3.094+i*.038,.018,.178-abs(i)*.026,.015)
        self.block(I, x-.116,0,.717,.038,.86,.132)
        self.block(S, x-.131,0,.791,.021,.862,.022)
        if self.lod == 0:
            for z in (.89,2.32):
                for y in (-.439,-.345,-.241):
                    self.bar(S,(x-.149,y,z),(x-.166,y,z),.015)
                for k in (-1,1):
                    self.bar(S,(x-.147,-.501,z+k*.053),(x-.147,-.501,z+k*.074),.036,8)
            for y in (-.371,-.12,.12,.371):
                self.bar(S,(x-.129,y,.714),(x-.145,y,.714),.014)
            for z in (1.42,1.643):
                self.bar(S, (x-.129,.33,z), (x-.156,.33,z), .013)
            # Nosing on each tread stays below the riser collision tolerance.
            for j in range(3):
                xt = x-1.12+j*.34
                self.block(D, xt+.034,0,.17*(j+1)-.009,.095,1.794-j*.14,.028,.007)
            self.grating(x-1.338,0, .34,.823)

    def tower(self):
        self.porch()
        for z in (4.6,7.13):
            x = X-(2.054-(z-.748)*.052)
            self.block(G,x-.116,0,z+.681,.262,.984,.127,.022)
            self.block(S,x-.183,0,z+.609,.147,.862,.049)
            for s in (-1,1):
                self.block(G,x-.139,s*.319,z,.082,.084,1.228)
                if self.lod < 2:
                    self.block(G,x-.116,s*.297,z-.819,.22,.123,.179,.017)
                    self.block(I,x-.214,s*.283,z+.088,.024,.044,1.02)
                    if self.lod == 0:
                        for k in (-.395,.39):
                            self.block(S,x-.224,s*.276,z+k,.035,.092,.057)
        # Recessed bed mould separates the ashlar from the underside of
        # the caulked iron gallery. Projecting knees follow the post axes.
        self.collar(D,1.777,8.551,.092,32,pi/32)
        self.collar(I,2.247,9.033,.073,32,pi/32)
        for j in range(12):
            a = tau*j/12
            profile = [(1.57,8.209),(1.72,8.209),(1.814,8.43),
                       (2.116,8.793),(2.116,8.956),(1.57,8.956)]
            if self.lod == 2:
                profile = [(1.57,8.209),(1.712,8.209),(2.116,8.92),(1.57,8.92)]
            self.sector(G,profile,a-.061,a+.061)
            if self.lod < 2:
                self.sector(D,[(1.811,8.769),(2.16,8.769),(2.16,8.843),(1.811,8.843)],
                            a-.074,a+.074)
        # Standing seams start at the eave and terminate behind the cap.
        self.collar(I,1.37,11.798,.046,32,pi/32)
        self.collar(I,1.248,10.223,.048,24,pi/24)
        if self.lod < 2:
            for j in range(12):
                a = (j+.5)*tau/12
                self.sector(I, [(1.105,9.414),(1.207,9.414),(1.207,10.185),(1.105,10.185)],
                            a-.026,a+.026)
                for k in range(2 if not self.lod else 1):
                    r = 2.106
                    t = a+k*tau/24
                    x,y = X+r*cos(t),r*sin(t)
                    self.bar(I, (x,y,9.248), (x,y,9.355), .069,8)
                if self.lod == 0:
                    for z in (9.539,9.626,9.713):
                        self.block(I,X+1.151*cos(a+pi/12),1.151*sin(a+pi/12),z,
                                   .071,.302,.044,.008,a+pi/12)
                    # Follow the real faceted dome, not a sphere around its bounds.
                    rings = []
                    for i in range(10):
                        t = i*pi/20
                        r, z = 1.24*cos(t), 11.94+.87*sin(t)
                        rings.append([((X+(r+d)*cos(a)-w*sin(a)),(r+d)*sin(a)+w*cos(a),z+h)
                                      for d,h,w in ((-.041,-.028,-.013),(.012,.008,-.013),
                                                    (.012,.008,.013),(-.041,-.028,.013))])
                    self.loft(I, rings)
            self.conductor()

    def conductor(self):
        # Clamped lightning downlead on the eastern face, well inside the
        # base radius. Clamp depth covers the alternating course offsets.
        a = -pi/2
        def at(z,r):
            return X+r*cos(a), r*sin(a), z
        def radius(z):
            return 2.09-(z-.748)*.052
        joints = [(.176,2.214),(.276,2.214),(.763,radius(.763)),(8.325,radius(8.325)),
                  (8.539,1.803),(8.945,2.239),(9.226,2.266),(9.324,2.116)]
        for p,q in zip(joints,joints[1:]):
            self.bar(I,at(*p),at(*q),.022)
        for i in (0,3,7,11,15,19):
            z = .92+i*.365
            r = radius(z)
            self.block(I,X,-r+.031,z,.176,.088,.071)
            self.block(S,X,-r-.017,z,.077,.029,.057)
            if self.lod == 0:
                for s in (-1,1):
                    self.bar(S,(X+s*.063,-r,z),(X+s*.063,-r-.026,z),.014)
        self.block(I,X,-2.182,.13,.196,.136,.235,.012)
        if not self.lod:
            self.block(S,X,-2.248,.135,.129,.036,.152,.007)


def material(key):
    tile, _, tint, _ = SURFACES[key]
    m = bpy.data.materials.new(key)
    m.diffuse_color = (*tint, 1)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = []
    for j, suffix in enumerate(('basecolor','normal','orm')):
        n = nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(str(DOCK/tile/f'{tile}_{suffix}.png'),check_existing=True)
        n.location = (-990,420-j*370)
        n.image.colorspace_settings.name = 'Non-Color' if j else 'sRGB'
        maps.append(n.outputs[0])
    scale = nodes.new('ShaderNodeMixRGB')
    scale.blend_type = 'MULTIPLY'
    scale.location = (-350,450)
    scale.inputs[0].default_value = 1.
    scale.inputs[2].default_value = (*(tint if key in (G,D) else (1.,1.,1.)),1.)
    link(maps[0],scale.inputs[1])
    if key == I:
        grey = nodes.new('ShaderNodeRGBToBW')
        grey.location = (-585,475)
        link(maps[0],grey.inputs[0])
        link(grey.outputs[0],scale.inputs[1])
        scale.inputs[2].default_value = (2.15,2.15,2.15,1.)
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-390,-325)
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-670,-75)
    link(maps[2],split.inputs[0])
    ao = nodes.new('ShaderNodeMixRGB')
    ao.blend_type = 'MULTIPLY'
    ao.location = (-110,410)
    ao.inputs[0].default_value = 1.
    link(scale.outputs[0],ao.inputs[1])
    link(split.outputs[0],ao.inputs[2])
    link(ao.outputs[0],shader.inputs['Base Color'])
    link(maps[1],normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])
    link(split.outputs[1],shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])
    return m


def export(parts, name, lod, materials, collection):
    # Same coordinate system as Geometry Script. The original FBX mirrored
    # the Blender Y axis before export, so reflect it only when checking fit.
    mesh = bpy.data.meshes.new(f'{name}_LOD{lod}')
    mesh.from_pydata(parts.v, [], parts.f)
    for m in materials.values():
        mesh.materials.append(m)
    for face, key in zip(mesh.polygons,parts.slots):
        face.material_index = list(materials).index(key)
    assert not mesh.validate(), name
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    uv = mesh.uv_layers.new(name='Metric')
    for face in mesh.polygons:
        n = face.normal
        t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
        b = n.cross(t)
        span = SURFACES[mesh.materials[face.material_index].name][1]
        for idx in face.loop_indices:
            p = mesh.vertices[mesh.loops[idx].vertex_index].co
            uv.data[idx].uv = p.dot(t)/span,p.dot(b)/span
    mesh.calc_loop_triangles()
    buffers = {k: [] for k in materials}
    for face in mesh.loop_triangles:
        assert face.area > 1e-7, (name, face.index, face.area)
        out = buffers[mesh.materials[face.material_index].name]
        for idx in face.loops:
            p = mesh.vertices[mesh.loops[idx].vertex_index].co
            u,v = uv.data[idx].uv
            out.extend(round(x,6) for x in (*(v*100 for v in p),*face.normal,u,1-v))
    assert all(buffers.values())
    return buffers


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.unit_settings.system = 'METRIC'
    materials = {key: material(key) for key in SURFACES}
    assemblies = {'SM_FozBreakwater': (Parts.breakwater,[1.,.98,.52],15500),
                  'SM_FozLantern': (Parts.tower,[1.,.46,.21],17500)}
    meta = dict(materials={k:'/Game/Pryors/'+v[3] for k,v in SURFACES.items()}, meshes={})
    data = {k:[] for k in assemblies}
    for lod in range(3):
        coll = bpy.data.collections.new(f'Felgueiras details LOD{lod}')
        bpy.context.scene.collection.children.link(coll)
        coll.hide_viewport = coll.hide_render = lod != 0
        for name,(make,screen,cull) in assemblies.items():
            parts = Parts(lod)
            make(parts)
            if lod == 0:
                bounds = [[round(op(a)*100,3) for a in zip(*parts.v)] for op in (min,max)]
                meta['meshes'][name] = dict(bounds_cm=bounds, screen=screen, cull_cm=cull, triangles=[])
            rows = export(parts,name,lod,materials,coll)
            data[name].append(rows)
            meta['meshes'][name]['triangles'].append(sum(len(buf)//24 for buf in rows.values()))
    for name,row in meta['meshes'].items():
        print(name,row)
        a,b,c = row['triangles']
        assert a > b > c
    payload = json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    (HERE/'FozMeshes.json.gz').write_bytes(gzip.compress(payload,mtime=0))
    (HERE/'Foz.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    for img in bpy.data.images:
        if img.source == 'FILE' and img.filepath:
            img.filepath = bpy.path.relpath(img.filepath, start=str(HERE))
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'FozDetail.blend'),compress=True,relative_remap=False)


if __name__ == '__main__':
    build()
