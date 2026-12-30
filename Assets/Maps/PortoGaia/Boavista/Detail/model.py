"""Fixed relief on the central island. Run in Blender 4.5 from the project root."""
from collections import defaultdict
from math import cos, sin, pi, tau, sqrt
from pathlib import Path
import json
import runpy

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LIBRARY = HERE.parents[3] / 'Shared/Materials/Dock07'
# Work in the same design metres as Boavista/build.py. Apply its island
# transform exactly once when writing the Blender geometry.
SCALE, LIFT = 1.48, .08
C, S = cos(pi/8), sin(pi/8)
STONE, DARK, CAST, RUB = 'Quoin', 'Basalt', 'Cast', 'Bronze'
parts = defaultdict(list)
LOD = 0
# Preserve the major silhouettes at distance. Drop small fittings by type,
# so a reduced mesh never leaves half of a cable or a broken hem.
NEAR = {'Laurel ribs','Trunnion bands','Axle bolts','Tyre shoe','Folded hems','Rolled crests'}
MEDIUM = {'Step joints','Dentils','Hull strakes','Belays','Slung cable','Laurel bindings',
          'Standard ferrules','Hub collars','Trunnions','Garden returns','Inlaid wave','Foot moulding'}


def polar(r, a, z):
    return r*cos(a), r*sin(a), z


def local(angle, r, t, z):
    return r*cos(angle)-t*sin(angle), r*sin(angle)+t*cos(angle), z


def surface(part, kind, *pts, smooth=False):
    if (LOD and part in NEAR) or (LOD==2 and part in MEDIUM):
        return
    parts[part].append((kind, tuple(tuple(p) for p in pts), smooth))


def join(part, kind, a, b, closed=False, smooth=False):
    for j in range(0 if closed else 1, len(a)):
        surface(part, kind, a[j-1], a[j], b[j], b[j-1], smooth=smooth)


def tube(part, kind, path, sides=7, *, smooth=True):
    """Sweep a capped circular section using a transported basis."""
    sides = max(3,round(sides*(1.,.72,.5)[LOD]))
    axis = None
    points = [Vector(p) for p,r in path]
    for i, (p, (_,r)) in enumerate(zip(points, path)):
        d = (points[min(len(path)-1, i+1)]-points[max(0, i-1)]).normalized()
        if axis is None:
            axis = d.orthogonal().normalized()
        axis = (axis-axis.dot(d)*d).normalized()
        v = d.cross(axis)
        ring = [p+r*(axis*cos(tau*j/sides)+v*sin(tau*j/sides)) for j in range(sides)]
        if i:
            join(part, kind, last, ring, True, smooth)
        else:
            surface(part, kind, *reversed(ring))
        last = ring
    surface(part, kind, *last)


def masonry():
    # A single staggered head joint turns over each nosing and across the tread.
    # The common stone shader already provides the horizontal bedding joints.
    for course, (r, lo, hi, chamfer, back, count) in enumerate((
        (2.91, .115, .25, .03, 2.64, 4),
        (2.64, .28, .41, .03, 2.37, 3),
        (2.37, .44, .57, .04, 1.64, 3),
    )):
        for side in range(8):
            angle = side*pi/4
            for j in range(count):
                f = 2*(j+(.5 if course != 1 else .27))/count-1
                half = .0046+.0009*cos(j+side*2.7)
                sections = [(r+.003, lo), (r+.003, hi+.001),
                            (r-chamfer+.001, hi+chamfer+.003),
                            (back, hi+chamfer+.003)]
                for radius,z in sections:
                    row = [local(angle, radius*C, radius*f*S+d, z) for d in (-half, half)]
                    if z > lo:
                        join('Step joints', DARK, prev, row)
                    prev = row

    # A fillet and an undercut drip return beneath the octagonal cap. The
    # closing edges run a few millimetres into the stone, never up the shaft.
    for part, kind, profile in [
        ('Drip', STONE, [(1.52,2.582), (1.586,2.582), (1.595,2.56), (1.63,2.568),
                         (1.662,2.611), (1.664,2.65), (1.649,2.666), (1.622,2.666)]),
        ('Rebate', DARK, [(1.631,2.665), (1.634,2.678), (1.634,2.697), (1.628,2.699)]),
        ('Coping', STONE, [(1.624,2.776), (1.655,2.781), (1.672,2.798),
                           (1.668,2.822), (1.646,2.834), (1.61,2.834)]),
        ('Foot moulding', STONE, [(1.54,.833), (1.591,.835), (1.614,.86),
                                  (1.603,.888), (1.583,.903), (1.553,.905)]),
    ]:
        for index,(radius,z) in enumerate(profile):
            row = [polar(radius, pi/8+k*pi/4, z) for k in range(8)]
            if index:
                join(part, kind, prev, row, True)
            prev = row

    # Small dentils bear against the darker return. Individual stones stop
    # before the mitre. The chamfer catches light from the street side.
    for k in range(8):
        for j in range(-3,4):
            t = j*.158
            for index,(z, r, w) in enumerate([(2.488,1.361,.038),
                                             (2.522,1.408,.05), (2.585,1.439,.05)]):
                row = [local(k*pi/4, x, t+y, z)
                       for x,y in [(1.33,-w),(r,-w),(r,w),(1.33,w)]]
                if index:
                    join('Dentils', STONE, prev, row, True)
                else:
                    surface('Dentils', STONE, *reversed(row))
                prev = row
            surface('Dentils', STONE, *row)


def paving():
    # Inset wave in the narrow band between step one and the existing dark
    # border. Each sett changes direction at its joints. Leave the paving
    # exposed between stones, without laying another ground or grass disc.
    for i in range(16*14):
        for j,offset in enumerate((.047,.953)):
            a = tau*(i+offset)/(16*14)
            r = 3.025+.064*sin(16*a)
            half = .032+.003*cos(33*a)
            z = .119+.00045*sin(5*i)
            row = [polar(r+d, a, z) for d in (half,-half)]
            if j:
                join('Inlaid wave', DARK, prev, row)
            prev = row
    # Short perimeter returns at the four gaps between the planted areas.
    for k in range(4):
        for side in (-1, 1):
            a = k*pi/2 + side*.17
            for j in range(12):
                inner = 3.39+j*.178
                for index,r in enumerate((inner, inner+.171)):
                    row = [local(a, r, side*t, .119) for t in (-.082,-.006)]
                    if index:
                        join('Garden returns', DARK, prev if side<0 else row, row if side<0 else prev)
                    prev = row


def laurels():
    # Bind a pair of small laurel sprays around each exposed arris. Wrap each
    # half onto its own tapered face so leaves keep clear of the figures.
    for k in range(8):
        a = (k+.5)*pi/4
        def at(u, z, depth):
            radius = 1.48-.03*(z-1.15)/1.37
            return local(a, radius+depth/C-abs(u)*S/C, u, z)

        for sign in (-1,1):
            def stem(t):
                return sign*(.014+.255*t*t), 1.23+1.10*t
            steps = (7,5,3)[LOD]
            tube('Laurel stems', CAST, [(at(*stem(.884*i/steps),.011),.022-.011*i/steps)
                                         for i in range(steps+1)], 5)
            for i in range(8):
                t = .095+i*.11+.009*sign*cos(k)
                direction = 1 if i%2 == 0 or i<4 else -1
                x,z = stem(t)
                reach = (.157+.027*sin(k*4+i))*(1-.27*t)
                vx = sign*(.069*t + (reach if direction==1 else -min(reach,abs(x)*.94)))
                vz = .177+.027*sin(i*7+k*1.6)
                width = .046+.008*cos(i+k*.83)
                # A hollow underside in low relief, with a folded midrib
                # rising above both edges and an upturned tip.
                def leaf(f, w, depth):
                    return at(x+vx*f+w+.018*sign*sin(pi*f), z+vz*f-w*vx/vz, depth)
                start = leaf(0,0,.012)
                tip = leaf(1,0,.015+.009*cos(k+i))
                if LOD:
                    left = leaf(.48,-width,.008)
                    right = leaf(.48,width,.008)
                    ridge = leaf(.46,0,.053)
                    edges = [start,right,tip,left]
                    if LOD==1:
                        for n,p in enumerate(edges):
                            surface('Laurel blades', CAST, edges[n-1],p,ridge)
                    else:
                        surface('Laurel blades', CAST,*edges)
                    continue
                midrib = []
                for j,f in enumerate((.32,.66)):
                    w = width*(1-.21*j)
                    peak = leaf(f,0,.051+.012*cos(k+i+j))
                    midrib.append(peak)
                    row = [leaf(f,-w,.006), peak, leaf(f,w,.011), leaf(f,0,-.012)]
                    if j:
                        join('Laurel blades', CAST, old, row, True)
                    else:
                        for n in range(4):
                            surface('Laurel blades', CAST, start,row[n],row[n-1])
                    old = row
                for n in range(4):
                    surface('Laurel blades', CAST, row[n-1],row[n],tip)
                if (i+k)%3 == 0:
                    tube('Laurel ribs', RUB, [(midrib[0],.005),(midrib[1],.004),(tip,.0015)],4)
        for z in (1.27,1.309):
            tube('Laurel bindings', CAST, [(at(u,z+.12*u,d), .021)
                  for u,d in [(-.078,-.01),(-.042,.035),(0,.047),(.042,.035),(.078,-.01)]],5)


def boat():
    # Match the original ribs, whose position is sampled at 1/8 intervals.
    def hull(t, w, rise):
        return 1.4*t, 1.77+w*(1-t*t), .64+.28*t*t+.115*t+rise

    for j,(w,h) in enumerate(((.319,.16),(.385,.31),(.447,.496))):
        tube('Hull strakes', CAST, [(hull(i/8, w, h),.018 if j!=2 else .024)
                                    for i in range(-8,9)], 5)

    # A short length of cable hangs from two belays and sags against the hull.
    for side in (-1,1):
        a,b = (-.86,-.42) if side < 0 else (.72,.33)
        for t in (a,b):
            tube('Belays', CAST, [(hull(t,w,h),r) for w,h,r in (
                (.39,.511,.03),(.4,.676,.028),(.411,.695,.05),(.418,.72,.045))],7)
        for n in range(2 if side == -1 else 1):
            line = []
            for j in range(15):
                f = j/14
                t = a+(b-a)*f
                d = sin(pi*f)
                pos = hull(t, .404+.154*sqrt(d)-.079*d, .664-(.318+n*.092)*d)
                line.append((pos,.022-.003*n))
            tube('Slung cable', CAST, line, 6)

    # Swept cast water has a broad root, a cupped face and an overhanging
    # lip. Sink the ends back into the hull so the tips taper into the stone.
    for l,(x0,x1,offset,rise,phase) in enumerate((
        (-1.40,-.11,-.028,.36,.95), (-.18,1.39,-.029,.54,1.8),
        (-1.02,.86,.032,.263,2.4), (-1.12,-.21,.06,.17,.75), (.14,1.08,.056,.21,.3),
    )):
        rail = []
        if l >= (5,4,3)[LOD]:
            break
        steps = (16,12,8)[LOD]
        for j in range(steps+1):
            f = j/steps
            x = x0+(x1-x0)*f
            weight = sin(pi*f)**.65
            y = min(2.14,3.029-abs(x))-.11+offset+weight*.05
            h = (.087+rise*(.54+.46*sin(6.6*f+phase)))*weight+.008
            line = [(x+dx*h, y+dy, z) for dx,dy,z in [
                (0.,-.145,.549), (0.,.032,.57), (.012,.054,.588+.18*h),
                (.08,.041,.588+.45*h), (.161,.097,.593+.83*h), (.136,.067,.595+h),
                (.066,-.047,.598+.85*h), (0.,-.14,.578+.45*h)]]
            if LOD:
                line = [line[i] for i in (0,1,3,5,7)]
            if j:
                join('Breaking water', CAST, prev, line, True, True)
            else:
                surface('Breaking water', CAST,*reversed(line))
            prev = line
            if LOD==0 and 1 <= j < steps:
                rail.append((line[5], .003+.011*sin(pi*f)))
        surface('Breaking water', CAST,*line)
        if rail:
            tube('Rolled crests', RUB if l in (0,1) else CAST, rail, 5)


def carriage():
    # The two original wheel hubs were separate from the central gun.
    # The cast yoke bows out in front of the two standing figures' knees.
    tube('Axle', CAST, [((x,y,1.11),.056) for x,y in (
        (-.477,-2.023),(-.392,-2.065),(-.312,-2.08),(.312,-2.08),
        (.392,-2.065),(.477,-2.023))],8)
    for s in (-1,1):
        # The two cheek plates seat the trunnions above the yoke.
        profile = [(-2.016,1.05),(-2.139,1.05),(-2.226,1.224),(-2.204,1.364),
                   (-2.137,1.454),(-2.036,1.438),(-2.006,1.325)]
        for j, width in enumerate((.147,.259)):
            row = [(s*width,y,z) for y,z in profile]
            if s > 0:
                row.reverse()
            if j:
                join('Carriage cheeks', CAST, prev, row, True)
                surface('Carriage cheeks', CAST, *row)
            else:
                surface('Carriage cheeks', CAST, *reversed(row))
            prev = row
        tube('Trunnions', CAST, [((s*x,-2.106,1.384),r)
                                  for x,r in ((.08,.077),(.257,.075),(.306,.089),(.324,.071))],9)
        tube('Trunnion bands', CAST, [((s*.26,y,z),.018) for y,z in (
            (-2.027,1.129),(-2.019,1.401),(-2.057,1.467),(-2.106,1.478),
            (-2.165,1.459),(-2.198,1.388),(-2.11,1.129))],5)
        tube('Axle bolts', RUB, [((s*x,-2.08,1.11),r)
                                 for x,r in ((.25,.04),(.285,.033))],8)
        for x,r,w in [(.597,.109,.029),(.642,.074,.022)]:
            tube('Hub collars', CAST if r>.1 else RUB, [((s*(x+d),-1.89,1.11),v)
                 for d,v in ((-w,r*.82),(-w*.5,r),(w*.6,r),(w,.86*r))],10)
        # Iron tyre clips around the existing spoke landings.
        for j in (3,4,5,6):
            a = tau*j/10
            tube('Tyre shoe', CAST, [((s*x,-1.89+.44*cos(a),1.11+.44*sin(a)),r)
                 for x,r in ((.504,.039),(.532,.042),(.547,.028))],6)

    # Follow the existing tapered barrel. Stop short of the muzzle and bore.
    for i,(y,z,r) in enumerate([(-2.14,1.495,.186),(-2.276,1.545,.165),(-2.435,1.601,.155)]):
        tube('Reinforcing hoops', CAST if i!=1 else RUB,
             [((0,y-f,z+f*.347),r+d) for f,d in
              [(-.039,-.021),(-.023,.008),(.014,.007),(.034,-.023)]],14)


def standards():
    # Keep the three original staffs. Add slender cast folds with restrained
    # bright breaks at the ties. Hand and shoulder space remains clear.
    for k,r,t,sign,width in [(0,2.109,.08,-1,.572), (4,1.882735,.045235,1,.524),
                              (7,2.055211,.426494,1,.416)]:
        def point(u, v, w):
            return local(k*pi/4, r+v,t+sign*u,w)
        for z in (2.498,2.808):
            tube('Standard ferrules', RUB, [(point(0,0,z+h),radius) for h,radius in (
                (-.044,.016),(-.028,.037),(.024,.037),(.04,.017))],8)
        # A folded hem continues around the outer edge, shaded at the back.
        # Both faces have real thickness. Fold crests break the silhouette.
        def cloth(u, f, back=False):
            drop = (.357+.21*u+.14*sin(pi*u)+.038*sin(12*u))*{0:1,4:.63,7:.83}[k]
            y = .084*sin(u*15+.8*f)*sin(pi*u)**.38+.086*u+.042*f*u
            return point(width*u-.064*f*sin(pi*u),
                         y+(.017 if not back else -.012), 2.826-.123*u-drop*f)
        n = (16,12,8)[LOD]
        rows = (4,3,2)[LOD]
        for j in range(rows+1):
            f = j/rows
            row = ([cloth(i/n, f) for i in range(n+1)] +
                   [cloth(i/n, f, True) for i in range(n,-1,-1)])
            if sign > 0:
                row.reverse()
            if j:
                join('Gathered standards', CAST, prev, row, True, True)
            else:
                surface('Gathered standards', CAST, *reversed(row))
            prev = row
        surface('Gathered standards', CAST, *row)
        tube('Folded hems', CAST, [(cloth(i/n,1),.018) for i in range(n+1)],5)


def source_material(kind):
    """Match the shared scales and PBR inputs. Unreal adds the weather masks."""
    mat = bpy.data.materials.new(kind)
    mat.use_nodes = True
    mat.use_backface_culling = True
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    if kind == RUB:
        bsdf.inputs['Base Color'].default_value = (.26,.125,.045,1)
        bsdf.inputs['Metallic'].default_value = .74
        bsdf.inputs['Roughness'].default_value = .35
        return mat
    family = 'lamp' if kind == CAST else 'stone'

    def node(name, x, y):
        n = tree.nodes.new('ShaderNode'+name)
        n.location = (x,y)
        return n

    def tex(channel,y):
        sample = node('TexImage',-970,y)
        path = LIBRARY / family / f'{family}_{channel}.png'
        sample.image = bpy.data.images.load(str(path),check_existing=True)
        sample.image.colorspace_settings.name = 'sRGB' if channel=='basecolor' else 'Non-Color'
        return sample.outputs[0]

    link = tree.links.new
    tint = node('MixRGB',-560,390)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = {DARK:(.41,.44,.47,1),STONE:(.86,.87,.88,1),
                                    CAST:(3.2,2.1,1.42,1)}[kind]
    link(tex('basecolor',370),tint.inputs[1])
    link(tint.outputs[0],bsdf.inputs['Base Color'])
    normal = node('NormalMap',-520,-300)
    link(tex('normal',-300),normal.inputs['Color'])
    link(normal.outputs[0],bsdf.inputs['Normal'])
    orm = node('SeparateColor',-560,0)
    link(tex('orm',50),orm.inputs[0])
    if kind == CAST:
        bias = node('Math',-340,-10)
        bias.operation = 'ADD'
        bias.inputs[1].default_value = .18
        link(orm.outputs[1],bias.inputs[0])
        link(bias.outputs[0],bsdf.inputs['Roughness'])
        bsdf.inputs['Metallic'].default_value = .54
    else:
        link(orm.outputs[1],bsdf.inputs['Roughness'])
        link(orm.outputs[2],bsdf.inputs['Metallic'])
    return mat


def export(materials):
    groups = {name:[] for name in materials}
    for name,polys in parts.items():
        mesh = bpy.data.meshes.new(name)
        indices = {}
        faces = [[indices.setdefault(p,len(indices)) for p in poly] for _,poly,_ in polys]
        mesh.from_pydata([(SCALE*x,SCALE*y,SCALE*z+LIFT) for x,y,z in indices],[],faces)
        assert not mesh.validate(), name
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        kinds = list(dict.fromkeys(k for k,_,_ in polys))
        for kind in kinds:
            mesh.materials.append(materials[kind])
        for f,(kind,_,smooth) in zip(mesh.polygons,polys):
            f.use_smooth = smooth
            f.material_index = kinds.index(kind)
        mesh.update()
        uv = mesh.uv_layers.new(name='Surface')
        for f in mesh.polygons:
            axis = max(range(3),key=lambda j:abs(f.normal[j]))
            repeat = .8 if kinds[f.material_index] in (STONE,DARK) else 1.
            for k in f.loop_indices:
                p = mesh.vertices[mesh.loops[k].vertex_index].co
                u,v = ((p.y,p.z),(p.x,p.z),(p.x,p.y))[axis]
                uv.data[k].uv = (u/repeat,v/repeat)
        for tri in mesh.loop_triangles:
            group = groups[kinds[tri.material_index]]
            for k in tri.loops:
                x,y,z = mesh.vertices[mesh.loops[k].vertex_index].co
                u,v = uv.data[k].uv
                n = mesh.corner_normals[k].vector
                if n.dot(tri.normal) < .1:
                    n = tri.normal
                group.append([round(q,5) for q in (100*x,-100*y,100*z,u,-v,n.x,-n.y,n.z)])
        if LOD:
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(mesh)
    print('PORTO_BOAVISTA_DETAIL', LOD, {k:len(rows)//3 for k,rows in groups.items()})
    return groups


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sculpt = runpy.run_path(str(HERE/'sculpt.py'))['apply']
    oars = runpy.run_path(str(HERE/'oars.py'))['apply']
    materials = {name:source_material(name) for name in (STONE,DARK,CAST,RUB)}
    levels = {}
    for LOD in (2,1,0):
        parts.clear()
        masonry()
        paving()
        laurels()
        boat()
        carriage()
        standards()
        sculpt(LOD,local,join,tube,CAST)
        oars(LOD,surface,join,tube,CAST,RUB)
        levels[LOD] = export(materials)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Relief.blend'),compress=True)
    data = json.dumps([levels[i] for i in range(3)],separators=(',',':'))
    # A running editor rehearsal can read the previous complete exchange
    # while the replacement is still being written.
    pending = HERE/'Relief.json.tmp'
    pending.write_text(data,encoding='utf8')
    pending.replace(HERE/'Relief.json')
