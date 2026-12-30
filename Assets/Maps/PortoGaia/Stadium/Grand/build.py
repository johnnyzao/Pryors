"""Blender 4.5, metres, axes preserved by the direct triangle export."""
from math import asin, atan2, cos, degrees, pi, sin, sqrt
import gzip
import json
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
mats = {}
for key, scale in dict(Concrete=3, stone=.8, steel=1, lamp=1, glass=1.6, navy=1, ivory=1.5).items():
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    def texture(channel):
        if key == 'Concrete':
            path = ROOT/'Assets/Environments/Shared/Town'/('T_Town_Concrete_'+channel+'.png')
        else:
            path = ROOT/'Assets/Shared/Materials/Dock07'/key/(key+'_'+channel.lower()+'.png')
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(path))
        if channel != 'BaseColor':
            tex.image.colorspace_settings.name = 'Non-Color'
        tex.location = (-900, 400-300*len(nodes))
        return tex.outputs[0]
    link(texture('BaseColor'),shader.inputs['Base Color'])
    normal = nodes.new('ShaderNodeNormalMap')
    source = texture('Normal')
    if key == 'Concrete':
        flip = nodes.new('ShaderNodeVectorMath')
        flip.operation = 'MULTIPLY_ADD'
        flip.inputs[1].default_value = (1,-1,1)
        flip.inputs[2].default_value = (0,1,0)
        link(source,flip.inputs[0])
        source = flip.outputs[0]
    link(source,normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])
    split = nodes.new('ShaderNodeSeparateColor')
    link(texture('ORM'),split.inputs[0])
    link(split.outputs[1],shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])
    mats[key] = (mat,scale)

grass = bpy.data.materials.new('Grass')
grass.use_nodes = True
# Match the city pitch override using the project's existing turf. UV0 remains
# continuous at four metres per repeat for the Unreal wear and mowing masks.
nodes, link = grass.node_tree.nodes, grass.node_tree.links.new
shader = nodes.get('Principled BSDF')
uv_node = nodes.new('ShaderNodeTexCoord')
scale = nodes.new('ShaderNodeVectorMath')
scale.operation = 'SCALE'
scale.inputs['Scale'].default_value = 4/2.3
link(uv_node.outputs['UV'],scale.inputs[0])
checker = nodes.new('ShaderNodeTexChecker')
checker.inputs['Color1'].default_value = (.71,1.00,.80,1)
checker.inputs['Color2'].default_value = (.98,1.39,1.09,1)
checker.inputs['Scale'].default_value = 4/2.375
link(uv_node.outputs['UV'],checker.inputs[0])
mix = nodes.new('ShaderNodeMixRGB')
mix.blend_type = 'MULTIPLY'
mix.inputs[0].default_value = 1
link(checker.outputs[0],mix.inputs[2])
for channel in ('BaseColor','Normal'):
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(ROOT/'Assets/Environments/Street/Ground/tex'/('T_GroundTurf_'+channel+'.png')))
    link(scale.outputs[0],tex.inputs[0])
    if channel == 'BaseColor':
        link(tex.outputs[0],mix.inputs[1])
        link(mix.outputs[0],shader.inputs['Base Color'])
    else:
        tex.image.colorspace_settings.name = 'Non-Color'
        flip = nodes.new('ShaderNodeVectorMath')
        flip.operation = 'MULTIPLY_ADD'
        flip.inputs[1].default_value = (1,-1,1)
        flip.inputs[2].default_value = (0,1,0)
        link(tex.outputs[0],flip.inputs[0])
        normal = nodes.new('ShaderNodeNormalMap')
        normal.inputs['Strength'].default_value = .29
        link(flip.outputs[0],normal.inputs['Color'])
        link(normal.outputs[0],shader.inputs['Normal'])
shader.inputs['Roughness'].default_value = .87
mats['Grass'] = (grass,4)
C,S,G,F,D = 'Concrete','stone','glass','steel','lamp'
levels, solids = [], []
def face(k, points, outward):
    p = list(map(Vector, points))
    normal = (p[1]-p[0]).cross(p[2]-p[0])
    assert normal.length > 1e-7
    if normal.dot(Vector(outward)) < 0:
        p.reverse()
    faces.append((k,p))

def solid(x,y,z,X,Y,Z):
    if lod == 0:
        assert x<X and y<Y and z<Z
        solids.append([round(v*100,3) for v in (x,y,z,X,Y,Z)])

B, W = 'navy', 'ivory'
UP = Vector((0, 0, 1))
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
SEG = pi / 64
DECK = 4.54
GRID = (1, 2, 4)
PLAZA = (33, 39)
GLASS = (26, 30)
PUBLIC = (32,64)
HALL = (28,68)
CORE = (16.6,20.6)
PASSAGES = (41,48,55)
BACK = -13.6
SERVICE_END = BACK-.26-12.20


def ellipse(i, rx, ry, z=0):
    return Vector((rx*cos(i*SEG), ry*sin(i*SEG), z))


def at_z(p, z):
    return Vector((p.x, p.y, z))


def beam(k, a, b, r, sides=4, caps=False):
    """Prismatic section or tubular chord, with caps only on exposed ends."""
    a, b = Vector(a), Vector(b)
    v = (b-a).normalized()
    u = UP.cross(v).normalized() if abs(v.z) < .999 else X.copy()
    w = v.cross(u)
    if sides == 4:
        rim = [r*d for d in (u+w, w-u, -u-w, u-w)]
    else:
        rim = [r*(u*cos(2*pi*i/sides)+w*sin(2*pi*i/sides)) for i in range(sides)]
    for i, d in enumerate(rim):
        e = rim[i-1]
        face(k, [a+d, b+d, b+e, a+e], d+e)
    if caps:
        for p, direction in ((a, -v), (b, v)):
            face(k, [p+d for d in rim], direction)


def block(a, b, depth, height, lap=0):
    """Box in centimetres about its own centre, followed by Unreal yaw."""
    if lod:
        return
    x, y, z = (a+b)/2
    v = b-a
    assert abs(v.z) < .0001
    half = v.length/2 + lap
    solid(x-half, y-depth/2, z, x+half, y+depth/2, z+height)
    solids[-1].append(round(degrees(atan2(v.y, v.x)), 6))


def frame(i, rx, ry, radial=False):
    """Tangent and outward coordinates at the facade or the column line."""
    origin = ellipse(i, rx, ry)
    tangent = Vector((-sin(i*SEG),cos(i*SEG),0)) if radial else Vector((-rx*sin(i*SEG), ry*cos(i*SEG), 0)).normalized()
    out = tangent.cross(UP)

    def point(u, v, h):
        return origin+tangent*u+out*v+UP*h

    def trim(k, x, x1, y, y1, z, z1, collide=False):
        a, b = point(x, y, z), point(x1, y, z)
        c, d = point(x1, y1, z), point(x, y1, z)
        h = UP*(z1-z)
        for p, q, n in ((a,b,-out), (b,c,tangent), (c,d,out), (d,a,-tangent)):
            face(k, [p,q,q+h,p+h], n)
        face(k, [a,b,c,d], -UP)
        face(k, [a+h,b+h,c+h,d+h], UP)
        if collide:
            block((a+d)/2, (b+c)/2, y1-y, z1-z)

    return point, trim


def band(k, i, j, a, b, out=UP):
    face(k, [ellipse(i,*a), ellipse(j,*a), ellipse(j,*b), ellipse(i,*b)], out)


def gate(i):
    """Public gates have open centres with the leaves stowed behind the rails."""
    p, trim = frame(i, *GLASS)
    closed = i not in PUBLIC
    if closed:
        trim(D, -3.14, 3.14, -.34, .085, 0, 3.25, True)
    else:
        trim(D, -3.14, 3.14, -.35, .085, 2.85, 3.25, True)
        for x in (-2.176,2.176):
            trim(D,x-.965,x+.965,-.36,.085,0,2.85,True)
            trim(G,x-.708,x+.708,-.425,-.36,.19,2.58)
            for h in (.12,1.08,2.58):
                trim(F,x-.733,x+.733,-.47,-.424,h,h+.079)
            trim(F,x-.73,x+.73,-.462,-.38,2.73,2.81)
        trim(F,-1.34,1.34,-.398,.14,2.807,2.887)
        trim(W,-1.05,1.05,-.305,.03,2.79,2.807)
    trim(C, -3.27, 3.27, -.38, .32, 3.14, 3.52)
    trim(F, -3.32, 3.32, -.38, .58, 3.48, 3.59)
    for s in (-1, 1):
        if closed:
            m = s*.652
            trim(G, m-.61, m+.61, .086, .12, .155, 2.46)
            trim(F, m-.611, m+.611, .09, .144, .036, .17)
        if lod < 2:
            for x in (s*1.32, s*3.04):
                trim(S, x-.095, x+.095, -.28, .235, 0, 3.14)
            # Perforated sliding panels, bottom guides and track.
            m = s*2.18
            for z in (.14, 1.16, 2.41):
                trim(F, m-.775, m+.775, .105, .172, z, z+.07)
            count = 11 if not lod else 6
            for n in range(count):
                x = m+1.48*(n/(count-1)-.5)
                beam(F, p(x,.18,.09), p(x,.18,2.52), .023 if not lod else .042)
            x = s*(.163 if closed else 1.32)
            beam(F, p(x,.245,.84), p(x,.245,1.58), .026, 8, True)
            for z in (.90, 1.52):
                beam(F, p(x,.113,z), p(x,.25,z), .021, 6)
        if not lod:
            for z in (.25, 1.15, 2.15):
                x = s*1.227
                trim(F, x-.042, x+.042, .12, .173, z, z+.132)
            x = s*1.32
            trim(D, x-.066, x+.066, .235, .282, 1.05, 1.30)
            trim(G, x-.05, x+.05, .282, .29, 1.18, 1.27)
            trim(F, x-.038, x+.038, .282, .29, 1.109, 1.133)
            if closed:
                trim(F, s*.65-.61, s*.65+.61, .12, .132, 1.365, 1.39)
            # Fixed transom and individual, unlit downlight housings.
            trim(G, s*1.49-1.42, s*1.49+1.42, .09, .112, 2.61 if closed else 2.92, 3.085)
            trim(D, s*1.72-.52, s*1.72+.52, .31, .49, 3.41, 3.49)
            trim(W, s*1.72-.486, s*1.72+.486, .34, .46, 3.39, 3.41)
    if lod < 2:
        if closed:
            trim(F, -3.06, 3.06, .091, .23, 2.495, 2.586)
            trim(F, -.038, .038, .09, .155, .04, 2.49)
        trim(S, -3.13, 3.13, .087, .365, .002, .022)
    if not lod:
        for x in (-2.77,-1.59,1.59,2.77):
            trim(F, x-.057, x+.057, .144, .235, .025, .14)
        # Recessed grate and walking strips on each approach.
        trim(D, -3.13, 3.13, .379, .565, .001, .01)
        for v in (.403,.463,.523):
            trim(F, -3.13, 3.13, v, v+.019, .01, .018)
        for s in (-1,1):
            for j in range(3):
                x = s*(1.28+.32*j)
                face(B, [p(u,v,.009) for u,v in
                         ((x-.065,.63),(x+.065,.63),(x+.065,5.08),(x-.065,5.08))], UP)


def plinth():
    # Keep every vertex of the common boundary even at the last LOD.
    for i in range(128):
        j = i+1
        out = ellipse(i+.5, 1, 1)
        public = any(i in (g-1,g) for g in PUBLIC)
        band(S, i,j, (*PLAZA,-5), (*PLAZA,0), out)
        band(S, i,j, (*PLAZA,0), (25.78,29.78,0))
        if not lod:
            for radii, z, depth, top, projection in (
                    (PLAZA,-5,10,0,0), (GLASS,2.85 if public else 0,.26,DECK,.095)):
                a, b = ellipse(i,*radii,z), ellipse(j,*radii,z)
                inward = UP.cross(b-a).normalized()*(depth*.5-projection)
                block(a+inward, b+inward, depth, top-z, .045)
            for k, x, w, z in ((D,32.28,.19,.003),(F,32.22,.025,.006),
                               (F,32.15,.025,.006),(S,26.78,.26,.004)):
                band(k, i,j, (x,x+6 if x>30 else x+4,z),
                     (x-w,x-w+(6 if x>30 else 4),z))
            if i%2 == 0 and min(i%32,32-i%32)>2:
                p, q = ellipse(i,26.8,30.8,.003), ellipse(i,32.08,38.08,.003)
                d = UP.cross(q-p).normalized()*.012
                face(D, [p+d,q+d,q-d,p-d], UP)
        # The glass line and the underside of the overhanging concourse.
        gate_bay = min((i+.5)%32, 32-(i+.5)%32) < 2
        service = i%16 in (7,8)
        if not public:
            band(S,i,j,(26,30,0),(26,30,.25),out)
            band(D if service else G,i,j,(26,30,.25),(26,30,3.54),out)
        else:
            band(C,i,j,(26,30,2.85),(26,30,3.54),out)
        band(B,i,j,(26,30,3.54),(26,30,3.86),out)
        band(C,i,j,(26,30,3.86),(26,30,4.12),out)
        band(C,i,j,(29.92,34.4,4.12),(26,30,4.12),-UP)
        band(C,i,j,(29.92,34.4,4.12),(29.92,34.4,DECK+.31),out)
        band(C,i,j,(29.92,34.4,DECK+.31),(29.63,34.11,DECK+.31))
        band(C,i,j,(29.63,34.11,DECK+.31),(29.63,34.11,DECK),-out)
        band(C,i,j,(29.63,34.11,DECK),(20.0,26.5,DECK))
        if lod == 2:
            continue
        band(F,i,j,(29.94,34.42,4.76),(29.94,34.42,4.87),out)
        band(D,i,j,(29.87,34.35,4.102),(29.67,34.15,4.102),-UP)
        if not gate_bay:
            beam(F,ellipse(i,26.035,30.035,.13),ellipse(i,26.035,30.035,3.54),.048)
            for z in (.22,2.58,3.48):
                band(F,i,j,(26.05,30.05,z),(26.05,30.05,z+.076),out)
            if service:
                # The eight shutter bays are full height, with a folded rail at the foot.
                for n in range(14 if not lod else 5):
                    z = .31+n*(.216 if not lod else .62)
                    band(F,i,j,(26.015,30.015,z),(26.082,30.082,z+.073),out)
            elif not lod:
                for z in (2.76,2.96,3.16,3.36):
                    band(D,i,j,(26.02,30.02,z),(26.12,30.12,z+.075),out)
                if i%4==0:
                    beam(C,ellipse(i,26.05,30.05,0),ellipse(i,26.05,30.05,4.12),.135)
        if not lod:
            beam(D,ellipse(i,29.922,34.402,4.12),ellipse(i,29.922,34.402,4.76),.014)
            for z in (5.16,5.63):
                beam(F,ellipse(i,29.78,34.26,z),ellipse(j,29.78,34.26,z),.033)
            beam(F,ellipse(i,29.78,34.26,4.85),ellipse(i,29.78,34.26,5.66),.027)
    for i in range(0,128,32):
        gate(i)
    # Interior collision follows the inner wall and the floor/ceiling slabs.
    # No solid fill behind the glazing may intrude into the public concourse.
    # Leave the quadrant in front of the new service wall hollow. A strip
    # ends behind the wall even at its corner nearest the playable room.
    for j in range(-9,10):
        x = CORE[0]*sqrt(1-((abs(2*j)+1)/CORE[1])**2)
        edge = max(-x,2*j+1-sqrt(2)*(18.6+SERVICE_END-.12))
        if edge < x:
            solid(edge,2*j-1,-5,x,2*j+1,DECK)


# The direct export preserves XYZ positions. Blender and Unreal have opposite
# handedness, so mirror only the glyphs across the gate centre for Unreal.
number_font = bpy.data.fonts.load(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
lights = []


def number_plate(i,number):
    p,trim = frame(i,29.92,34.4)
    trim(D,-1.15,1.15,.016,.205,3.54,5.67)
    trim(B,-1.085,1.085,.205,.243,3.62,5.59)
    for x in (-.88,.88):
        trim(F,x-.067,x+.067,-.24,.05,3.82,5.60)
    if lod==2:
        return
    trim(F,-1.19,1.19,-.145,.68,5.65,5.73)
    trim(D,-.918,.918,.34,.612,5.49,5.65)
    trim(W,-.849,.849,.377,.58,5.47,5.49)
    record_light(p(0,.813,5.27))
    record_light(frame(i,*GLASS)[0](0,.91,3.085))
    if not lod:
        for x in (-1.005,1.005):
            for h in (3.74,5.454):
                beam(F,p(x,.241,h),p(x,.281,h),.028,6,True)
    curve = bpy.data.curves.new('Gate digits','FONT')
    curve.font = number_font
    curve.resolution_u = 5 if not lod else 3
    curve.body = f'{number:02}'
    curve.extrude = .016
    source = bpy.data.objects.new('Digits',curve)
    bpy.context.collection.objects.link(source)
    bpy.context.view_layer.update()
    geometry = source.to_mesh()
    geometry.calc_loop_triangles()
    coords = [v.co.copy() for v in geometry.vertices]
    low = Vector(tuple(min(c[a] for c in coords) for a in range(3)))
    high = Vector(tuple(max(c[a] for c in coords) for a in range(3)))
    middle = (low+high)*.5
    scale = min(1.44/(high.y-low.y),1.76/(high.x-low.x))
    def vertex(index):
        x,y,z = (coords[index]-middle)*scale
        return p(x,.258+z-((low.z-middle.z)*scale),4.56+y)
    for tri in geometry.loop_triangles:
        if tri.normal.z<-.9:
            continue
        pts = [vertex(k) for k in tri.vertices]
        if (pts[1]-pts[0]).cross(pts[2]-pts[0]).length<1e-7:
            continue
        mirrors[len(faces)] = 1 if i%64==0 else 0
        faces.append((W,pts))
    source.to_mesh_clear()
    bpy.data.objects.remove(source,do_unlink=True)
    bpy.data.curves.remove(curve)


def hall_point(i,d,z=0):
    return ellipse(i,26-d,30-d,z)


def record_light(p):
    if not lod:
        lights.append([round(x,4) for x in p])


def service_landing(i,sign):
    """Three real risers up to the cashier window in each end bay."""
    p, local = frame(i,21.3,25.3,radial=True)

    def trim(k,a,b,y,Y,z,Z,collide=False):
        x,X = sorted((sign*a,sign*b))
        local(k,x,X,y,Y,z,Z,collide)

    trim(C,-.20,0,-4.7,4.52,0,4.12,True)
    trim(S,0,.048,-4.7,4.49,0,.39)
    trim(B,0,.07,-4.7,4.49,2.96,3.24)
    trim(S,0,1.66,-1.72,1.72,0,.45,True)
    trim(S,1.66,2.08,-1.72,1.72,0,.30,True)
    trim(S,2.08,2.5,-1.72,1.72,0,.15,True)
    trim(D,0,.11,-1.66,1.66,.47,2.78)
    trim(G,.11,.14,-1.52,1.52,1.51,2.62)
    trim(C,.11,.28,-1.63,1.63,.45,1.41,True)
    trim(S,.09,.43,-1.7,1.7,1.41,1.52,True)
    trim(F,.14,.205,-.054,.054,1.52,2.71)
    trim(F,.14,.19,-1.56,1.56,2.28,2.36)
    for s in (-1,1):
        m = s*1.72
        trim(C,0,1.66,m-.084,m+.084,0,1.14,True)
        beam(F,p(sign*.35,m,1.42),p(sign*1.46,m,1.42),.037,6,True)
        beam(F,p(sign*1.46,m,1.42),p(sign*2.50,m,1.00),.037,6,True)
        for u,h in ((.35,1.42),(1.46,1.42),(2.44,1.04)):
            beam(F,p(sign*u,m,0),p(sign*u,m,h),.033)
        trim(F,1.66,2.52,m-.05,m+.05,0,.15,True)
        if not lod:
            m = s*.784
            trim(D,.21,.38,m-.23,m+.23,1.52,1.56)
            trim(F,.21,.36,m-.20,m+.20,1.56,1.57)
            trim(F,.15,.19,m-.07,m+.07,1.85,1.99)
            for x in (-.033,0,.033):
                trim(D,.19,.207,m+x-.007,m+x+.007,1.86,1.98)
    if not lod:
        for x,h in ((1.66,.45),(2.08,.30),(2.50,.15)):
            trim(D,x-.082,x-.026,-1.66,1.66,h,h+.006)
        trim(D,.02,.57,-1.78,1.78,2.75,2.85)
        trim(W,.17,.49,-1.48,1.48,2.714,2.75)
    record_light(p(sign*.75,0,2.54))


def concourse():
    """The full public quarter between gates one and two, with two escape lanes."""
    for i in range(*HALL):
        j = i+1
        out = ellipse(i+.5,1,1)
        opening = any(i in (g-1,g) for g in PUBLIC)
        portal = any(g-2<=i<g+2 for g in PASSAGES)
        service = i%16 in (7,8)
        band(S,i,j,(25.78,29.78,0),(*CORE,0))
        band(W,i,j,(26,30,4.12),(*CORE,4.12),-UP)
        if not opening:
            band(S,i,j,(25.84,29.84,0),(25.84,29.84,.26),-out)
            band(D if service else G,i,j,(25.84,29.84,.26),(25.84,29.84,3.54),-out)
        else:
            band(C,i,j,(25.84,29.84,2.85),(25.84,29.84,3.54),-out)
        band(B,i,j,(25.84,29.84,3.54),(25.84,29.84,4.12),-out)
        bands = ((C,3.48,4.12),) if portal else ((S,0,.44),(C,.44,2.97),(B,2.97,3.25),(C,3.25,4.12))
        for k,z,Z in bands:
            band(k,i,j,(*CORE,z),(*CORE,Z),out)
            if 37<=i<59:
                band(k,i,j,(CORE[0]-.25,CORE[1]-.25,z),(CORE[0]-.25,CORE[1]-.25,Z),-out)
        if portal:
            band(F,i,j,(*CORE,3.48),(CORE[0]-.25,CORE[1]-.25,3.48),-UP)
            band(F,i,j,(CORE[0]+.10,CORE[1]+.10,.004),(CORE[0]-.22,CORE[1]-.22,.004))
            for u,side in ((i,-1),(j,1)):
                if any(u==g+side*2 for g in PASSAGES):
                    a = ellipse(u,*CORE)
                    beam(C,a,at_z(a,3.48),.17)
                    trim_edge = a-ellipse(u,.15,.15)
                    block(a,trim_edge,.34,3.48,.10)
        if not lod:
            a,b = hall_point(i,4.7,-5),hall_point(j,4.7,-5)
            block(a,b,9.78,5,.36)
            block(at_z(a,4.12),at_z(b,4.12),9.78,DECK-4.12,.36)
            a,b = ellipse(i,*CORE),ellipse(j,*CORE)
            inward = UP.cross(b-a).normalized()*.18
            z = 3.48 if portal else 0
            block(at_z(a+inward,z),at_z(b+inward,z),.39,4.12-z,.025)
        if lod==2:
            continue
        if not opening:
            beam(F,hall_point(i,.17,.20),hall_point(i,.17,3.54),.046)
            for h in (.24,2.55,3.51):
                beam(F,hall_point(i,.19,h),hall_point(j,.19,h),.043)
        for d in (1.14,8.52):
            band(D,i,j,(26-d,30-d,.003),(25.93-d,29.93-d,.003))
        if not lod:
            if not portal:
                beam(F,hall_point(i,9.36,.44),hall_point(j,9.36,.44),.032)
                beam(D,hall_point(i,9.385,.455),hall_point(i,9.385,2.975),.017)
            for d in (.92,1.15):
                beam(F,hall_point(i,d,3.61),hall_point(j,d,3.61),.051,6)
            if i%2==0:
                beam(D,hall_point(i,.81,3.57),hall_point(i,1.26,3.57),.031)
                beam(F,hall_point(i,1.04,3.58),hall_point(i,1.04,4.12),.028)
                a,b = hall_point(i,.28,.002),hall_point(i,9.35,.002)
                d = UP.cross(b-a).normalized()*.012
                face(D,[a-d,b-d,b+d,a+d],UP)
        if i%4==0 and i>28:
            beam(C,hall_point(i,.14,3.93),hall_point(i,9.43,3.93),.187)
    for i,sign in ((28,1),(68,-1)):
        service_landing(i,sign)

    for i in range(32,65,4):
        # The recessed luminaires are clear of beams and the rainwater run.
        for depth in (2.31,7.36):
            p,trim = frame(i,26-depth,30-depth)
            trim(D,-.85,.85,-.233,.233,3.58,3.75)
            trim(W,-.79,.79,-.172,.172,3.55,3.58)
            if not lod:
                for x in (-.71,.71):
                    trim(F,x-.032,x+.032,-.24,.24,3.53,3.77)
            record_light(p(0,0,3.28))
        if i in PUBLIC:
            continue
        p,trim = frame(i,21.47,25.47)
        # Paired loading piers alternate with waist-high masonry returns.
        trim(C,-.414,.414,-.435,.435,0,3.76,True)
        trim(S,-.475,.475,-.478,.478,.006,.42,True)
        trim(B,-.425,.425,-.449,.449,2.98,3.24)
        trim(C,-.64,.64,-.68,.68,3.41,3.77)
        side = 1 if i%8 else -1
        h = 1.05
        m = side*.84
        if i!=48:
            trim(C,-.383,.383,m-.406,m+.406,0,h,True)
            trim(S,-.414,.414,m-.428,m+.428,h,h+.079,True)
        if not lod:
            trim(D,-.27,.27,.435,.514,2.58,2.86)
            trim(W,-.224,.224,.514,.543,2.636,2.803)
            for x in (-.346,.346):
                trim(F,x-.022,x+.022,-.465,-.435,.424,2.96)
        if i==48:
            # The objective has shielded sides and an open rear escape.
            p,trim = frame(48,*CORE,radial=True)
            for x in (-1.83,1.81):
                trim(C,x-.145,x+.145,-.31,1.62,0,3.49,True)
                trim(B,x-.149,x+.149,-.30,1.63,.204,.45)
            trim(D,-2,2,-.18,1.65,3.4,3.49,True)
            trim(W,-.67,.67,.54,.79,3.36,3.40)
            record_light(p(0,.66,3.125))
    # Only the end shutters remain closed. The middle bays serve the hall.
    for i in (35,61):
        p, trim = frame(i,*CORE)
        trim(D,-1.34,1.34,-.14,.093,0,2.85,True)
        for x in (-1.34,1.34):
            trim(S,x-.112,x+.112,-.16,.205,0,2.88,True)
        trim(C,-1.48,1.48,-.17,.264,2.67,2.946)
        if not lod:
            for j in range(17):
                z = .08+.15*j
                face(F,[p(x,y,h) for x,y,h in ((-1.23,.112,z),(1.23,.112,z),
                     (1.23,.151,z+.043),(-1.23,.151,z+.043))],p(0,1,0)-p(0,0,0))
            trim(F,-1.245,1.245,.105,.17,.03,.118)
            for x in (-.79,.79):
                trim(F,x-.125,x+.125,.095,.193,.54,.582)
    for i in (38,44,52,58):
        p,trim = frame(i,*CORE)
        trim(F,-.524,.524,-.045,.076,.75,2.33)
        trim(D,-.46,.46,.076,.105,.825,2.26)
        if not lod:
            for j in range(7):
                trim(F,-.37,.37,.105,.139,1.62+j*.08,1.651+j*.08)
            trim(S,-.363,.363,.106,.134,.92,1.46)
            trim(F,.21,.303,.134,.189,1.08,1.31)
    concession_hall()


def concession_hall():
    """A two-sided concourse under the seating deck, with three open bays."""
    p,trim = frame(48,*CORE,radial=True)
    tangent = p(1,0,0)-p(0,0,0)
    normal = p(0,1,0)-p(0,0,0)
    front = [ellipse(i,*CORE) for i in range(37,60)]
    columns = [(a-front[11]).dot(tangent) for a in front]
    left,right = columns[0],columns[-1]
    for j,(a,b) in enumerate(zip(front,front[1:])):
        a0,b0 = p(columns[j],BACK,0),p(columns[j+1],BACK,0)
        floor = [a0,b0,b,a]
        face(S,floor,UP)
        face(W,[at_z(q,4.12) for q in floor],-UP)
        if not lod and j%2==1:
            beam(D,a0,a,.012)
    # One slab spans the floor and another spans the soffit. Their front
    # edges overlap the existing floor collision but do not close a doorway.
    for z,Z in ((-5,0),(4.12,DECK)):
        block(p(left,(BACK+.32)*.5,z),p(right,(BACK+.32)*.5,z),.32-BACK,Z-z,.04)
    for x,end,side in ((left,front[0],-1),(right,front[-1],1)):
        top = (end-front[11]).dot(normal)
        edge = x+side*.24
        trim(C,min(x,edge),max(x,edge),BACK-.04,top+.06,0,4.12,True)
        trim(C,x-.18,x+.18,top-.33,top,0,4.12,True)
        for k,z,Z in ((S,0,.47),(B,2.88,3.22)):
            trim(k,x-.034,x+.034,BACK,top,z,Z)
        if not lod:
            for j in range(1,6):
                y = BACK+(top-BACK)*j/6
                trim(D,x-.018,x+.018,y-.013,y+.013,.47,2.88)
    for a,b in ((left-.24,-8.5),(-4.7,4.7),(8.5,right+.24)):
        trim(C,a,b,BACK-.26,BACK,0,4.12,True)
        for k,z,Z in ((S,0,.48),(B,2.88,3.22),(F,3.22,3.26)):
            trim(k,a,b,BACK-.30,BACK+.045,z,Z)
    for x in (-6.6,6.6):
        trim(C,x-1.9,x+1.9,BACK-.26,BACK,3.48,4.12,True)
        trim(F,x-1.9,x+1.9,BACK-.30,BACK+.04,3.38,3.48,True)
        for u in (x-1.9,x+1.9):
            trim(F,u-.082,u+.082,BACK-.33,BACK+.06,0,3.4,True)
    for x in (0,):
        # Rib with a closed back-of-house roller shutter and a metal sill.
        trim(D,x-1.74,x+1.74,BACK+.02,BACK+.122,0,2.86,True)
        for s in (-1,1):
            u = x+s*1.72
            trim(F,u-.085,u+.085,BACK+.06,BACK+.185,0,2.86)
        trim(C,x-1.86,x+1.86,BACK+.03,BACK+.27,2.72,2.87)
        trim(F,x-1.66,x+1.66,BACK+.12,BACK+.19,0,.10)
        if not lod:
            for j in range(16):
                h = .15+j*.159
                face(F,[p(x+u,BACK+y,z) for u,y,z in
                     ((-1.64,.125,h),(1.64,.125,h),(1.64,.162,h+.041),(-1.64,.162,h+.041))],normal)
            for u in (-.88,.88):
                trim(F,x+u-.123,x+u+.123,BACK+.14,BACK+.21,.58,.626)
    for x in (-8.65,-3.36,3.36,8.65):
        # Cast ribs tie the deck to the rear wall.
        trim(C,x-.196,x+.196,BACK,BACK+.32,0,4.12,True)
        trim(C,x-.20,x+.20,BACK,-3.68,3.76,4.12)
        trim(S,x-.207,x+.207,BACK,BACK+.35,0,.48)
    # Shuttered food counter. Two stone ledges extend past the opaque
    # central section so a player can leave cover on either shoulder.
    trim(C,-2.86,2.86,-4.46,-3.42,0,1.02,True)
    trim(S,-2.96,2.96,-4.55,-3.33,1.02,1.12,True)
    trim(D,-1.62,1.62,-4.21,-3.76,1.12,3.04,True)
    trim(C,-1.95,1.95,-4.49,-3.48,2.95,4.12,True)
    trim(B,-2.15,2.15,-4.64,-3.30,2.71,3.04,True)
    for x in (-1.71,1.71):
        trim(F,x-.115,x+.115,-4.30,-3.67,1.12,2.71,True)
    for y,sgn in ((-3.76,1),(-4.21,-1)):
        if not lod:
            for j in range(14):
                z = 1.16+j*.108
                face(F,[p(x,y+t*sgn,h) for x,t,h in
                    ((-1.60,.004,z),(1.60,.004,z),(1.60,.039,z+.036),(-1.60,.039,z+.036))],normal*sgn)
            for x in (-.86,.86):
                trim(F,x-.10,x+.10,y-.067,y+.067,1.23,1.27)
    for y in (-3.415,-4.465):
        trim(B,-2.77,2.77,y-.018,y+.018,.16,.91)
        if not lod:
            for j in range(13):
                x = (j-6)*.43
                trim(F,x-.012,x+.012,y-.024,y+.024,.15,.915)

    # Offset returns support two extraction shafts. They break up views
    # from the doors without partitioning the centre or the rear crossing.
    for side,y in ((1,-7.22),(-1,-9.20)):
        x = side*6.38
        shaft = x+side*.96
        trim(C,x-1.45,x+1.45,y-.46,y+.46,0,.99,True)
        trim(S,x-1.50,x+1.50,y-.51,y+.51,.99,1.09,True)
        trim(C,shaft-.424,shaft+.424,y-.42,y+.42,1.09,4.12,True)
        trim(B,shaft-.435,shaft+.435,y-.43,y+.43,2.88,3.22)
        trim(F,shaft-.65,shaft+.65,y-.66,y+.66,3.65,3.83)
        for s in (-1,1):
            v = y+s*.435
            trim(D,shaft-.35,shaft+.35,v-.018,v+.018,1.54,2.63)
            if not lod:
                for j in range(10):
                    h = 1.62+.095*j
                    trim(F,shaft-.302,shaft+.302,v-.044,v+.044,h,h+.033)
            if not lod:
                v = y+s*.468
                trim(B,x-1.39,x+1.39,v-.010,v+.010,.16,.87)
                for j in range(7):
                    u = x+(j-3)*.417
                    trim(F,u-.012,u+.012,v-.014,v+.014,.16,.87)
    # Exposed services and fixed luminaires run across the two clear lanes.
    for v in (-5.85,-10.97):
        if not lod:
            for y in (v-.48,v-.64):
                beam(F,p(left,y,3.68),p(right,y,3.68),.055,6)
            for x in range(-8,9,2):
                beam(D,p(x,v-.77,3.59),p(x,v-.34,3.59),.031)
                beam(D,p(x,v-.55,3.59),p(x,v-.55,4.12),.029)
        for x in (-6.08,0,6.08):
            trim(D,x-1,x+1,v-.24,v+.24,3.64,3.82)
            trim(W,x-.94,x+.94,v-.183,v+.183,3.60,3.64)
            if not lod:
                for u in (x-.72,x+.72):
                    trim(F,u-.031,u+.031,v-.04,v+.04,3.82,4.12)
            record_light(p(x,v,3.32))
    for x in (-5.45,5.45):
        trim(D,x-.71,x+.71,-3.98,-3.59,3.68,3.85)
        trim(W,x-.65,x+.65,-3.94,-3.63,3.65,3.68)
        if not lod:
            for u in (x-.52,x+.52):
                trim(F,u-.031,u+.031,-3.82,-3.74,3.85,4.12)
        record_light(p(x,-3.78,3.34))
    loading_hall(p,trim,left,right)


def loading_hall(p,trim,left,right):
    """Two clear links through the transfer hall behind the concessions."""
    end = SERVICE_END
    for z,Z in ((-5,0),(4.12,DECK)):
        mid = (BACK+end)*.5
        block(p(left,mid,z),p(right,mid,z),BACK-end+.12,Z-z,.03)
    for z,k,up in ((0,C,UP),(4.12,W,-UP)):
        face(k,[p(left,end,z),p(right,end,z),p(right,BACK,z),p(left,BACK,z)],up)
    for x in (-6.6,6.6):
        trim(F,x-1.86,x+1.86,BACK-.28,BACK+.012,-.02,.005)
    if not lod:
        for x in (-6,-3,0,3,6):
            beam(D,p(x,end,0),p(x,BACK-.24,0),.011)
        for y in (-16.45,-19.85,-23.25):
            beam(D,p(left,y,0),p(right,y,0),.012)
    # Heavy service doors close off the non-playable back of the bowl.
    trim(C,left-.24,right+.24,end-.24,end,0,4.12,True)
    trim(B,left,right,end,end+.07,.04,.95)
    trim(F,left,right,end+.05,end+.11,.93,1.01)
    for side,x in ((-1,left),(1,right)):
        edge = x+side*.24
        trim(C,min(edge,x),max(edge,x),end,BACK-.24,0,4.12,True)
        trim(B,x-.065,x+.065,end,BACK-.26,.04,.95)
        trim(F,x-.082,x+.082,end,BACK-.26,.93,1.01)
        for y in (-17.35,-22.70):
            trim(C,x-.23,x+.23,y-.23,y+.23,0,4.12,True)
            trim(S,x-.245,x+.245,y-.24,y+.24,.02,.54)
        # Louvered plenums in the rear wall, braced door leaves in the centre.
        u = 6.32*side
        trim(F,u-1.49,u+1.49,end,end+.13,1.27,2.74)
        trim(D,u-1.40,u+1.40,end+.13,end+.15,1.35,2.66)
        if not lod:
            for j in range(12):
                z = 1.4+j*.103
                trim(F,u-1.37,u+1.37,end+.145,end+.19,z,z+.034)
        u = 1.53*side
        trim(D,u-1.525,u+1.525,end+.06,end+.15,0,3.45,True)
        trim(B,u-1.409,u+1.409,end+.15,end+.18,.20,3.34)
        trim(F,u-1.47,u+1.47,end+.17,end+.201,0,.22)
        for z in (.86,2.70):
            trim(F,u-1.46,u+1.46,end+.17,end+.215,z,z+.105)
        if not lod:
            for i in range(-4,5):
                q = u+i*.31
                trim(D,q-.009,q+.009,end+.18,end+.19,.22,3.34)
            q = side*.24
            trim(F,q-.036,q+.036,end+.20,end+.29,1.0,1.56)
    trim(F,-3.28,3.28,end+.08,end+.37,3.38,3.58)
    # Opposing structural piers on staggered grids with low impact walls.
    # Each can be circled. Leave the cross aisle and both entrances open.
    for x,y in ((-3.36,-18.14),(3.36,-21.78)):
        side = 1 if x>0 else -1
        trim(C,x-.63,x+.63,y-.61,y+.61,0,4.12,True)
        trim(S,x-.68,x+.68,y-.66,y+.66,0,.48,True)
        trim(B,x-.64,x+.64,y-.62,y+.62,2.62,3.03)
        trim(C,x-.89,x+.89,y-.88,y+.88,3.48,3.72)
        trim(C,x-.30,x+.30,end,BACK-.26,3.72,4.12)
        a,b = sorted((x+side*.61,x+side*2.88))
        trim(C,a,b,y-.32,y+.32,0,.96,True)
        trim(S,a-.04,b+.04,y-.365,y+.365,.96,1.07,True)
        if not lod:
            for v in (y-.32,y+.32):
                trim(F,a+.10,b-.10,v-.044,v+.044,.55,.72)
                for u in (a+.24,b-.24):
                    trim(D,u-.035,u+.035,v-.05,v+.05,.60,.67)
    for y in (-16.40,-23.53):
        if not lod:
            for v in (y+.56,y+.78):
                beam(F,p(left,v,3.57),p(right,v,3.57),.086,8)
            for x in (-8,-4,0,4,8):
                beam(F,p(x,y+.4,3.46),p(x,y+.94,3.46),.037)
                beam(D,p(x,y+.67,3.46),p(x,y+.67,4.12),.03)
        for x in (-6.55,0,6.55):
            trim(D,x-1.07,x+1.07,y-.25,y+.25,3.64,3.81)
            trim(W,x-1,x+1,y-.18,y+.18,3.58,3.64)
            if not lod:
                for u in (x-.7,x+.7):
                    trim(F,u-.04,u+.04,y-.037,y+.037,3.81,4.12)
            record_light(p(x,y,3.33))


def public_routes():
    def point(i,d):
        return [round(x,4) for x in hall_point(i,d)]
    # The long axes of the tables follow the adjacent walls. The walking
    # paths visit the accessible long faces and never run through furniture.
    loot = [point(i,d)+[round(degrees(i*SEG),4)] for i,d in ((58,8.29),(48,1.04),(38,8.29))]
    mission = point(48,8.14)
    routes = []
    for side in (2.22,6.40):
        path = [point(64,-3),point(64,side)]
        for i in range(63,32,-1):
            if i in (58,38):
                path.extend([point(i,side),point(i,7.15),point(i,side)])
            elif i==50:
                path.append(point(50,side))
                path.append(point(50,2.22))
            elif i==48:
                path.append(point(i,2.22))
            elif i==46:
                path.extend([point(46,2.22),point(46,side)])
            else:
                path.append(point(i,2.22 if 46<i<50 else side))
        path.extend([point(32,side),point(32,-3)])
        routes.append([v for j,v in enumerate(path) if not j or path[j-1]!=v])
    # The frontage remains clear while the two hall crossings avoid B.
    p,_ = frame(48,*CORE,radial=True)
    def room(x,y):
        return [round(n,4) for n in p(x,y,0)]
    start = [point(64,-3)]+[point(i,6.4) for i in range(64,54,-1)]+[point(55,10.45)]
    end = [point(41,10.45)]+[point(i,6.4) for i in range(41,31,-1)]+[point(32,-3)]
    for v in (-6.32,-11.57):
        routes.append(start+[room(4.05,-4.18),room(3.92,v),room(-3.92,v),room(-4.05,-3.7)]+end)
    # Link the mission to the service hall through the former back wall.
    routes.append(start+[room(4.36,-3.72),room(3.95,-2.21),room(0,-2.21),mission,
                         point(48,6.53),point(47,6.53),point(46,6.4)]+
                  [point(i,6.4) for i in range(45,31,-1)]+[point(32,-3)])
    rear = [room(4.05,-4.18),room(3.92,-11.57),room(6.6,-11.57),
            room(6.6,-16.46),room(7.75,-19.97),room(-7.75,-19.97),
            room(-7.75,-16.46),room(-6.6,-15.31),room(-6.6,-11.57),
            room(-3.92,-11.57),room(-4.05,-3.70)]
    routes.append(start+rear+end)
    return dict(routes=routes,loot=loot,mission=mission)


def quadrant(i):
    """Fold a 128-station circuit onto one quarter, measured from the side."""
    i %= 128
    return min(i%64,64-i%64), (1 if i<=32 or i>=96 else -1), (1 if i<=64 else -1)


def field_edge(i):
    a, sx, sy = quadrant(i)
    if a <= 16:
        x, y = 13.95, 18.7*a/16
    elif a < 20:
        t = (a-16)*pi/8
        x, y = 11.9+2.05*cos(t), 18.7+2.25*sin(t)
    else:
        x, y = (32-a)*11.9/12, 20.95
    return Vector((sx*x, sy*y, DECK))


def low_rim(i):
    bulge = 1+.17*sin(2*i*SEG)**2
    return ellipse(i, 21.3*bulge, 27.1*bulge, 8.18)


def gallery(i):
    a, sx, sy = quadrant(i)
    return Vector((sx*(20.25-4.10*(a/18)**2), sy*21.8*a/18, 9.91))


def crown(i):
    a = quadrant(i)[0]
    return ellipse(i, 27.4, 31.4, 16.23-5.22*(a/18)**2)


def tiers(i, j, upper):
    """Dark seat banks, concrete gangways and recessed access tunnels."""
    a, b = (gallery, crown) if upper else (field_edge, low_rim)
    start, end = (i,j)
    p, q, r, s = a(i), a(j), b(i), b(j)
    out = ellipse((i+j)/2,1,1)
    aisle = i%8 == 3 if upper else i%8 == 4
    rows = (12,6,3)[lod]
    if not lod and aisle:
        rows *= 2

    def row(k, edge, height):
        front, back = (p,r) if k == start else (q,s)
        return at_z(front.lerp(back,edge), front.z+(back.z-front.z)*height)

    for n in range(rows):
        f, g = n/rows, (n+1)/rows
        if not lod and aisle and 8 <= n < 16:
            continue
        colour = C if aisle or n==rows//2 and not lod else B
        face(colour,[row(i,f,f),row(j,f,f),row(j,f,g),row(i,f,g)],-out)
        face(colour,[row(i,f,g),row(j,f,g),row(j,g,g),row(i,g,g)],UP)
    if not lod and aisle:
        # Solid cheeks and a shadowed landing sit below the cut rows.
        u,v = 1/3,2/3
        for k, side in ((i,1),(j,-1)):
            face(C,[row(k,u,u),row(k,v,u),row(k,v,v),row(k,u,v)],side*UP.cross(out))
            beam(W,row(k,u,v),row(k,v,v),.069)
            beam(F,row(k,0,.097),row(k,u,u+.097),.025)
            for f in (0,u):
                beam(F,row(k,f,f),row(k,f,f+.097),.025)
        face(D,[row(i,u,u),row(j,u,u),row(j,v,u),row(i,v,u)],UP)
        face(D,[row(i,v,u),row(j,v,u),row(j,v,v),row(i,v,v)],-out)
        face(C,[row(i,u,v),row(j,u,v),row(j,v,v),row(i,v,v)],UP)
        beam(W,row(i,u,v),row(j,u,v),.069)
    if upper:
        # Glazed boxes and projecting concrete lips under the high side stands.
        for k,z,Z in ((C,7.98,8.35),(G,8.35,9.55),(C,9.55,9.91)):
            face(k,[at_z(p,z),at_z(q,z),at_z(q,Z),at_z(p,Z)],-out)
        face(C,[at_z(p,7.98),at_z(q,7.98),at_z(s,7.98),at_z(r,7.98)],-UP)
        if lod < 2:
            beam(D,at_z(p,8.35),at_z(p,9.56),.05)
            beam(W,at_z(p,9.86),at_z(q,9.86),.092)
        for k,z,Z in ((C,DECK,5.34),(G,5.34,8.25),(C,8.25,8.67),
                      (G,8.67,9.55),(W,9.55,10.05)):
            face(k,[at_z(r,z),at_z(s,z),at_z(s,Z),at_z(r,Z)],out)
        face(W,[at_z(r,10.05),at_z(s,10.05),s,r],out)
        if lod<2:
            beam(F,at_z(r,5.34),at_z(r,9.56),.068)
            beam(C,at_z(r,8.36),at_z(s,8.36),.128)
            beam(F,r,s,.09)
            if not lod:
                beam(D,at_z(r,6.42),at_z(s,6.42),.038)
                beam(C,at_z(r,DECK),at_z(r,9.79),.14)
                # Recessed high-level ventilation slots.
                if r.z>12.55 and i%3!=0:
                    offset = out*.053
                    beam(D,at_z(r,10.97)+offset,at_z(r.lerp(s,.72),10.97)+offset,.128, caps=True)
                    beam(F,at_z(r,10.98)+offset*3.4,at_z(r.lerp(s,.72),10.98)+offset*3.4,.026)
        for k, sign in ((i,-1),(j,1)):
            if quadrant(k)[0] == 18:
                inner, outer = a(k), b(k)
                face(C,[at_z(inner,7.98),at_z(outer,7.98),outer,inner],sign*UP.cross(out))
    else:
        face('Grass',[(0,0,DECK),p,q],UP)
        face(C,[at_z(r,DECK),at_z(s,DECK),s,r],out)
        if lod < 2:
            beam(W,r,s,.083)
            if quadrant((i+j)/2)[0] > 18:
                beam(F,at_z(r,8.93),at_z(s,8.93),.042)
                beam(F,r,at_z(r,8.93),.039)
                if not lod:
                    beam(F,at_z(r,8.57),at_z(s,8.57),.031)
                    beam(C,at_z(r,DECK),r,.12)
                    beam(F,at_z(r,6.48),at_z(s,6.48),.068)
    if not lod and i%2 == 0:
        l, h = b(i), b(i+2)
        block(at_z(l,DECK),at_z(h,DECK),.44,max(l.z,h.z)-DECK,.05)


def bowl():
    step = GRID[lod]
    for i in range(0,128,step):
        tiers(i,i+step,False)
    for centre in (0,64):
        for i in range(-18,18,step):
            tiers(centre+i,centre+min(18,i+step),True)
    # End screens on a pair of steel legs. Deliberately blank and unlit.
    for sign in (-1,1):
        p, trim = frame(sign*32,24,28.28)
        trim(D,-2.16,2.16,-.15,.15,8.96,10.91)
        if lod<2:
            trim(G,-2.04,2.04,-.173,-.15,9.08,10.79)
        for s in (-1,1):
            beam(F,p(s*1.35,0,DECK),p(s*1.35,0,8.98),.084)


def pitch():
    # A 38 m long scale pitch with a 68:105 aspect and the full set of markings.
    scale = 38/105
    half = 34*scale
    z = DECK+.018

    def line(x,y,x1,y1,w=.108):
        a,b = Vector((x,y,z)),Vector((x1,y1,z))
        d = UP.cross(b-a).normalized()*w/2
        face(W,[a-d,b-d,b+d,a+d],UP)

    def arc(x,y,r,start=0,end=2*pi,count=40):
        for j in range(count):
            a = start+(end-start)*j/count
            b = start+(end-start)*(j+1)/count
            line(x+r*cos(a),y+r*sin(a),x+r*cos(b),y+r*sin(b))

    line(-half,0,half,0)
    line(-.081,0,.081,0,.145)
    arc(0,0,9.15*scale,count=(48,24,16)[lod])
    for s in (-1,1):
        y = s*19
        line(-half,y,half,y)
        line(s*half,-19,s*half,19)
        for d in (16.5*scale,5.5*scale):
            w = d+3.66*scale
            line(-w,y-s*d,w,y-s*d)
            for x in (-w,w):
                line(x,y,x,y-s*d)
        spot = y-s*11*scale
        line(-.081,spot,.081,spot,.145)
        angle = asin(5.5/9.15)
        arc(0,spot,9.15*scale,-s*angle,-s*(pi-angle),12 if not lod else 6)
        height = DECK+2.44*scale
        goal = 3.66*scale
        beam(W,(-goal,y,height),(goal,y,height),.038,caps=True)
        for sign in (-1,1):
            x = sign*goal
            beam(W,(x,y,DECK),(x,y,height),.038)
            beam(F,(x,y,height),(x,y+s*.68,DECK),.023)
            if not lod:
                arc(sign*half,y,scale,0 if sign<0 else pi, -s*pi/2 if sign<0 else pi+s*pi/2,6)
                beam(F,(x,y,DECK+.02),(x,y+s*.68,DECK+.02),.023)
        if not lod:
            beam(F,(-goal,y+s*.68,DECK+.02),(goal,y+s*.68,DECK+.02),.025)
            for n in range(1,10):
                x = (n-5)*goal/5
                beam(W,(x,y,height),(x,y+s*.68,DECK+.02),.007,3)
            for n in range(1,4):
                q = n/4
                beam(W,(-goal,y+s*.68*q,height-.86*q),(goal,y+s*.68*q,height-.86*q),.007,3)

def sheet(i, f=0, dz=0):
    """Ruled canopy between a wave on the oval and the four pitch edges.

    f=0 follows the gutter and f=1 meets the chord of the longitudinal truss.
    Station 20 and its three reflections are the concrete bearing centres.
    """
    a,sx,sy = quadrant(i)
    t = min(a/20,1)
    k = max((32-a)/12,0)
    x = (14.98-.95*t*t)*min(1,k)
    y = 22.72*t
    inner = Vector((sx*x,sy*y,21.46-8.32*t*t-.39*(1-min(1,k)**2)))
    outer = ellipse(i,31.72,37.36,11.86+5.88*cos(i*SEG)**2)
    return outer.lerp(inner,f)+UP*(dz+.58*sin(pi*f))


def trusses():
    # The upper tubes and paired lower chords lie above the pitch edge. Each
    # pair of inverted V webs and its transverse tie forms a triangular cell.
    bays = (20, 20, 10)[lod]
    for centre, sign in ((0,1),(64,-1)):
        def rail(u, lane):
            node = sheet(centre+20*u,1)
            if lane == 0:
                return node+X*(sign*.62)+UP*(5.32-3.90*u*u)
            return node+X*(sign*(.62+lane*.69))+UP*.27

        for j in range(bays):
            u,v = 2*j/bays-1,2*(j+1)/bays-1
            mid = (u+v)/2
            sides = (10,6,4)[lod]
            beam(W,rail(u,0),rail(mid,0),.184,sides)
            beam(W,rail(mid,0),rail(v,0),.184,sides)
            for lane in ((-1,1) if lod<2 else (-1,)):
                beam(W,rail(u,lane),rail(v,lane),.151,sides)
                for f in (u,v):
                    beam(W,rail(mid,0),rail(f,lane),.075 if lod<2 else .098,6 if not lod else 4)
            if lod<2:
                beam(D,rail(u,-1),rail(u,1),.061)
                beam(W,rail(u,1),rail(v,-1),.036)
                if not lod:
                    # Reducers on the mast chord and ties to the purlin nodes.
                    d = (rail(v,0)-rail(u,0)).normalized()*.119
                    beam(D,rail(mid,0)-d,rail(mid,0)+d,.202,8,True)
                    beam(W,rail(mid,0),sheet(centre+20*mid,.54,.035),.038,5)
                    for lane in (-1,1):
                        beam(W,rail(u,lane),sheet(centre+20*u,1-.072*(lane+1),-.12),.071)
        for sy in (-1,1):
            # Tapered concrete blade with a steel bearing and two gussets.
            base = rail(sy,-1)
            offset = Vector((sign*.67,sy*.47,0))
            top = at_z(base+offset,base.z-.05)
            foot = at_z(top+Y*(sy*1.14),DECK)
            lower = [foot+X*x+Y*y for x,y in ((-.62,-.85),(.62,-.85),(.62,.85),(-.62,.85))]
            upper = [top+X*x+Y*y for x,y in ((-1.07,-.79),(1.07,-.79),(1.07,.79),(-1.07,.79))]
            for j,normal in enumerate((-X,-Y,X,Y)):
                face(C,[lower[j-1],lower[j],upper[j],upper[j-1]],normal)
            face(C,upper,UP)
            block(foot-X*.60,foot+X*.60,1.72,top.z-DECK)
            beam(D,top-X*.95,top+X*.95,.181,caps=True)
            beam(W,rail(sy,-1),rail(sy,0),.145)
            beam(W,rail(sy,1),rail(sy,0),.145)
            if lod < 2:
                for x in (-.69,.69):
                    end = top+X*x
                    beam(F,end,rail(sy,0),.081)
                    beam(D,end-Y*.72,end+Y*.72,.113,caps=True)
                for dz in (.48,1.03):
                    beam(F,foot-X*.62+UP*dz,foot+X*.62+UP*dz,.065)


def portal(i):
    """Column, plinth and bifurcating steel outrigger between the two loops."""
    p, trim = frame(i,29.52,34.02)
    wide = quadrant(i)[0] == 18
    w = .72 if wide else .375
    trim(C,-w,w,-.34,.34,0,4.14,True)
    if lod<2:
        trim(S,-w-.076,w+.076,-.407,.407,.001,.395,True)
        trim(F,-w-.037,w+.037,-.377,.377,.395,.457)
        trim(C,-w-.124,w+.124,-.43,.43,3.54,4.12)
        beam(C,p(0,-.29,3.84),ellipse(i,25.86,29.86,3.84),.212)
        if not lod:
            # Sleeved rain leader and stand-off clips, facing the colonnade.
            x = w+.156
            beam(F,p(x,0,.04),p(x,0,3.76),.079,8)
            beam(D,p(x,0,.03),p(x,0,.54),.10,8,True)
            for h in (.62,1.68,3.08):
                beam(D,p(x,0,h),p(x,0,h+.062),.092,8,True)
                trim(F,w-.008,x,-.036,.036,h,h+.055)
            trim(D,-w-.042,-w+.043,-.19,.25,.51,1.55)
            trim(F,-w-.055,-w-.042,-.16,.22,.59,1.47)
            for v in (-.13,.19):
                for h in (.64,1.41):
                    beam(D,p(-w-.068,v,h),p(-w-.05,v,h),.018,6,True)
            trim(D,-.26,.26,.337,.435,2.77,3.035)
            trim(W,-.207,.207,.436,.449,2.802,2.983)
            trim(F,-.297,.297,.328,.522,3.03,3.079)
            # Lamp tray under the deck and a pair of steel cleats.
            trim(D,-.164,.164,-3.11,-.84,3.57,3.64)
            trim(W,-.117,.117,-3.016,-.94,3.536,3.57)
            for v in (-2.96,-1.03):
                trim(F,-.178,.178,v,v+.087,3.52,3.69)
            block(p(w,0,0),p(x+.094,0,0),.20,3.77)
    # The open end views are framed by the main towers, without extra posts.
    if quadrant(i)[0] > 22:
        return
    root = p(0,-.7,DECK)
    node = sheet(i,.117,-.97)
    spring = root.lerp(node,.31)
    beam(C,root,spring,.31 if wide else .23, caps=True)
    beam(F,spring,node,.152,8 if not lod else 4)
    if lod<2:
        beam(D,spring,sheet(i,0,-1.18),.102)
        beam(F,spring,sheet(i,.42,-.9),.09)
        if not lod:
            beam(F,spring,sheet(i-2,.117,-.93),.055)
            beam(F,spring,sheet(i+2,.117,-.93),.055)
            trim(S,-.46,.46,-1.19,-.24,DECK,DECK+.32)
            beam(D,spring-UP*.13,spring+UP*.11,.31,8,True)


def floodlights(i):
    # Recessed lenses under a tilted rack. No light actors or glowing materials.
    a,b = sheet(i-.62,1,-1.1),sheet(i+.62,1,-1.1)
    v = (b-a).normalized()
    front = -v.cross(UP)
    origin = (a+b)/2
    normal = .8*front-.6*UP
    up = .6*front+.8*UP

    def point(x,y,h):
        return origin+v*x+normal*y+up*h

    beam(D,point(-.61,0,0),point(.61,0,0),.167,caps=True)
    if not lod:
        for x in (-.45,.45):
            beam(F,point(x,0,.10),sheet(i+x*.7,1,-.28),.042)
        for k in range(-1,2):
            x = .38*k
            for z in (-.192,.192):
                rim = [point(x+dx,.261,z+dz) for dx,dz in
                       ((-.174,-.17),(.174,-.17),(.174,.17),(-.174,.17))]
                back = [point(x+dx,.025,z+dz) for dx,dz in
                        ((-.12,-.097),(.12,-.097),(.12,.097),(-.12,.097))]
                for n,axis in enumerate((-v,-up,v,up)):
                    face(D,[rim[n-1],rim[n],back[n],back[n-1]],axis)
                face(F,rim,normal)
                face(W,[point(x+dx,.265,z+dz) for dx,dz in
                        ((-.139,-.132),(.139,-.132),(.139,.132),(-.139,.132))],normal)


def roof():
    step, strips = GRID[lod], (6,3,2)[lod]
    for i in range(0,128,step):
        j = i+step
        out = ellipse((i+j)/2,1,1)
        for n in range(strips):
            f,g = n/strips,(n+1)/strips
            for k,h,normal in ((W,0,UP),(W,-.17,-UP)):
                face(k,[sheet(i,f,h),sheet(j,f,h),sheet(j,g,h),sheet(i,g,h)],normal)
            if not lod:
                # The folded standing seam and the underside rail share a station.
                beam(F,sheet(i,f,.024),sheet(i,g,.024),.042)
                if i%2==0:
                    beam(F,sheet(i,f,-.21),sheet(i,g,-.21),.071)
                    beam(F,sheet(i,f,-1.18+.41*f),sheet(i,g,-1.18+.41*g),.059)
                    beam(F,sheet(i,f,-.21 if n%2 else -1.18+.41*f),
                         sheet(i,g,-1.18+.41*g if n%2 else -.21),.042)
                if n>0:
                    beam(D,sheet(i,f,-.21),sheet(j,f,-.21),.044)
                if n in (2,4):
                    beam(F,sheet(i,f,.017),sheet(j,f,.017),.029)
        for f,sign,drop in ((0,1,1.18),(1,-1,.77)):
            face(F,[sheet(i,f),sheet(j,f),sheet(j,f,-.17),sheet(i,f,-.17)],out*sign)
            if lod<2:
                beam(F,sheet(i,f,-drop),sheet(j,f,-drop),.083)
                beam(F,sheet(i,f,-.17 if (i//step)%2 else -drop),
                     sheet(j,f,-drop if (i//step)%2 else -.17),.053)
                if not lod:
                    beam(F,sheet(i,f,-.17),sheet(i,f,-drop),.041)
                    beam(D,sheet(i,f,-.204),sheet(j,f,-.204),.064)
            elif not f:
                beam(F,sheet(i,f,-drop),sheet(j,f,-drop),.112)
        if lod==1 and i%4==0:
            beam(F,sheet(i,0,-1.18),sheet(i,1,-.77),.082)
        if not lod and i%2==0:
            mid = i+1
            for n in range(3):
                f = (n+.5)/3
                a,b = sheet(i,f),sheet(i+2,f)
                depth = (sheet(mid,0)-sheet(mid,1)).length/3
                block(at_z(a,min(a.z,b.z)-.39),at_z(b,min(a.z,b.z)-.39),
                      depth+.12,abs(b.z-a.z)+.49,.045)
            if i%4==0:
                for f,g in ((0,1/3),(2/3,1)):
                    beam(F,sheet(i,f,-.29),sheet(i+2,g,-.29),.032)
                    beam(F,sheet(i,g,-.29),sheet(i+2,f,-.29),.032)
    for i in range(2,128,4):
        portal(i)
    if lod<2:
        for i in range(0,128,8):
            floodlights(i)
    trusses()


for lod in range(3):
    faces = []
    mirrors = {}
    plinth()
    concourse()
    for number,index in enumerate((64,32,0,96),1):
        number_plate(index,number)
    bowl()
    roof()
    pitch()

    mesh = bpy.data.meshes.new('Grand_LOD'+str(lod))
    pts,indices = [],[]
    for k,p in faces:
        indices.append(list(range(len(pts),len(pts)+len(p))))
        pts.extend(p)
    mesh.from_pydata(pts,[],indices)
    assert not mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(obj)
    # Keep the levels independently editable at the same origin.
    obj['PlazaRadiiMetres'] = PLAZA
    obj['CurtainWallRadiiMetres'] = GLASS
    obj.hide_render = obj.hide_viewport = lod!=0
    for m,_ in mats.values():
        mesh.materials.append(m)
    uv = mesh.uv_layers.new(name='Metric')
    for poly,(k,p) in zip(mesh.polygons,faces):
        poly.material_index = list(mats).index(k)
        n = poly.normal
        axis = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
        up = n.cross(axis)
        for i,v in zip(poly.loop_indices,p):
            uv.data[i].uv = (axis.dot(v)/mats[k][1],up.dot(v)/mats[k][1])
    mesh.calc_loop_triangles()
    rows = {k:[] for k in mats}
    for tri in mesh.loop_triangles:
        axis = mirrors.get(tri.polygon_index)
        for i in (reversed(tri.loops) if axis is not None else tri.loops):
            v = mesh.vertices[mesh.loops[i].vertex_index].co.copy()
            normal = tri.normal.copy()
            if axis is not None:
                v[axis] *= -1
                normal[axis] *= -1
            u,t = uv.data[i].uv
            rows[list(mats)[tri.material_index]].extend(round(a,6) for a in (*[q*100 for q in v],*normal,u,1-t))
    assert all((v.x/33)**2+(v.y/39)**2<=1.00001 for v in pts)
    print('PORTO23',lod,len(mesh.loop_triangles),len(solids))
    levels.append(rows)
bpy.data.fonts.remove(number_font)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Grand.blend'),compress=True)
(HERE/'Grand.json.gz').write_bytes(gzip.compress(json.dumps([levels,solids],separators=(',',':')).encode(),mtime=0))
for filename, data in [('lights',lights),('interior',public_routes())]:
    (HERE/(filename+'.json')).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')




