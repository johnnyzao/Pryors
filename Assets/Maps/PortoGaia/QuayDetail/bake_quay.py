"""Rebuild the nine fixed details with Blender 4.5 in background mode.

Dimensions are in metres, with Y pointing towards the front of a cellar.
A reflection into Blender space happens once, when writing a face.
"""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
PORTO = HERE.parent
ASSETS = PORTO.parents[1]
ROOT = ASSETS.parent
RIVER = PORTO / 'River'
INVENTORY = ROOT / 'output/porto-renew-29/inventory.json'
LAYOUT = json.loads((RIVER / 'layout.json').read_bytes())
CELLARS = json.loads((PORTO / 'Cellars/lots.json').read_bytes())
SPANS = {'Ashlar': (.8, .8), 'Granite': (.8, .8), 'Iron': (1., 1.), 'Timber': (1.2, .6)}
TILES = {'Ashlar': 'stone', 'Granite': 'stone', 'Iron': 'lamp', 'Timber': 'wood'}
SITES = {39: (5, 2.36), 458: (1, 3.05), 459: (2, 2.6)}
# The two delivery quays share an X coordinate at -174.1176. Leave both open.
REACHES = {'West': (-280, -196), 'Middle': (-152, -96), 'East': (-96, -40)}
X, Y, Z = (Vector(axis) for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def material(key):
    """Use the existing tiles in the editable file. Unreal keeps its own shaders."""
    tile = TILES[key]
    folder = (ASSETS / 'Environments/Pharmacy/surfaces/maps' if tile == 'wood'
              else ASSETS / 'Shared/Materials/Dock07' / tile)
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    connect = mat.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    for i, channel in enumerate(('basecolor', 'normal', 'orm')):
        source = nodes.new('ShaderNodeTexImage')
        source.location = (-930, 300-350*i)
        source.image = bpy.data.images.load(str(folder / f'{tile}_{channel}.png'), check_existing=True)
        if i:
            source.image.colorspace_settings.name = 'Non-Color'
        if channel == 'basecolor':
            # Match the neutralisation of the reused Dock 07 iron in the game.
            colour = source.outputs[0]
            if key == 'Iron':
                grey = nodes.new('ShaderNodeRGBToBW')
                grey.location = (-580, 280)
                connect(colour, grey.inputs[0])
                colour = grey.outputs[0]
            connect(colour, shader.inputs['Base Color'])
        elif channel == 'normal':
            normal = nodes.new('ShaderNodeNormalMap')
            normal.location = (-450, -80)
            connect(source.outputs[0], normal.inputs['Color'])
            connect(normal.outputs[0], shader.inputs['Normal'])
        else:
            split = nodes.new('ShaderNodeSeparateColor')
            split.location = (-450, -420)
            connect(source.outputs[0], split.inputs[0])
            for output, name in [(1, 'Roughness'), (2, 'Metallic')]:
                connect(split.outputs[output], shader.inputs[name])
    return mat


class Model:
    def __init__(self, lod, pivot):
        self.lod = lod
        self.pivot = Vector(pivot)
        self.vertices, self.faces, self.keys, self.uv = [], [], [], []
        self.parts = Counter()

    def face(self, points, key, outward, grain=None):
        pts = [Vector(p) for p in points]
        normal = (pts[1]-pts[0]).cross(pts[2]-pts[0])
        if normal.length < 1e-8:
            raise ValueError(f'Thin face {key} {pts}')
        normal.normalize()
        if normal.dot(outward) < 0:
            pts.reverse()
            normal.negate()
        # Metric projections on every face including the end grain and returns.
        u = grain if grain is not None else (X if abs(normal.z) > .95 else Z.cross(normal))
        u = u - normal * normal.dot(u)
        if u.length < .001:
            u = Y if abs(normal.y) < .9 else X
            u = u - normal * normal.dot(u)
        u.normalize()
        v = normal.cross(u)
        a, b = SPANS[key]
        offset = len(self.vertices)
        self.faces.append(tuple(range(offset, offset+len(pts))))
        self.keys.append(key)
        for p in reversed(pts):
            x, y, z = p-self.pivot
            self.vertices.append((x, -y, z))
            self.uv.append(((p-self.pivot).dot(u)/a, (p-self.pivot).dot(v)/b))

    def solid(self, first, last, key='Iron', grain=None):
        start, end = [[Vector(p) for p in ring] for ring in (first, last)]
        centre = sum(start+end, Vector()) / (2*len(first))
        for ring in (start, end):
            self.face(ring, key, ring[0]-centre, grain)
        for i in range(len(first)):
            self.face([start[i-1], start[i], end[i], end[i-1]], key, start[i]-centre, grain)

    def extrusion(self, section, offset, key='Iron', grain=None):
        self.solid(section, [Vector(p)+offset for p in section], key, grain)

    def box(self, x, y, z, width, depth, height, key='Iron'):
        self.extrusion([(x+i*width/2, y-depth/2, z+j*height/2)
                        for i,j in [(-1,-1), (1,-1), (1,1), (-1,1)]], Y*depth, key)

    def rod(self, start, end, radius, sides=6):
        a, b = Vector(start), Vector(end)
        axis = (b-a).normalized()
        u = axis.cross(Z if abs(axis.z)<.9 else X).normalized()*radius
        v = axis.cross(u)
        self.extrusion([a+u*math.cos(t*math.tau/sides)+v*math.sin(t*math.tau/sides)
                        for t in range(sides)], b-a)

    def finish(self, name, materials, location, yaw):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        slots = [key for key in SPANS if key in self.keys]
        for key in slots:
            mesh.materials.append(materials[key])
        uv = mesh.uv_layers.new(name='Metric')
        for face, key in zip(mesh.polygons, self.keys):
            face.material_index = slots.index(key)
            for loop in face.loop_indices:
                uv.data[loop].uv = self.uv[mesh.loops[loop].vertex_index]
        assert not mesh.validate(), name
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = (location[0], -location[1], location[2])
        obj.rotation_euler.z = -math.radians(yaw)
        obj.hide_render = self.lod != 0
        obj.hide_set(self.lod != 0)
        return obj


def gate(m, x, y, z, lot):
    """Keep the original arch, straps, upright bars and paired fixed pulls exposed."""
    m.parts['gate'] += 1
    # Proud key with shoulders on the existing 13-stone arch.
    h = z + 2.68
    high = 1.99 if lot != 459 else 1.959
    section = [(x+dx, y+.218, h+dz) for dx,dz in
               [(-.143,1.598), (.143,1.598), (.228,high), (-.228,high)]]
    m.extrusion(section, Y*.115, 'Granite')
    for sign in (-1,1):
        # Foot blocks return into the existing jamb, clear of the door reveal.
        j = x + sign*1.78
        m.box(j, y+.184, z+.336, .419, .226, .64, 'Granite')
        if m.lod == 0:
            m.box(j, y+.199, z+.661, .456, .254, .064, 'Granite')
        if m.lod == 2:
            continue
        # The lower kicking boards stop below the original hinge straps.
        m.box(x+sign*.825, y+.125, z+.328, 1.519, .061, .165, 'Timber')
        for height in (.48, 2.31):
            pivot = x+sign*1.586
            m.box(pivot, y+.174, z+height, .167, .148, .151)
            if m.lod == 0:
                m.rod((pivot,y+.235,z+height-.123), (pivot,y+.235,z+height+.126), .041)
                m.rod((pivot,y+.235,z+height+.093), (pivot,y+.235,z+height+.13), .056)
        if m.lod == 0:
            # Join the fixed pulls to the wood, with two tapering escutcheons.
            for dz in (1.115, 1.365):
                p = x+sign*.15
                m.extrusion([(p+dx,y+.087,z+dz+dh) for dx,dh in
                             [(-.087,0), (0,-.077), (.087,0), (0,.077)]], Y*.083)
            m.box(x+sign*.795, y+.163, z+.397, 1.57, .025, .036)
    if m.lod == 0:
        m.box(x, y+.129, z+.555, .151, .066, .52)
        m.box(x, y+.176, z+.732, .287, .043, .078)
        m.rod((x,y+.193,z+.732), (x,y+.224,z+.732), .043)


def lodge(m, lot):
    row = CELLARS[str(lot)]
    count, rise = SITES[lot]
    w, d, e = row['width'], row['depth'], row['eave']
    bay, y = w/count, d/2
    for i in range(count):
        x = (i-(count-1)*.5)*bay
        gate(m, x, y, {39:-8.62+(x+30)*.0595, 458:-8.02, 459:-5.16}[lot]-.15, lot)
        for s in (-1, 1):
            # Follow the existing verge, leaving the high barred vent untouched.
            a = Vector((x, y+.257, e+rise-.073))
            inner = (s<0 and i>0) or (s>0 and i<count-1)
            b = Vector((x+s*(bay*.5+.068), y+.257, e-.106))
            slope = (b-a).normalized()
            up = Vector((-s*slope.z, 0, abs(slope.x)))
            if inner:
                # Cut both boards short beneath one folded valley shoe. The
                # host's roof slabs cross here, so extending both trims through
                # that joint would produce two coplanar faces at each valley.
                b -= slope*.207
            start = a+slope*.035
            m.extrusion([start-up*.079, b-up*.079, b+up*.067, start+up*.067],
                        Y*.095, 'Timber', slope)
            if m.lod < 2:
                m.extrusion([start+up*.058, b+up*.058, b+up*.122, start+up*.122], Y*.127)
                if m.lod == 0:
                    for k in range(1, round((b-a).length/2.1)):
                        c = a.lerp(b, k/round((b-a).length/2.1)) + Y*.089
                        m.extrusion([c+up*u+slope*t for u,t in
                                     [(-.105,-.027), (-.105,.027), (.077,.027), (.077,-.027)]], Y*.018)
        # Ridge shoe joins the two boards and protects their cut ends.
        m.extrusion([(x+dx,y+.242,e+rise+dz) for dx,dz in
                     [(-.135,.24),(.135,.24),(.135,-.156),(0,-.246),(-.135,-.156)]], Y*.155)
        if m.lod == 0:
            m.rod((x,y+.386,e+rise-.08), (x,y+.419,e+rise-.08), .042)
        if i<count-1:
            centre = x+bay/2
            m.extrusion([(centre+dx,y+.234,e+dz) for dx,dz in [
                (-.24,.249), (0,.16), (.24,.249), (.177,-.138), (-.177,-.138)]],
                Y*.169)
    for i in range(count+1):
        # These are the centres of the existing iron square pipes, including
        # the small asymmetry at the left and right ends of the frontage.
        x = (i-count/2)*(w-.51)/count+.16
        m.parts['hopper'] += 1
        def rim(half, depth, h):
            return [(x+dx*half, y+.283+dy*depth, e+h)
                    for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        m.solid(rim(.075,.078,-.376), rim(.218,.136,-.022))
        if m.lod < 2:
            m.box(x,y+.283,e-.024,.493,.306,.06)
            m.box(x,y+.288,e-.365,.193,.193,.063)
        if m.lod == 0:
            m.box(x,y+.283,e-.119,.391,.295,.027)
            m.rod((x,y+.381,e-.19), (x,y+.415,e-.19), .037)
    for s in (-1,1):
        # A long shallow trough with a rolled edge under each outer roof.
        end = s*w/2
        cross = [(.052,-.026),(.285,-.026),(.285,-.088),(.212,-.205),(.095,-.205)]
        m.extrusion([(end+s*dx,-y-.23,e+dz) for dx,dz in cross], Y*(d+.493))
        if m.lod < 2:
            m.box(end+s*.275,0,e-.041,.061,d+.503,.068)
            m.box(end-s*.086, y+.236, e-.116, .704,.144,.123)
        if m.lod == 0:
            for k in range(round(d/2)):
                t = (k+.5)*d/round(d/2)-y
                m.extrusion([(end+s*dx,t,e+dz) for dx,dz in
                             [(.106,-.19),(.285,-.076),(.302,-.101),(.232,-.235),(.106,-.235)]],Y*.056)


def clip(poly, axis, limit, sign):
    result = []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        u, v = sign*(a[axis]-limit), sign*(b[axis]-limit)
        if u >= 0:
            result.append(a)
        if u*v < 0:
            result.append(tuple(i+(j-i)*u/(u-v) for i,j in zip(a,b)))
    return result


def bank_faces():
    data = json.loads((RIVER / 'terrain.json').read_bytes())
    vertices = np.array(data['positions']).reshape(-1,3)[:, [0,2,1]]
    triangles = vertices[np.array(data['indices']).reshape(-1,3)]
    layer = np.fromfile(RIVER / 'surfaces.bin', 'u1')
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    target = ((lo[:,0] < -40) & (hi[:,0] > -280) & (lo[:,2] < 4.) & (hi[:,2] > -.16)
              & (abs(lo[:,1]) > 90) & (abs(hi[:,1]) < 150))
    assert not layer[target].any()
    return triangles[target]


def samples(tris, positions):
    """For each x,z sample solve for the actual river face at that height."""
    a, b, c = tris.transpose(1,0,2)
    u, v = b-a, c-a
    denom = u[:,0]*v[:,2]-v[:,0]*u[:,2]
    dx = positions[:,0,None]-a[:,0]
    dz = positions[:,1,None]-a[:,2]
    h = (dx*v[:,2]-dz*v[:,0])/denom
    k = (u[:,0]*dz-u[:,2]*dx)/denom
    inside = (k>=-1e-8) & (h>=-1e-8) & (k+h<=1.00000001)
    if not inside.any(axis=1).all():
        return None
    depth = a[:,1]+u[:,1]*h+v[:,1]*k
    return depth[np.arange(len(positions)),inside.argmax(axis=1)]


def fittings(tris, side, left, right):
    """Choose near-planar panels, rejecting kinks and the Porto06 water lanes."""
    rows = []
    goals = (('Drain', 'Pair', 'Drain', 'Post', 'Pair', 'Drain') if side<0
             else ('Pair', 'Drain', 'Post', 'Drain', 'Pair', 'Post'))
    for i, target in enumerate(range(left+6,right-4,12)):
        kind = goals[(i+left//8)%len(goals)]
        if side > 0 and left == -280:
            if i%2:
                continue
            kind = 'Drain'
        w = {'Drain':.55, 'Post':.19, 'Pair':.656}[kind]
        low, high = (2.18, 3.10) if kind=='Drain' else (.52, 3.5)
        for shift in (0., .65, -.65, 1.3, -1.3, 1.95, -1.95, 2.6, -2.6, 3.25, -3.25):
            x = target+shift
            pos = np.array([(a,b) for a in np.linspace(x-w,x+w,7)
                            for b in np.linspace(low,high,25)])
            y = samples(tris, pos)
            if y is None:
                continue
            fit = np.column_stack((pos[:,0]-x, pos[:,1], np.ones(len(y))))
            plane = np.linalg.lstsq(fit,y,rcond=None)[0]
            error = float(abs(y-fit@plane).max())
            if (error <= .019 and abs(plane[0]) < .29 and .09 < side*plane[1] < .54):
                rows.append(dict(kind=kind, x=x, depth=plane.tolist(), residual=round(error,5)))
                break
    return rows


def fitting(m, side, row):
    x, key = row['x'], row['kind']
    du, dh, y0 = row['depth']
    grain = Vector((0,dh,1)).normalized()

    def point(dx, h, out):
        return Vector((x+dx, y0+du*dx+dh*h-side*out, h))

    def bar(cx, z, width, height, back, front, tile='Iron'):
        m.extrusion([point(cx+i*width/2,z+j*height/2,back)
                     for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],
                    Y*(-side*(front-back)), tile, grain if tile=='Timber' else None)

    m.parts[key] += 1
    if key == 'Drain':
        if m.lod == 2:
            return
        # A splayed outlet with a drip at the sill. The blind backing only
        # darkens the slots, leaving the collision surface unperforated.
        bar(0,2.64,.763,.496,.0,.057)
        for s in (-1,1):
            bar(s*.428,2.64,.124,.502,.006,.134,'Granite')
        bar(0,2.963,1.033,.159,.006,.156,'Granite')
        bar(0,2.309,1.067,.169,.006,.204,'Granite')
        if m.lod == 0:
            for i in range(-3,4):
                bar(i*.101,2.64,.038,.511,.054,.121)
            bar(0,2.412,.765,.055,.089,.129)
            bar(0,2.893,.823,.055,.089,.129)
        return
    for cx in ([-.47, .47] if key=='Pair' else [0.]):
        # A rubbing timber is bedded on the slope, with a planed head and an
        # iron shoe near the splash zone. The bands are wider than the wood.
        shape = [(-.124,.54),(.124,.54),(.124,3.376),(.08,3.456),(-.08,3.456),(-.124,3.376)]
        m.extrusion([point(cx+i,h,-.006) for i,h in shape], Y*(-side*.168), 'Timber', grain)
        if m.lod < 2:
            for h in (.827, 3.059):
                bar(cx,h,.311,.152,.004,.191)
                if m.lod == 0:
                    for sign in (-1,1):
                        m.rod(point(cx+.084*sign,h,.18), point(cx+.084*sign,h,.208), .032)
        if m.lod == 0:
            bar(cx,.614,.272,.167,.005,.179)
            bar(cx,3.34,.264,.063,.012,.175)


def revetment(m, tris, side, left, right, fixtures):
    # Every break and seam is cut on the original triangulation. The outer
    # lip never reaches the walking plane. Match profiles across LOD seams.
    profile = [(-.16,.025), (.83,.025), (3.594,.025), (3.65,.095),
               (3.918,.095), (3.962,.064), (3.997,-.007)]
    for triangle in tris.tolist():
        poly = clip(clip(triangle,0,left,1),0,right,-1)
        if not poly:
            continue
        for (z0,d0), (z1,d1) in zip(profile,profile[1:]):
            ring = clip(clip(poly,2,z0,1),2,z1,-1)
            key = 'Ashlar' if z0==.83 else 'Granite'
            def offset(p):
                x,y,z = p
                return (x,y-side*(d0+(d1-d0)*(z-z0)/(z1-z0)),z)
            pts = [offset(p) for p in ring]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                if abs(a[0]-b[0])>1e-8 or abs(a[2]-b[2])<.0005:
                    continue
                for x,direction in ((left,-X),(right,X)):
                    if x==-96 or abs(a[0]-x)>1e-8:
                        continue
                    # The middle/east boundary is shared. Only exposed ends
                    # need a return, tucked inside the existing terrain.
                    m.face([a,b,Vector(b)+Y*side*.108,Vector(a)+Y*side*.108], key, direction)
            for i in range(2,len(pts)):
                a,b,c = pts[0],pts[i-1],pts[i]
                area = abs((b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2]))
                if area > 2e-6:
                    m.face([a,b,c],key,-side*Y)
    for row in fixtures:
        fitting(m, side, row)


def stream(obj):
    """Blender loops become centimetres and DirectX UV0 with one Y reflection."""
    mesh = obj.data
    slots = {m.name: [] for m in mesh.materials}
    mesh.calc_loop_triangles()
    for face in mesh.loop_triangles:
        assert face.area > 1e-7, (mesh.name,face.area)
        slot = slots[mesh.materials[face.material_index].name]
        for loop_index in face.loops:
            loop = mesh.loops[loop_index]
            x,y,z = mesh.vertices[loop.vertex_index].co
            u,v = mesh.uv_layers[0].data[loop_index].uv
            a,b,c = face.normal
            slot.extend(round(value,5) for value in (x*100,-y*100,z*100,a,-b,c,u,1-v))
    return slots


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    materials = {key: material(key) for key in SPANS}
    inventory = {row['label']: row for row in json.loads(INVENTORY.read_bytes())}
    records, buffers = {}, {}

    def record(name, host, pivot, generate, fixtures=None):
        pose = inventory[host]
        assert pose['solid'] and pose['scale']==[1,1,1]
        point = pose['loc'] if host!='RiverGround0' else pivot
        record = dict(host=host, mesh=pose['mesh'], position=list(point), yaw=pose['yaw'],
                      triangles=[], slots=[], parts={})
        if fixtures is not None:
            record['fittings'] = fixtures
        buffers[name] = []
        for lod in range(3):
            model = Model(lod, pivot)
            generate(model)
            obj = model.finish(f'{name}_L{lod}', materials, point, pose['yaw'])
            slots = stream(obj)
            if not lod:
                record['slots'] = list(slots)
                record['parts'] = dict(model.parts)
            assert all(slot in record['slots'] for slot in slots)
            buffers[name].append(slots)
            record['triangles'].append(sum(len(data)//24 for data in slots.values()))
        records[name] = record
        print(name,record['triangles'],record['parts'])

    for lot in SITES:
        record(f'Cellar{lot}', f'Porto08_{lot}', (0,0,0), lambda m: lodge(m,lot))
    faces = bank_faces()
    for title, side in (('Gaia',1), ('Ribeira',-1)):
        for reach, (left,right) in REACHES.items():
            tris = faces[(faces[:,0,1]*side>0) & (faces[:,:,0].min(axis=1)<right)
                         & (faces[:,:,0].max(axis=1)>left)]
            fixtures = fittings(tris, side, left, right)
            record(title+reach, 'RiverGround0', ((left+right)/2,side*128,0),
                   lambda m: revetment(m,tris,side,left,right,fixtures), fixtures)

    bpy.ops.file.pack_all()
    path = HERE / 'QuayDetail.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert len([img for img in bpy.data.images if img.packed_file])==9
    for name, levels in buffers.items():
        for i, raw in enumerate(levels):
            assert stream(bpy.data.objects[f'{name}_L{i}']) == raw
    payload = json.dumps(buffers, separators=(',',':'), allow_nan=False).encode()
    archive = HERE / 'geometry.json.gz'
    archive.write_bytes(gzip.compress(payload,compresslevel=7,mtime=0))
    sources = [RIVER/'terrain.json', RIVER/'surfaces.bin', PORTO/'Cellars/lots.json',
               *(PORTO/f'Cellars/SM_Cellars{i}.fbx' for i in SITES)]
    manifest = dict(meshes=records, geometry_sha256=digest(archive),
                    sources={p.relative_to(PORTO).as_posix():digest(p) for p in sources})
    (HERE/'quay.json').write_text(json.dumps(manifest,indent=2)+'\n', encoding='utf8')
    print('QUAY packed scene and geometry match')


if __name__ == '__main__':
    build()

