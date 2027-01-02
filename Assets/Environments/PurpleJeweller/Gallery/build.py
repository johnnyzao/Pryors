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
WORK = ROOT / 'output/PurpleJewellerXL/Gallery'
BASE = HERE.parent / 'Building'
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode = True
from plan import FRONT, CASES, ROOMS, BALCONIES, PENDANTS, volumes
STEEL = ROOT / 'Assets/Environments/Shared/SteelProps'
REGIONS = json.loads((STEEL / 'regions.json').read_text())
GLASS = 'ShopGlass'
LIGHT = 'MilkGlass'
SPAN = {'Plaster':300,'Clay':200,'Granite':80,'Limestone':204,'Faience':120,GLASS:100,LIGHT:20}
MATERIALS = ['SteelProps','Granite','Plaster','Clay','Faience','Limestone',GLASS,LIGHT]
NAME = 'SM_PJ_Gallery'
WORK.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
with bpy.data.libraries.load(str(BASE/'PurpleJeweller.blend'), link=False) as (source, destination):
    destination.materials = ['PJ_'+k for k in MATERIALS]
mats = {k:bpy.data.materials['PJ_'+k] for k in MATERIALS}
assert all(mats.values())
for image in bpy.data.images:
    if image.name not in {'Render Result','Viewer Node'}:
        assert image.packed_file, image.name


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
            if material in ('walnut','brass','black','p_char','p_white','p_cream','b_walnut','p_grey','dark'):
                limit = (98 if material != 'p_cream' else 81) if close else (168 if near else 700)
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

def window(x, y, z, front=True, side=False):
    """Upper domestic windows. Place one casement, then turn its frame to the street."""
    mark = len(faces)
    width = 64 if front else 57
    h = 246 if front else 174
    box('dark',-width,-5,0,width,-1,h,'fblr')
    # Slender pleats behind glazing catch alternating light.
    if near:
        n = 22 if close else 8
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
    count = 8
    for i in range(count):
        a,b = i*math.tau/count,(i+1)*math.tau/count
        for y,normal in ((-1484.8,(0,-1,0)),(-1484.2,(0,1,0))):
            pts = [(x+(rx-k)*math.cos(t),y,z+(rz-k)*math.sin(t))
                   for t,k in [(a,0),(b,0),(b,1.35),(a,1.35)]]
            poly('black',pts,normal)


def balcony(x):
    box('Granite',x-124,-1488,460,x+124,-1407,475,'fblrtu')
    if near:
        box('Granite',x-127,-1490,473,x+127,-1407,478,'fblrtu')
        box('Granite',x-110,-1477,451,x+110,-1410,460,'flru')
    for z in ([478,495,565,582] if near else [478,582]):
        r = 2 if z in (478,582) else 1
        box('black',x-121,-1484-r,z,x+121,-1484+r,z+r*2)
        for s in (-1,1):
            a = x+119*s
            box('black',a-r,-1484,z,a+r,-1412,z+r*2,'lrtu')
    for side in [-119,119]:
        for y in range(-1484,-1410,18 if close else 36):
            box('black',x+side-1.25,y-1.25,475,x+side+1.25,y+1.25,582,'fblr')
    count = 12 if near else 8
    for i in range(count+1):
        a = x-119+i*238/count
        box('black',a-1.1,-1485.5,475,a+1.1,-1483,582,'fblr')
        if i<count and close:
            band(a+9.91,488,8.5,7.5)
            band(a+9.91,574,8.5,8)
            band(a+9.91,531,9.3,34)


def pendant(x,y,z, anchor):
    # A stepped metal lampholder and shallow opaline bell.
    def ring(a,b,r,s,key='brass',caps=False):
        line(key,(x,y,a),(x,y,b),r,s,10 if close else 6,caps)
    ring(z+14,anchor,.8,.8,'black')
    if near:
        ring(anchor-4,anchor,3,7,caps=True)
        ring(z+8,z+15,5,4,caps=True)
        ring(z+7,z+9,6,6)
    ring(z,z+8,17,5,'p_cream')
    ring(z-.7,z,17.4,17.4,caps=True)
    ring(z-1,z-.7,16,16,LIGHT,True)
    ring(z-5,z,4.7,6,LIGHT,True)



def roof():
    """Three neighbouring hipped roofs, each with its own horizontal ridge."""
    # Emit only exposed soffits. The closed upper storey conceals the slab centres.
    inner = 0
    for r,z,d,material in [(5,777,9,'Granite'),(10,786,8,'Granite'),(18,794,8,'Granite'),(20,802,4,'black')]:
        box(material,-1500-r,-1410-r,z,1500+r,1410+r,z+d,'fblr')
        for s in (-1,1):
            x0,x1 = sorted((s*(1500+r),s*(1500+inner)))
            y0,y1 = sorted((s*(1410+r),s*(1410+inner)))
            box(material,-1500-r,y0,z,1500+r,y1,z+d,'u')
            box(material,x0,-1410-inner,z,x1,1410+inner,z+d,'u')
        inner = r
    for x in ROOMS:
        a = x-500-(20 if x<0 else 0)
        b = x+500+(20 if x>0 else 0)
        corners = [(a,-1430,806),(b,-1430,806),(b,1430,806),(a,1430,806)]
        f,r = (x,-922,984),(x,922,984)
        for i,ups in enumerate([[f],[r,f],[r],[f,r]]):
            p,q = corners[i],corners[(i+1)%4]
            axis = (Vector(q)-Vector(p)).normalized()
            uv = []
            for v in [p,q]+ups:
                delta = Vector(v)-Vector(p)
                uv.append((axis.dot(delta)/200,axis.cross(delta).length/200))
            poly('Clay',[p,q]+ups,(0,0,1),uv)
            if near:
                line('Clay',p,ups[-1],8,steps=6)
                if i%2==0 or abs(p[0])>1500:
                    line('black',p,q,4,steps=6)
            if close and i%2==0:
                out = Vector((0,1 if i else -1,0))
                span = (Vector(q)-Vector(p)).length
                n = round(span/20)
                for j in range(n):
                    mid = Vector(p)+axis*(j+.5)*span/n
                    tip = mid.lerp(Vector(ups[0]),.055)
                    for k in range(4):
                        pts = [v+axis*8.6*math.cos(m*math.pi/4)+Vector((0,0,7*math.sin(m*math.pi/4)))
                               for v,m in [(mid+out*6,k),(mid+out*6,k+1),(tip,k+1),(tip,k)]]
                        poly('Clay',pts,(0,0,1))
        line('Clay',f,r,10,steps=8)
        if near:
            # Warm ceramic pots seated on a capped masonry flue.
            dx = x+206
            box('Plaster',dx-43,568,882,dx+43,643,1038,'fblr')
            box('Granite',dx-47,564,1034,dx+47,647,1044)
            for offset in (-21,21):
                xx = dx+offset
                line('Clay',(xx,605,1044),(xx,605,1085),13,10,9,False)
                line('Clay',(xx,605,1083),(xx,605,1088),12,12,9,False)
                line('dark',(xx,605,1084),(xx,605,1085),10,10,9)


def frontage():
    # The upper residences have a shared stone cornice. Granite piers mark the historic party walls.
    box('Plaster',-1500,-1410,435,1500,1410,780,'lbru')
    box('Faience',-1460,-1410,457,1460,-1409,777,'f')
    box('Granite',-1500,-1417,431,1500,-1390,457,'fblru')
    box('Granite',-1504,-1421,423,1504,-1392,433,'flrut')
    for x in BALCONIES:
        window(x,-1410,478)
        balcony(x)
    window(0,-1410,513)
    for x in (-1230,-790,-425,0,425,790,1230):
        window(x,1410,524,False)
        if near and x!=0:
            window(x,1410,130,False)
    for s in (-1,1):
        for y in range(-1150,1151,460):
            window(1500*s,y,514,False,True)
        box('Granite',s*1500-6,-1410,431,s*1500+6,1410,451,'lrtu')
        for x,w in [(s*1450,50),(s*565,33),(s*995,33)]:
            high = 778 if abs(x)!=995 else 319
            box('Granite',x-w,-1415,4,x+w,-1390,high,'fblr')
            if near:
                for z in range(4,high-1,57):
                    box('Granite',x-w-.5,-1419,z+.75,x+w+.5,-1414,min(high,z+57),'flrtu')
            box('Granite',x-w-3,-1423,3,x+w+3,-1389,61,'fblrt')
            box('Granite',x-w-2,-1421,296,x+w+2,-1389,318,'fbrltu')
            if close and abs(x)!=995:
                for a in range(337,414,13):
                    box('Granite',x-w+2,-1420,a,x+w-2,-1418,a+10,'flrtu')
        if near:
            for x in [s*1474,s*565]:
                line('black',(x,-1427,9),(x,-1427,806),5,steps=7)
                line('black',(x,-1427,10),(x,-1440,5),5,steps=7)
                for z in range(56,804,135):
                    line('steel',(x,-1427,z),(x,-1427,z+3),5.8,steps=7)
                    box('black',x-3,-1425,z,x+3,-1416,z+3,'lrtu')
    box('Granite',-1506,1391,431,1506,1416,451,'blrtu')
    box('walnut',-1400,-1409,315,1400,-1388,435,'bfut')
    # A single sign in the centre and two matching blind cast-iron panels on the wings.
    for x,w in [(0,530),(-998,397),(998,397)]:
        box('p_char',x-w,-1417,317,x+w,-1408,418,'fltru')
        for z in (317,414):
            box('brass',x-w,-1419,z,x+w,-1416,z+4,'ftu')
        for k in (-1,1):
            a = x+k*(w-2)
            box('brass',a-2,-1419,321,a+2,-1416,414,'flr')
            if near:
                for z in (327,407):
                    line('brass',(a-k*9,-1417,z),(a-k*9,-1419,z),1.6,steps=6)
        if x and near:
            for z in (341,393):
                box('b_walnut',x-w+29,-1418,z,x+w-29,-1417,z+2,'ftu')
            for k in range(-4,5):
                c = x+k*78
                for d in (-1,1):
                    line('brass',(c-38,-1418,368),(c,-1418,368+d*23),1.3,steps=4,caps=False)
                    line('brass',(c,-1418,368+d*23),(c+38,-1418,368),1.3,steps=4,caps=False)
                if close:
                    line('brass',(c,-1417,368),(c,-1419,368),5,steps=8)

    # Central transom, side jambs and twin tracks. Keep Y -1406.3 .. -1393.7 clear.
    box('walnut',-136,-1413,244,136,-1390,255,'fbu')
    box(GLASS,-136,-1409,255,136,-1408,308,'f')
    box('walnut',-136,-1413,307,136,-1390,318,'fbu')
    for x in (-93,-47,0,47,93):
        box('brass',x-1.6,-1412,255,x+1.6,-1407,307,'fblr')
    for a,b in [(-170,-136),(136,170)]:
        box('walnut',a,-1417,4,b,-1407,315,'fblr')
        box('walnut',a,-1393,4,b,-1390,315,'fblr')
        if near:
            box('b_walnut',a+3,-1418,21,b-3,-1417,304,'flrtu')
            box('walnut',a+6,-1419,24,b-6,-1418,301,'flrtu')
        box('brass',a+10,-1420,103,b-10,-1417,128)
        box('lock',a+12,-1420.2,110,b-12,-1420,120,'f')
    box('Granite',-136,-1418,0,136,-1390,4,'flrt')
    for x in (-134,134):
        box('brass',x-1,-1407,4,x+1,-1393,4.06,'t')
    for x in FRONT:
        a,b = x-180,x+180
        box('Granite',a,-1419,3,b,-1407,23,'ftlr')
        box('walnut',a,-1416,23,b,-1407,82,'fblrt')
        box('walnut',a,-1393,4,b,-1390,82,'fblrt')
        # Ground-floor shopfront glass is spawned at runtime by APryorsShopGlass so it can shatter and open.
        for xx in (a,b-7):
            box('walnut',xx,-1416,82,xx+7,-1407,308,'fblr')
            box('walnut',xx,-1393,82,xx+7,-1390,308,'fblr')
        for z in (77,297):
            box('walnut',a,-1417,z,b,-1407,z+6,'fbtu')
            box('brass',a,-1418,z+4,b,-1407.4,z+6,'ftu')
        box('walnut',a,-1416,303,b,-1390,317,'fbu')
        if near:
            for z in (246,255):
                box('walnut',a+7,-1416,z,b-7,-1407,z+4,'fbtu')
            for xx in range(a+30,b,60):
                box('brass',xx-1.6,-1414,259,xx+1.6,-1408,297,'fblr')
            box('dark',a+3,-1416.4,26,b-3,-1416,74,'f')
            box('walnut',a+7,-1416.8,29,b-7,-1416,71,'flrtu')
            for xx in (a+7,b-9):
                box('brass',xx,-1415,83,xx+2,-1407,246,'fblr')

def envelope():
    box('Granite',-1500,-1410,-5,1500,1410,4,'fblr')
    box('Limestone',-1480,-1390,0,1480,1390,4,'t')
    box('Plaster',-1500,1390,4,1500,1410,435,'fblr')
    box('Granite',-1503,1409,3,1503,1415,58,'blrt')
    for s in (-1,1):
        a,b = sorted((s*1480,s*1500))
        box('Plaster',a,-1390,4,b,1390,435,'lr')
        box('Granite',s*1500-5,-1390,3,s*1500+5,1390,58,'lrt')
        # Heavy corner and intermediate quoin strips on the neighbouring streets.
        for y in [-1320,-920,0,920,1350]:
            box('Granite',s*1500-4,y-22,53,s*1500+7,y+22,780,'fblr')
            if near:
                for z in [87,399,451,755]:
                    box('Granite',s*1500-5,y-25,z,s*1500+10,y+25,z+9,'ftublr')
        # Keep a track behind each jamb for both leaves to park in.
        for aa,bb in [(527,603),(956,1034),(1386,1405)]:
            aa,bb = sorted((s*aa,s*bb))
            box('walnut',aa,-1411,4,bb,-1391,318,'fblr')
        # Perimeter skirting and dado. No panels with working fronts or pulls.
        for d0,d1,z0,z1,k in [(1475,1480,4,97,'walnut'),(1472,1476,4,15,'dark'),
                              (1472,1479,95,103,'b_walnut'),(1471.5,1474,100,101,'brass')]:
            a,b = sorted((s*d0,s*d1))
            # Interrupt all dado courses at the six case openings.
            gaps = [-1390] + [e for y in CASES for e in (y-187,y+187)] + [510]
            for lo,hi in zip(gaps[::2],gaps[1::2]):
                box(k,a,lo,z0,b,hi,z1,'lrtu')
        if near:
            for y in [-1200,-620,-77,442]:
                a,b = sorted((s*1469,s*1480))
                box('walnut',a,y-13,13,b,y+13,410,'fblr')
                box('brass',a-.7,y-2,24,b+.7,y+2,389,'fblr')
                box('Granite',a-2,y-17,382,b+2,y+17,402,'fblrtu')
                side = 'l' if s==1 else 'r'
                box('p_cream',a,y+28,319,b,y+174,352,'fblrtu')
                box('grille',a-.2,y+32,322,b+.2,y+170,349,side)


def plinth(x,y,w,d,h):
    """Continuous fixed pedestal. Horizontal brass strip, no fictitious drawers."""
    a,b,u,v = x-w*.5,x+w*.5,y-d*.5,y+d*.5
    box('dark',a+3,u+3,4,b-3,v-3,13,'fblr')
    box('walnut',a+1,u+1,13,b-1,v-1,h-6,'fblr')
    box('walnut',a,u,h-6,b,v,h,'fblrtu')
    if near:
        box('b_walnut',a,u,13,b,v,17,'fblrt')
        box('brass',a+.4,u+.4,h-8,b-.4,v-.4,h-6,'fblr')


def fittings():
    for x in FRONT:
        plinth(x,-1340,360,70,82)
        box('walnut',x-180,-1390,4,x+180,-1375,82,'lrt')
        box('walnut',x-180,-1390,286,x+180,-1303,302,'ublr')
        box('brass',x-180,-1304,289,x+180,-1302,291,'btu')
        if near:
            for d in (-90,90):
                line('black',(x+d,-1340,272),(x+d,-1340,286),7,8,8,False)
                line(LIGHT,(x+d,-1340,271),(x+d,-1340,272),6,steps=8)
    for s in (-1,1):
        for y in CASES:
            a,b = sorted((s*1415,s*1475))
            aa,bb = sorted((s*1475,s*1480))
            plinth(s*1445,y,60,374,83)
            box('p_cream',aa,y-180,83,bb,y+180,210,'lr')
            box('walnut',a,y-180,140,b,y+180,144,'lrtu')
            box('walnut',a-1,y-187,210,b+1,y+187,225,'fblrtu')
            for j in (-187,180):
                box('walnut',a,y+j,83,b,y+j+7,210,'fblr')
            for z in [139.5,209.7]:
                box(LIGHT,a+8,y-166,z,b-8,y+166,z+.55,'u')
            if near:
                for z in [141,216]:
                    box('brass',a-.6,y-186,z,b+.6,y+186,z+1.5,'lr')
                for k in [-184,184]:
                    box('brass',a-.35,y+k-1,86,b+.35,y+k+1,207,'lr')
                # A shallow pediment marks the top of each recessed case.
                box('b_walnut',a-3,y-191,225,b+3,y+191,231,'fblrtu')
                box('walnut',a,y-188,231,b,y+188,236,'fblrt')
    for x in ROOMS:
        # Bolted worktops with a clear knee space and two fixed frame trestles.
        box('walnut',x-180,1305,91,x+180,1375,99)
        box('brass',x-179,1304.6,92,x+179,1305,94,'f')
        for d in (-158,158):
            box('black',x+d-5,1310,4,x+d+5,1371,91,'fblr')
            box('walnut',x+d-6,1309,16,x+d+6,1372,82,'fblrtu')
        box('walnut',x-156,1367,31,x+156,1371,60)
        box('walnut',x-157,1314,79,x+157,1321,91,'fbu')
        if near:
            for off in (-133,133):
                t = x+off
                box('black',t-6,1381,198,t+6,1390,242,'fblrtu')
                line('brass',(t,1380,232),(t,1339,232),2.4,steps=7)
                line('black',(t,1339,233),(t,1339,218),3.7,steps=7)
                line('p_char',(t,1339,203),(t,1339,219),16,5,10,False)
                line(LIGHT,(t,1339,202),(t,1339,203),15,steps=10)
        # Back-wall services stay well above the pick-up volumes.
        box('grille',x-75,1387,309,x+75,1388,339,'f')
        box('steel',x-80,1388,305,x+80,1390,343,'flrtu')
        if near:
            for d in (-86,86):
                line('steel',(x+d,1387,245),(x+d,1387,435),2.2,steps=6)
        backsplash = {-1000:'Faience',0:'Plaster',1000:'Granite'}[x]
        box(backsplash,x-185,1388,93,x+185,1390,184,'flrt')
        for z in [91,184]:
            box('b_walnut',x-185,1386,z,x+185,1390,z+4,'flrtu')


def arch(x):
    # Elliptical archivolt with a voussoir reveal, splayed stone joints and central keystone.
    count = (24 if close else 16) if near else 8
    for i in range(count):
        u,v = math.pi*i/count,math.pi*(i+1)/count
        def pt(t,y,r=0):
            return (x+(200+r)*math.cos(t),y,266+(95+r)*math.sin(t))
        for y,d in [(510,-1),(530,1)]:
            a,b = pt(u,y),pt(v,y)
            poly('Plaster',[a,b,(b[0],y,435),(a[0],y,435)],(0,d,0))
            if near:
                y0 = y+6*d
                poly('Granite',[pt(u+.002,y0),pt(v-.002,y0),pt(v-.002,y0,27),pt(u+.002,y0,27)],(0,d,0))
                poly('Granite',[pt(u,y0,27),pt(v,y0,27),pt(v,y,27),pt(u,y,27)],(math.cos(u),0,math.sin(u)))
                if close:
                    poly('brass',[pt(u,y0+d*.5,4),pt(v,y0+d*.5,4),pt(v,y0+d*.5,6),pt(u,y0+d*.5,6)],(0,d,0))
        lo,hi = (504,536) if near else (510,530)
        poly('Granite',[pt(u,lo),pt(v,lo),pt(v,hi),pt(u,hi)],(-math.cos(u),0,-math.sin(u)))
    for s in (-1,1):
        a,b = sorted((x+200*s,x+227*s))
        # Stop the upright at each change of profile. No coplanar faces on the reveal.
        box('Granite',a,504,47 if near else 4,b,536,244 if near else 266,'fblr')
        if near:
            box('Granite',a,504,261,b,536,266,'fblr')
            box('Granite',a,501,244,b,539,261,'ftublr')
            box('Granite',a,501,4,b,539,47,'ftblr')
            box('brass',a+8,503,50,b-8,504,238,'f')
    if close:
        box('Granite',x-15,500,362,x+15,540,401,'fblrtu')


def partitions():
    for s in (-1,1):
        c = s*500
        box('Plaster',c-10,530,4,c+10,1390,435,'lr')
    for a,b in [(-1480,-1200),(-800,-200),(200,800),(1200,1480)]:
        box('Plaster',a,510,4,b,530,435,'fb')
        lo,hi = a+(27 if a>-1480 else 0), b-(27 if b<1480 else 0)
        box('walnut',lo,504,4,hi,510,99,'ft')
        box('b_walnut',lo,502,95,hi,505,103,'ftu')
        if near:
            # Recessed cream fields picked out in moulding between the three arches.
            c=(a+b)/2
            w=(b-a)/2-67
            for z in [132,313]:
                box('b_walnut',c-w,507,z,c+w,510,z+4,'ftu')
            for d in (-w,w-4):
                box('b_walnut',c+d,507,136,c+d+4,510,313,'flr')
            for d in (-w+41,w-41):
                box('black',c+d-5,501,204,c+d+5,510,249,'fblrtu')
                line('brass',(c+d,505,219),(c+d,484,219),2,steps=6)
                line('brass',(c+d,484,216),(c+d,484,227),5,7,8)
                line(LIGHT,(c+d,484,227),(c+d,484,253),7,12,10)
    for x in ROOMS:
        arch(x)
        # Workroom ceramic wainscot, service office walnut lining, bolted steel to the vault.
        key = {-1000:'Faience',0:'walnut',1000:'p_grey'}[x]
        for s in (-1,1):
            t = x+s*(480 if abs(x+s*490)>1400 else 490)
            a,b = sorted((t,t-s*4))
            box(key,a,531,4,b,1389,126,'lrt')
            box('dark',a-2,531,4,b+2,1389,17,'lrt')
            box('steel' if x>0 else 'b_walnut',a-1,531,123,b+1,1389,132,'lrtu')
            if near:
                for i in range(4):
                    y=575+i*244
                    if x==1000:
                        box('black',a-4,y,17,b+4,y+12,427,'fblr')
                        if close:
                            for z in [28,110,211,383]:
                                line('steel',(a-5,y+6,z),(b+5,y+6,z),2,steps=6)
                    elif x==-1000:
                        box('p_cream',a-2,y,263,b+2,y+65,293,'fblrtu')
                        box('grille',a-2.5,y+3,265,b+2.5,y+62,291,'lr')
                    else:
                        box('walnut',a-2,y,112,b+2,y+7,418,'fblr')
        if near:
            c = x+312
            box('steel',c-40,1384,238,c+40,1390,335,'flrtu')
            box('p_grey',c-37,1383,241,c+37,1384,332,'f')
            box('grille',c-31,1382.7,249,c+31,1383,263,'f')
            for t in (c-14,c+14):
                line('black',(t,1386,335),(t,1386,435),2.5,steps=7)


def ceiling():
    # Cross beams border recessed coffer fields and leave a continuous clear floor.
    for y in [-1360,-735,-125,485]:
        box('walnut',-1480,y-15,398,1480,y+15,435,'fbu')
        if near:
            box('b_walnut',-1480,y-19,421,1480,y+19,431,'fbu')
            box('brass',-1480,y-2,397.5,1480,y+2,398,'u')
    for x in [-1250,-750,-250,250,750,1250]:
        box('walnut',x-13,-1390,405,x+13,510,435,'lru')
        if near:
            box('b_walnut',x-20,-1390,426,x+20,510,434,'lru')
            box('brass',x-2,-1390,404.4,x+2,510,405,'u')
    for x,y,z in PENDANTS:
        if near:
            line('walnut',(x,y,430),(x,y,435),38,43,12)
            line('brass',(x,y,429),(x,y,430),22,23,12)
            pendant(x,y,z,429)
        else:
            line(LIGHT,(x,y,z-4),(x,y,z+1),14,18,6)
            line('black',(x,y,z+1),(x,y,435),1.6,steps=4,caps=False)
    for x in ROOMS:
        pendant(x,955,310,435)
        for y in [612,1295]:
            box('black' if x>0 else 'walnut',x-479,y-13,403,x+479,y+13,435,'fbu')
        if near and x!=0:
            for d in (-305,305):
                line('steel',(x+d,533,397),(x+d,1388,397),8,steps=8)
                for y in [600,953,1296]:
                    box('black',x+d-10,y-4,386,x+d+10,y+4,435,'fbulr')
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

report = {}
for lod in range(3):
    rng = random.Random(217)
    close,near = lod == 0,lod < 2
    faces = []
    envelope()
    frontage()
    roof()
    fittings()
    partitions()
    ceiling()
    house = write_mesh(NAME,(0,0,0))
    assert len(house.data.materials)==8
    bpy.ops.object.select_all(action='DESELECT')
    house.select_set(True)
    bpy.context.view_layer.objects.active = house
    dest = HERE if lod == 0 else WORK
    bpy.ops.export_scene.gltf(filepath=str(dest/f'{NAME}_LOD{lod}.glb'),use_selection=True,
                              export_tangents=True,export_image_format='AUTO')
    house.hide_set(lod>0)
    house.hide_render = lod>0
(HERE/'report.json').write_text(json.dumps(report,indent=2))
assert json.loads((HERE/'boxes.json').read_text())==list(volumes())
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Gallery.blend'))
print('GALLERY_SOURCE PASS')
