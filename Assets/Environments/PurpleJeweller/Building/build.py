"""Blender 4.5. Shop made in Unreal's local centimetres, +Y into the room."""
from pathlib import Path
import math
import random
import sys
import json

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / 'output/PurpleJeweller/Building'
STEEL = ROOT / 'Assets/Environments/Shared/SteelProps'
REGIONS = json.loads((STEEL / 'regions.json').read_text())
DOCK = ROOT / 'Assets/Shared/Materials/Dock07'
GLASS = 'ShopGlass'
LIGHT = 'MilkGlass'
TABLE = {'SteelProps': STEEL/'T_SteelProps', 'Granite': DOCK/'stone/stone',
         'Plaster': WORK/'maps/Plaster', 'Clay': WORK/'maps/Clay',
         'Faience': HERE/'maps/Faience', 'Limestone': HERE/'maps/Limestone'}
SPAN = {'Plaster': 300, 'Clay': 200, 'Granite': 80, 'Limestone': 204, 'Faience': 120,
        GLASS: 100, LIGHT: 20}
MATERIALS = list(TABLE) + [GLASS, LIGHT]
NAME = 'SM_PurpleJeweller'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
group.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')


def material(key):
    m = bpy.data.materials.new('PJ_' + key)
    m.use_nodes = True
    m.use_backface_culling = key != GLASS
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    if key == GLASS:
        b.inputs['Base Color'].default_value = (.58, .69, .72, 1)
        b.inputs['Roughness'].default_value = .08
        b.inputs['Alpha'].default_value = .12
        m.surface_render_method = 'BLENDED'
    elif key == LIGHT:
        b.inputs['Base Color'].default_value = (.88, .75, .53, 1)
        b.inputs['Emission Color'].default_value = (1, .72, .46, 1)
        b.inputs['Emission Strength'].default_value = 3
    else:
        def texture(tag, y):
            file = str(TABLE[key]) + '_' + (tag if key == 'SteelProps' else tag.lower()) + '.png'
            n = t.nodes.new('ShaderNodeTexImage')
            n.location = (-960, y)
            n.image = bpy.data.images.load(file, check_existing=True)
            n.image.colorspace_settings.name = 'sRGB' if tag == 'BaseColor' else 'Non-Color'
            return n.outputs[0]
        t.links.new(texture('BaseColor', 420), b.inputs['Base Color'])
        n = t.nodes.new('ShaderNodeNormalMap')
        n.location = (-370, -320)
        t.links.new(texture('Normal', -320), n.inputs['Color'])
        t.links.new(n.outputs['Normal'], b.inputs['Normal'])
        split = t.nodes.new('ShaderNodeSeparateColor')
        split.location = (-530, 80)
        t.links.new(texture('ORM', 80), split.inputs[0])
        t.links.new(split.outputs[1], b.inputs['Roughness'])
        t.links.new(split.outputs[2], b.inputs['Metallic'])
        occ = t.nodes.new('ShaderNodeGroup')
        occ.node_tree = group
        occ.location = (-300, 440)
        t.links.new(split.outputs[0], occ.inputs[0])
    return m


def project(key, points):
    """Project by dominant plane. Run brushed grain along the longest edge."""
    a, b, c = [Vector(q) for q in points[:3]]
    n = (b-a).cross(c-a)
    plane = max(range(3), key=lambda k: abs(n[k]))
    i, j = [k for k in range(3) if k != plane]
    if key in SPAN:
        return [(q[i]/SPAN[key], q[j]/SPAN[key]) for q in points]
    u0, v0 = min(q[i] for q in points), min(q[j] for q in points)
    du, dv = max(q[i] for q in points)-u0, max(q[j] for q in points)-v0
    x, y, w, h = REGIONS[key]
    if (dv > du) == (w > h):
        i, j, u0, v0, du, dv = j, i, v0, u0, dv, du
    assert min(du, dv) > 1e-6, (key, points)
    # A border protects the metal pulls and narrow battens at reduced mips.
    if key in ('lock','cardslot','grille','card','screen','keypad'):
        return [((x+1+(q[i]-u0)*(w-2)/du)/1024, 1-(y+1+(v0+dv-q[j])*(h-2)/dv)/1024)
                for q in points]
    span_u, span_v = min(w-2, du*5+2), min(h-2, dv*6+2)
    x += 1 + (w-2-span_u)*rng.random()
    y += 1 + (h-2-span_v)*rng.random()
    return [((x+(q[i]-u0)*span_u/du)/1024, 1-(y+(v0+dv-q[j])*span_v/dv)/1024)
            for q in points]


def poly(key, points, outward=None, uv=None):
    if uv is None:
        uv = project(key, points)
    a, b, c = map(Vector, points[:3])
    normal = (b-a).cross(c-a)
    assert normal.length > 1e-5, (key, points)
    if outward is not None and normal.dot(Vector(outward)) < 0:
        points = points[::-1]
        uv = uv[::-1]
    faces.append((key if key in SPAN else 'SteelProps', points, uv))


def box(key, x0, y0, z0, x1, y1, z1, sides='fblrtu'):
    assert x1>x0 and y1>y0 and z1>z0, (key, x0, y0, z0, x1, y1, z1)
    v = [(x, y, z) for z in (z0, z1) for x, y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
    for s, ids in zip('fbrltu', ((0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7),(4,5,6,7),(3,2,1,0))):
        if s in sides:
            material = key if isinstance(key, str) else key.get(s, key['*'])
            p = [Vector(v[i]) for i in ids]
            e1, e2 = p[1]-p[0], p[3]-p[0]
            # Segment the large timber panels into real boards. The local atlas
            # carries 300 pixels of walnut and 116 of painted steel across.
            if material in ('walnut','brass','black','p_char','p_white','p_cream','b_walnut'):
                limit = 98 if material != 'p_cream' else 81
                n1,n2 = math.ceil(e1.length / limit),math.ceil(e2.length / limit)
                for a in range(n1):
                    for b in range(n2):
                        poly(material,[p[0]+e1*((a+u)/n1)+e2*((b+t)/n2)
                                       for u,t in [(0,0),(1,0),(1,1),(0,1)]])
            else:
                poly(material,p)


def line(key, a, b, r, r1=None, steps=8, caps=True):
    """Tapered bars and lamps. Caps use triangles for identical tangent bases."""
    a, b = Vector(a), Vector(b)
    axis = (b-a).normalized()
    x = axis.cross(Vector((0,1,0)) if abs(axis.y)<.8 else Vector((1,0,0))).normalized()
    y = axis.cross(x)
    ring = [x*math.cos(t*math.tau/steps) + y*math.sin(t*math.tau/steps) for t in range(steps)]
    p = [a+r*v for v in ring]
    q = [b+(r1 if r1 is not None else r)*v for v in ring]
    for i in range(steps):
        j = (i+1) % steps
        poly(key, [p[i],p[j],q[j],q[i]])
        if caps and i>=1 and i<steps-1:
            poly(key, [p[0],p[j],p[i]])
            poly(key, [q[0],q[i],q[j]])


def batch(name, pivot, export):
    keys = [k for k in MATERIALS if any(key == k for key, pts, uv in faces)]
    v, f, u, ids = [], [], [], []
    for key, points, tex in faces:
        f.append(list(range(len(v), len(v) + len(points))))
        for p in points:
            x,y,z = (Vector(p)-Vector(pivot))*.01
            v.append((x,-y,z) if export else (-x,y,z))
        ids.append(keys.index(key))
        u.extend(tex)
    # Unreal's left-handed X,Y,Z are reflected once before the FBX conversion.
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], [face[::-1] for face in f])
    for key in keys:
        mesh.materials.append(mats[key])
    layer = mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        layer.data[loop.index].uv = u[loop.vertex_index]
    for p, idx in zip(mesh.polygons, ids):
        p.material_index = idx
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    if not export:
        o.location = (-pivot[0]*.01, pivot[1]*.01, pivot[2]*.01)
    return o, keys

def doorway():
    # The leaf clears the inner face of the frame on its entire 140 cm travel.
    for sign in (-1,1):
        x = sign*61.5
        box('walnut', x-6.5,-463,4, x+6.5,-457,244, 'fblr')
        if close:
            box('b_walnut', sign*55-1,-463.3,4,sign*55+1,-456.7,244,'fblr')
    for a,b in [(4,14),(65,76),(232,244)]:
        box('walnut',-55,-463,a,55,-457,b,'fbtu')
    box('walnut',-55,-462,14,55,-458,65,'fb')
    box(GLASS,-55,-460,76,55,-459.7,232,'f')
    for sign in (-1,1):
        x = sign*54
        box('brass',x-1,-462.8,76,x+1,-457.2,232,'fblr')
    for z in (76,230):
        box('brass',-53,-462.8,z,53,-457.2,z+2,'fbtu')
    if near:
        for x in (-49.5,49.5):
            box('b_walnut',x-1.6,-462.8,18,x+1.6,-457.2,61,'fblr')
        for z in (18,58):
            box('b_walnut',-48,-462.8,z,48,-457.2,z+3,'fbtu')
        for side in (-1,1):
            y = -460+side*3.3
            # Recessed lock, slim pull and kick plate.
            box('brass',-65,y-.3,98,-57,y+.3,132,'fblr')
            box('lock',-64.1,y-.42,99,-57.9,y+.42,105,'fb')
            yy = -460+side*5.6
            box('brass',-62,yy-.7,108,-59.5,yy+.7,129,'fblrtu')
            for z in [109,127]:
                box('brass',-62,min(y,yy),z,-59.5,max(y,yy),z+1.5,'lrtu')
        box('brass',-67,-463.3,5,67,-456.7,10,'fb')


def shell():
    box('Granite',-450,-470,-5,450,470,4,'fblr')
    box('Limestone',-430,-450,0,430,450,4,'t')
    box('Granite',-68,-474,-.5,68,-450,4,'ftrl')
    for size, x, y in ((-1,-450,-430),(1,430,450)):
        box('Plaster',x,-450,4,y,450,320,'lr')
        out = size*451
        box('Granite',out-2,-450,2,out+2,450,52,'tlr')
    box('Plaster',-450,450,4,450,470,320,'fblr')
    box('Granite',-451,469,2,451,474,52,'tblr')
    box('Plaster',-450,-470,320,450,470,668,'lbru')
    box('Faience',-393,-470,352,393,-469,668,'f')
    box('Granite',-450,-472,333,450,-450,352,'fblrtu')
    box('walnut',-398,-470,244,398,-450,333,'bfut')
    # A track behind the south-facing trim leaves Y -466.3..-453.7 clear.
    for x0,x1 in ((-399,-68),(68,399)):
        box('walnut',x0+26,-477,4,x1-26,-467,74,'fblrt')
        box('walnut',x0+26,-453,4,x1-26,-450,74,'fblrt')
        box('Granite',x0,-479,0,x1,-467,23,'ftlr')
        box(GLASS,x0,-469,74,x1,-468,244,'f')
        for x in (x0+13,x1-13):
            box('walnut',x-13,-477,4,x+13,-467,244,'fblr')
            box('walnut',x-13,-453,4,x+13,-450,244,'fblr')
            if near:
                box('b_walnut',x-10,-477.6,26,x+10,-477,241,'fblr')
                box('walnut',x-8,-477.9,28,x+8,-477,239,'fblr')
        x0 += 26
        x1 -= 26
        box('walnut',x0,-478,70,x1,-467,79,'ftub')
        box('walnut',x0,-477,237,x1,-467,244,'fbtu')
        for z in [77,235]:
            box('brass',x0,-478.2,z,x1,-467,z+2,'ftub')
        for x in [x0,x1-2]:
            box('brass',x,-475,79,x+2,-467,235,'fblr')
        if near:
            box('dark',x0+2,-477.25,28,x1-2,-477,67,'f')
            box('walnut',x0+5,-477.8,30,x1-5,-477,65,'flrtu')
            for z in (28,65):
                box('b_walnut',x0+3,-478,z,x1-3,-477,z+2,'ftu')
    box('walnut',-390,-478,244,390,-466,266,'fut')
    box('p_char',-387,-477,266,387,-466,330,'fblrtu')
    for z in (266,326):
        box('brass',-387,-479,z,387,-476,z+4,'ftu')
    for x in (-387,384):
        box('brass',x,-479,270,x+3,-476,326,'flr')
    if near:
        for x in (-378,378):
            for z in (274,322):
                line('brass',(x,-477,z),(x,-478,z),1.2,steps=6)
        for z in (248,258):
            box('b_walnut',-389,-478.4,z,389,-477,z+2,'ftu')
        # A flush strike on the stationary left jamb.
        box('brass',-85,-480,100,-73,-477,125,'fblrtu')
        box('lock',-83.8,-480.2,108,-74.2,-480,118,'f')
        for x in (-57,57):
            box('steel',x-1,-467,3.8,x+1,-453,4.01,'t')
    for sign in [-1,1]:
        a,b = sorted((392*sign,450*sign))
        box('Granite',a,-477,4,b,-450.4,668,'frlb')
        if near:
            for z in range(0,660,60):
                w = 3 if z==0 else .6
                box('Granite',a-w,-481-w,z+.7,b+w,-476,min(664,z+60),'frlbt')
        box('Granite',a-4,-485,.1,b+4,-450,63,'fbrlt')
    box('Granite',-391,-481,330,391,-470,345,'fut')
    # Dark drain to street, folded junction and bands.
    if near:
        line('black',(447,-490,8),(447,-490,698),4.6,steps=8)
        line('black',(447,-489,10),(447,-499,5),4.6,steps=8)
        for z in range(37,680,134):
            line('steel',(447,-490,z),(447,-490,z+3),5.5,steps=8)
            box('black',445,-489,z,449,-480,z+3)


def window(x, y, z, front=True, side=False):
    """Upper domestic windows. Place one casement, then turn its frame to the street."""
    mark = len(faces)
    width = 64 if front else 57
    h = 246 if front else 174
    box('dark',-width,-5,0,width,-1,h,'fblr')
    # Slender pleats behind glazing catch alternating light.
    if near:
        n = 30 if close else 12
        for i in range(n):
            xa,xb = -width+2*width*i/n,-width+2*width*(i+1)/n
            ya,yb = -8+(i%2)*2,-8+((i+1)%2)*2
            poly('p_grey',[(xa,ya,0),(xb,yb,0),(xb,yb,h),(xa,ya,h)])
    else:
        box('p_grey',-width,-8,0,width,-7,h,'f')
    box(GLASS,-width,-8.6,0,width,-8.3,h,'f')
    for a in (-width-22,width):
        box('Granite',a,-16,0,a+22,-1,h,'flr')
    for a in (-width,-3,width-6):
        box('p_white',a,-12,0,a+6,-7,h,'flr')
    for ht in [0,h-6] + ([h*.28,h*.54,h*.78] if near else []):
        box('p_white',-width,-11.9,ht,width,-8,ht+(4 if ht not in (0,h-6) else 6),'ftu')
    box('Granite',-width-22,-18,h,width+22,0,h+23,'flrtu')
    box('Granite',-width-24,-20,-12,width+24,0,0,'flrtu')
    for j in range(mark,len(faces)):
        key,p,uv = faces[j]
        if side:
            turn = 1 if x>0 else -1
            q = [(x-turn*b,y+turn*a,z+c) for a,b,c in p]
        elif not front:
            q = [(x-a,y-b,z+c) for a,b,c in p]
        else:
            q = [(x+a,y+b,z+c) for a,b,c in p]
        faces[j] = key,q,uv


def band(x, z, rx, rz):
    # Narrow pierced rings between full-depth square-section balusters.
    count = 12 if close else 8
    for i in range(count):
        a,b = i*math.tau/count,(i+1)*math.tau/count
        for y,normal in ((-544.8,(0,-1,0)),(-544.2,(0,1,0))):
            pts = [(x+(rx-k)*math.cos(t),y,z+(rz-k)*math.sin(t))
                   for t,k in [(a,0),(b,0),(b,1.35),(a,1.35)]]
            poly('black',pts,normal)


def balcony(x):
    box('Granite',x-124,-548,347,x+124,-467,362,'fblrtu')
    if near:
        box('Granite',x-127,-550,360,x+127,-467,365,'fblrtu')
        box('Granite',x-110,-537,338,x+110,-470,347,'flru')
    for z in ([365,382,452,469] if near else [365,469]):
        r = 2 if z in (365,469) else 1
        box('black',x-121,-544-r,z,x+121,-544+r,z+r*2)
        for s in (-1,1):
            a = x+119*s
            box('black',a-r,-544,z,a+r,-472,z+r*2,'lrtu')
    for side in [-119,119]:
        for y in range(-544,-470,18 if close else 36):
            box('black',x+side-1.25,y-1.25,362,x+side+1.25,y+1.25,469,'fblr')
    count = 12 if near else 8
    for i in range(count+1):
        a = x-119+i*238/count
        box('black',a-1.1,-545.5,362,a+1.1,-543,469,'fblr')
        if i<count and close:
            band(a+9.91,375,8.5,7.5)
            band(a+9.91,461,8.5,8)
            band(a+9.91,418,9.3,34)


def roof():
    for edge,z,d,key in [(456,663,10,'Granite'),(462,673,10,'Granite'),
                         (467,683,7,'Granite'),(468,690,5,'black')]:
        box(key,-edge,-edge-20,z,edge,edge+20,z+d,'fblr')
        inner = {456:450,462:456,467:462,468:467}[edge]
        for s in (-1,1):
            rear = sorted([s*(inner+20),s*(edge+20)])
            side = sorted([s*inner,s*edge])
            box(key,-edge,rear[0],z,edge,rear[1],z+d,'u')
            box(key,side[0],-inner-20,z,side[1],inner+20,z+d,'u')
    apex = (0,0,822)
    for i in range(4):
        # Four tile fields, each with the courses running down the slope.
        corners = [(-469,-489,695),(469,-489,695),(469,489,695),(-469,489,695)]
        a,b = corners[i],corners[(i+1)%4]
        length = (Vector(a)-Vector(b)).length
        run = ((Vector(a)+Vector(b))*.5-Vector(apex)).length
        poly('Clay',[a,b,apex],(0,0,1),[(0,0),(length/200,0),(length/400,run/200)])
        if near:
            line('Clay',a,apex,8,steps=7)
            line('black',a,b,3.8,steps=7)
        if close:
            axis = (Vector(b)-Vector(a))/length
            for j in range(round(length/20)):
                v = Vector(a)+axis*(j+.5)*length/round(length/20)
                out = (Vector(a)+Vector(b)).normalized()
                out.z = 0
                end = v+out*8
                tip = v.lerp(Vector(apex),.06)
                for k in range(4):
                    pts = [p+axis*8.7*math.cos(m*math.pi/4)+Vector((0,0,7*math.sin(m*math.pi/4)))
                           for p,m in [(end,k),(end,k+1),(tip,k+1),(tip,k)]]
                    poly('Clay',pts,(0,0,1))

def pendant(x,y,z, anchor):
    # A stepped metal lampholder and shallow opaline bell.
    def ring(a,b,r,s,key='brass',caps=False):
        line(key,(x,y,a),(x,y,b),r,s,12 if close else 7,caps)
    ring(z+14,anchor,.8,.8,'black')
    if near:
        ring(anchor-4,anchor,3,7,caps=True)
        ring(z+8,z+15,5,4,caps=True)
        ring(z+7,z+9,6,6)
    ring(z,z+8,17,5,'p_cream')
    ring(z-.7,z,17.4,17.4,caps=True)
    ring(z-1,z-.7,16,16,LIGHT,True)
    ring(z-5,z,4.7,6,LIGHT,True)


def joinery(x,y,width,depth,top,face='f'):
    # Wall cases share the upright rail widths with the drawer pedestals.
    w,d = width*.5,depth*.5
    box('dark',x-w+2,y-d+2,4,x+w-2,y+d-2,11,'fblr')
    box('walnut',x-w+1,y-d+1,11,x+w-1,y+d-1,top-5,'fblr')
    box('walnut',x-w,y-d,top-5,x+w,y+d,top,'fblrtu')
    if not near: return
    box('brass',x-w+.4,y-d+.4,top-6,x+w-.4,y+d-.4,top-5,'fblr')
    box('b_walnut',x-w,y-d,11,x+w,y+d,14,'fblr')
    if face in ('r','l'):
        s = 1 if face=='r' else -1
        fx = x+s*(w-.7)
        for k in range(6):
            a = y-d+depth*k/6
            b = a+depth/6
            box('b_walnut',fx-.35,a+3,17,fx+.35,b-3,top-11,face)
            box('walnut',fx-.6,a+6,20,fx+.6,b-6,top-14,face+'fbtu')
            if close:
                box('brass',fx-1.6,a+11,top-23,fx+1.6,a+13,top-18)
    else:
        n = round(width/60)
        fy = y+(d-.7)*(1 if face=='b' else -1)
        for k in range(n):
            a = x-w+width*k/n
            b = a+width/n
            box('b_walnut',a+3,fy-.35,17,b-3,fy+.35,top-11,face)
            box('walnut',a+6,fy-.6,20,b-6,fy+.6,top-14,face+'lrtu')
            if close:
                box('brass',a+11,fy-1.6,top-23,a+13,fy+1.6,top-18)


def case(s):
    x = s*401
    joinery(x,-95,58,460,84,'r' if s<0 else 'l')
    # Tops stay at Z=84 even when the lower shelf is viewed through its glass.
    box('p_cream',x-24,-319,83,x+24,129,84.01,'t')
    box('p_cream',s*426-1,-323,84,s*426+1,133,224,'lr')
    for y in (-322,132):
        box('walnut',x-28,y-3,84,x+28,y+3,223,'fblr')
        if near:
            box('brass',s*374-1.5,y-2,84,s*374+1.5,y+2,223,'fblr')
    for y in (-311,121):
        box('walnut',s*374-1.9,y-6,84,s*374+1.9,y+6,223,'fblr')
    for z in [141,219]:
        box('walnut',x-28,-322,z,x+28,132,z+3,'blrtu')
        box('brass',s*373-1.5,-322,z+.5,s*373+1.5,132,z+2.5,'lr')
    box('walnut',x-29,-325,222,x+29,135,228,'fblrtu')
    box(GLASS,s*375-.2,-318,84,s*375+.2,128,220,'l' if s>0 else 'r')
    if near:
        # Pale mounts for repairs, red and grey jewellery boxes in quiet groups.
        for i in range(7):
            y = -282+62*i
            if (i+s)%3:
                for j in range(1+(i+1)%3):
                    a,b = x+2.5*s,y+(j%2)*2
                    z = 144+j*9.5
                    k = ['p_green','walnut','p_navy','p_char'][(i+s+j)%4]
                    box(k,a-11,b-16,z,a+11,b+16,z+9,'fblrt')
                    box('brass',a-11.2,b-16.2,z+6,a+11.2,b+16.2,z+6.6,'fblr')
            else:
                for j in range(3):
                    a,b = x-3*s,y+(j-1)*15
                    h = 156+7*j
                    line('steel',(a,b,144),(a,b,146),5,4,8)
                    line('steel',(a,b,146),(a,b,h-7),1.6,1.8,7)
                    line('steel',(a,b,h-7),(a,b,h),3.7,6,8)
        if close:
            for z in (138,216):
                box(LIGHT,x-1,-302,z,x+1,112,z+1,'u')
                for y in (-305,110):
                    box('brass',s*374-2,y-2,z-9,s*374+2,y+2,z-3)


def drawers(x,y,width,z,h,n):
    box('dark',x-width/2,y,z,x+width/2,y+42,z+h,'ftlr')
    for i in range(n):
        low = z+i*h/n
        box('walnut',x-width/2+1,y-1,low+.75,x+width/2-1,y,low+h/n-.75,'flrtu')
        if near:
            middle = low+h/n*.5
            box('brass',x-6,y-2.6,middle-1,x+6,y-1,middle+1)
            if close:
                for t in [-5.5,5.5]:
                    box('black',x+t-1,y-2,middle-2,x+t+1,y-1.2,middle+2)


def annulus(key,x,y,z,outer,inner,segments=16):
    for i in range(segments):
        a,b = i*math.tau/segments,(i+1)*math.tau/segments
        pts = [(x+r*math.cos(t),y,z+r*math.sin(t))
               for r,t in ((outer,a),(outer,b),(inner,b),(inner,a))]
        poly(key,pts,(0,-1,0))


def wall_clock(x,z):
    # A clock over the register, unlettered enamel dial, brass bezel and walnut case.
    count = 32 if close else 20
    line('walnut',(x,450,z),(x,440,z),28.4,29,count,False)
    line('black',(x,440,z),(x,439,z),29,28,count,False)
    line('brass',(x,439,z),(x,438,z),28,26.5,count,False)
    line('p_cream',(x,438.4,z),(x,438,z),26.5,26.5,count)
    annulus('black',x,437.9,z,25.9,25.3,count)
    for i in range(12):
        t = i*math.tau/12
        def spoke(r):
            return x+r*math.cos(t),437.78,z+r*math.sin(t)
        line('black',spoke(19.2 if i%3==0 else 21.3),spoke(24.6),.95 if i%3==0 else .57,steps=4,caps=False)
    for end,width in [((-11.4,7.1),1.25),((18.9,9.6),.82)]:
        dx,dz = end
        line('black',(x-dx*.17,437.1,z-dz*.17),(x+dx,437.1,z+dz),width,width*.52,5,False)
    line('brass',(x,436.5,z),(x,435.7,z),2,steps=9)
    line('black',(x,435.6,z),(x,435.4,z),.7,steps=6)


def wall_mounts(s):
    # A jeweller's repair samples on contrasting linen pads in narrow wood frames.
    marker = len(faces)
    if s<0:
        panels = [(251,185,69,87,'velvet')]
    else:
        panels = [(217,178,54,69,'p_cream'),(298,182,43,51,'p_cream')]
    for index,(at,z,w,h,cloth) in enumerate(panels):
        x0,x1,z0,z1 = -w/2,w/2,-h/2,h/2
        k = len(faces)
        box('walnut',x0,-6,z0,x1,0,z1,'flrtu')
        box('brass',x0+2.5,-6.5,z0+2.5,x1-2.5,-6,z1-2.5,'f')
        box('p_cream',x0+3,-6.7,z0+3,x1-3,-6.5,z1-3,'f')
        box(cloth,x0+6,-7,z0+6,x1-6,-6.7,z1-6,'f')
        if s<0:
            # Three pendant setting sizes with bezels and a fine hanging chain.
            for j in (-1,1):
                line('brass',(15*j,-7.2,28),(0,-7.2,-4),.52,steps=4,caps=False)
                annulus('brass',j*15,-7.4,28,2.4,1.3,9)
            annulus('brass',0,-7.65,-4,1.9,1,8)
            annulus('brass',0,-7.5,-12,6.6,5.1)
            line('steel',(0,-7.6,-12),(0,-8.2,-12),4,2.5,8)
            for x in (-16,16):
                annulus('brass',x,-7.5,-15,4,3.1)
                annulus('steel',x,-7.7,-9,2,1.1,9)
        elif index==0:
            # Exposed wheels of a mechanical movement against parchment.
            for x,zz,r in [(-5,9,10),(7,-5,8),(-7,-12,6)]:
                annulus('black',x,-7.4,zz,r,r-1)
                annulus('brass',x,-7.6,zz,r-1,r-2)
                for t in (0, math.pi/3, 2*math.pi/3):
                    a,b = math.cos(t)*(r-1),math.sin(t)*(r-1)
                    line('black',(x-a,-7.4,zz-b),(x+a,-7.4,zz+b),.56,steps=4,caps=False)
        else:
            annulus('black',0,-7.5,-2,11,9.8)
            annulus('brass',0,-7.6,-2,9.6,7.9)
            annulus('black',0,-7.4,11.5,3,2,9)
        for j in range(k,len(faces)):
            mat,p,uv = faces[j]
            faces[j] = mat,[(s*(430+b),at-s*a,z+c) for a,b,c in p],uv
    if s<0 and close:
        # Wooden rail with brass tool hooks, near the rear workbench.
        box('walnut',-429,311,163,-423,357,172)
        for y in (318,334,350):
            line('brass',(-424,y,167),(-419,y,167),1.1,steps=6)
            line('brass',(-419,y,167),(-419,y,170),1.1,steps=6)
            line('steel',(-421,y,167),(-421,y,144 if y==334 else 149),.8,steps=5)
            line('wood',(-421,y,147),(-421,y,138 if y==334 else 141),1.8,steps=6)


def bench_tools():
    # Tool cups at the clamp and the measuring pad have different jobs.
    for x,y,r,h,colour,n in [(-73,418,5.3,12,'p_char',5),(79,431,6.8,16,'brass',7)]:
        line(colour,(x,y,100),(x,y,100+h),r-.4,r,steps=10)
        line('black',(x,y,100+h),(x,y,100+h+.4),r-.4,steps=10)
        for i in range(n):
            key = ['steel','wood','black','brass'][i%4]
            px,py = x+i-n/2,y+(i%3)*1.5-2
            end = (x+2.9*i-1.4*n,y+rng.uniform(-5,5),rng.uniform(106+h,121+h))
            line(key,(px,py,100+h),end,.75 if i%2 else 1.15,steps=5)
    # A vice bolted to the rear edge. Clear of the active diamond stand.
    box('black',39,408,100,60,428,102)
    box('p_grey',45,410,102,55,425,113)
    for x in [41,54]:
        box('steel',x,408,109,x+5,424,118)
        box('black',x,408,117,x+5,424,118)
    line('steel',(36,414,109),(61,414,109),1.5,steps=6)
    line('brass',(34,414,101),(37,414,117),.7,steps=5)
    # A small pad of envelopes and the watchmaker's lidded parts tray.
    for i in range(3):
        box('p_cream',-53+i,411+i,100+i*.8,-29+i,430+i,100.8+i*.8,'fblrt')
    for j in range(3):
        box('walnut',-17+j*11,414,100,-6+j*11,426,104,'fblrt')
        box('p_cream',-15+j*11,416,104,-8+j*11,424,104.1,'t')


def workshop():
    # Paired drawer banks and open kneehole. The loot artist places three stands.
    for x in (-75,75):
        box('walnut',x-22,344,4,x+22,406,93,'fblrt')
        drawers(x,344,41,11,80,4)
        box('dark',x-21,345,4.1,x+21,407,10,'fblr')
    box('walnut',-100,342.5,93,100,407.5,99,'fblrtu')
    box('b_walnut',-100,342.3,96,100,342.5,98,'f')
    drawers(0,346,104,75,18,1)
    box('walnut',-54,399,19,54,403,26)
    # Drawer units and small instrument cabinets hung on the back wall.
    box('walnut',-106,419,173,100,447,177)
    if near:
        for x in (-93,-35,31,86):
            box('brass',x-1,422,171,x+1,449,173)
            box('brass',x-1,445,152,x+1,449,173)
            line('brass',(x,446,154),(x,423,172),1,steps=4)
        for x in (-74,-23):
            drawers(x,422,49,177,37,2)
        for i in range(6):
            x = 20+i*13
            box('p_char',x-5,428,177,x+5,442,187+i%3*3,'fblrt')
        box('walnut',-95,406,97,96,446,100,'fblrtu')
        if close:
            bench_tools()
        # Task lamp clamped behind the left edge.
        line('black',(-92,421,100),(-92,421,104),8,steps=9)
        for x in [-93,-90]:
            line('black',(x,421,104),(x-7,407,162),1.05,steps=5)
            line('black',(x-7,407,162),(x+37,383,182),1.05,steps=5)
        for x,y,z in [(-98,407,162),(-54,383,182)]:
            line('brass',(x-4,y,z),(x+4,y,z),3,steps=8)
        line('p_char',(-53,383,184),(-48,376,175),3,5,8)
        line('black',(-48,376,175),(-48,376,163),5,13,12)
        line(LIGHT,(-48,376,162.8),(-48,376,163),11,11,10)
    joinery(-300,395,180,74,100)
    box('p_char',-372,365,100,-324,402,110)
    box('p_grey',-368,380,110,-328,400,124)
    box('screen',-363,379,113,-333,380,122,'f')
    if near:
        box('keypad',-357,366,110,-329,378,110.5,'t')
        box('cardslot',-365,364.7,102,-331,365,108,'f')
        for i in range(5):
            x = -246+(i%3)*1.5
            box('p_cream',x-16,372,100+i*2,x+16,397,101.7+i*2)
            box('walnut',x-16.1,371.8,101.7+i*2,x+16.1,397,102+i*2)
        box('black',-297,388,100,-278,400,101)
        line('black',(-288,395,101),(-288,395,119),1.4,steps=5)
        box('p_char',-306,391,111,-270,396,136)
        box('screen',-303,390.8,114,-273,391,133,'f')


def interior():
    for s in (-1,1):
        x = s*427
        box('walnut',x-2,-450,4,x+2,450,98,'lr')
        for z,r,key in [(4,4,'dark'),(96,4,'b_walnut'),(312,5,'p_cream')]:
            box(key,x-r,-450,z,x+r,450,z+8,'tlru')
        if near:
            for y in range(136,450,52):
                box('b_walnut',x-2.5,y,14,x+2.5,y+3,96,'fblr')
            if close:
                wall_mounts(s)
        case(s)
        joinery(s*247,-419,304,62,76,'b')
        # Suspended display lights inside both windows.
        box('walnut',s*247-153,-450,244,s*247+153,-388,252)
        pendant(s*247,-419,209,244)
    box('walnut',-430,446,4,430,450,98,'f')
    box('b_walnut',-430,443,94,430,450,101,'ftu')
    for y in (-447,447):
        box('p_cream',-430,y-3,311,430,y+3,320,'fbu')
    for x,y in [(-175,45),(175,45),(0,-237),(0,322)]:
        pendant(x,y,270 if y!=322 else 256,320)
    workshop()
    if near:
        # Escutcheon, adjustable louvres and fuse panel on the back wall.
        wall_clock(-301,195)
        box('p_grey',133,442,140,188,450,211,'flrtu')
        box('p_cream',135,441,142,186,442,209,'flrtu')
        box('grille',139,440.7,150,182,441,157,'f')
        box('lock',173,440.6,171,180,441,178,'f')
        box('steel',144,446,211,147,450,313,'flr')
        for x in (-307,308):
            box('p_white',x-55,442,254,x+55,450,281,'flrtu')
            box('grille',x-50,441,258,x+50,442,277,'f')

def building():
    shell()
    for x in (-210,210):
        window(x,-470,365)
        balcony(x)
    for x in (-265,0,265):
        window(x,470,410,False)
        if near:
            window(x,470,118,False)
    for s in (-1,1):
        for y in (-235,72,303):
            window(450*s,y,410,False,True)
        box('Granite',450*s-5,-450,320,450*s+5,470,340,'lrfbtu')
    box('Granite',-455,470,320,455,475,340,'blrtu')
    roof()
    interior()


def write_mesh(stem, pivot):
    key = f'{stem}_L{lod}'
    obj, slots = batch(key, pivot, True)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(HERE/'fbx'/f'{key}.fbx'),use_selection=True,
                             object_types={'MESH'},mesh_smooth_type='OFF',
                             use_tspace=False,add_leaf_bones=False,bake_anim=False,
                             apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
    tris = sum(len(p.vertices)-2 for p in obj.data.polygons)
    report[key] = dict(triangles=tris,slots=slots)
    print('EXPORTED', key, tris, slots)
    bpy.data.objects.remove(obj,do_unlink=True)
    obj, _ = batch(f'{stem}_LOD{lod}',pivot,False)
    return obj


(HERE/'fbx').mkdir(exist_ok=True)
mats = {k:material(k) for k in MATERIALS}
report = {}
for lod in range(3):
    rng = random.Random(217)
    close,near = lod == 0,lod < 2
    faces = []
    building()
    house = write_mesh(NAME,(0,0,0))
    faces = []
    doorway()
    door = write_mesh(NAME+'_Door',(0,-460,4))
    bpy.ops.object.select_all(action='DESELECT')
    house.select_set(True)
    door.select_set(True)
    bpy.context.view_layer.objects.active = house
    dest = HERE if lod == 0 else WORK
    bpy.ops.export_scene.gltf(filepath=str(dest/f'{NAME}_LOD{lod}.glb'),use_selection=True,
                              export_tangents=True,export_image_format='AUTO')
    for o in [house,door]:
        o.hide_set(lod>0)
        o.hide_render = lod>0
(HERE/'report.json').write_text(json.dumps(report,indent=2))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'PurpleJeweller.blend'))
print('BUILDING_SOURCE PASS')
