"""Blender 4.5, background. Retain the original station above and around the openings."""
from pathlib import Path
import math
import json
import sys
import hashlib

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent/'Pryors.uproject').is_file())
CITY = ROOT / 'Assets/Maps/PortoGaia'
ENV = ROOT / 'Assets/Environments'
ORIGINAL = ENV / 'SaoBento'
sys.path[:0] = [str(ENV / 'Pharmacy/surfaces'), str(CITY / 'Districts')]
import surfaces
import plan

SX, SY, SZ = plan.SITES[5][1:4]
FLOOR = .04
NAME = 'SM_SaoBentoHall'
LIGHTS = json.loads((HERE / 'lights.json').read_bytes())
PORTALS = (-7.6, 0., 7.6)
# Execute only the original definitions on an in-memory copy. Never enter
# its export loop, or redirect its outputs over the delivered station.
source = ORIGINAL / 'build.py'
base, marker, tail = source.read_text(encoding='utf8').partition('\nfor lod in range(3):')
assert marker and 'save_as_mainfile' not in base and 'export_scene' not in base
old = dict(__file__=str(source))
exec(compile(base, str(source), 'exec'), old)
G, A, I, V, Z, W = old['materials']
mats = old['mats']
paths = {k: v[0] for k, v in old['materials'].items()}
T, H, B, F, C, D, P, L = ('azulejo', 'wood', 'boards', 'floor', 'glass', 'granite', 'plaster', 'Opal')
for key in (T, H, B, F, C, D, P):
    mats[key] = surfaces.mat(key)
    mats[key].name = key
    paths[key] = 'Pharmacy/' + ('M_Pharmacy_Glass' if key == C else 'MI_Pharmacy_' + key)
K = 'Cobalt'
mats[K] = mats[T].copy()
mats[K].name = K
for node in mats[K].node_tree.nodes:
    if node.type == 'TEX_IMAGE':
        node.image = bpy.data.images.load(str(ENV/'Porto14'/f'Cobalt_{node.label}.png'))
        if node.label != 'basecolor':
            node.image.colorspace_settings.name = 'Non-Color'
paths[K] = 'Porto14/M_CM_Porto14_Cobalt'
mats[L] = bpy.data.materials.new(L)
mats[L].use_nodes = True
opal = mats[L].node_tree.nodes.get('Principled BSDF')
opal.inputs['Emission Color'].default_value = (.86, .82, .72, 1)
opal.inputs['Emission Strength'].default_value = 1.15
paths[L] = 'Interiors/CornerMarket/M_CM_Architecture_MarketDiffuser'
# Avoid case-insensitive material-name collisions on FBX import.
mats[C].name = 'ClearPane'
mats[D].name = 'Inlay'
paths = {mats[k].name: '/Game/Pryors/Environments/' + p for k, p in paths.items()}
for p in paths.values():
    assert (ROOT/'Content'/p.removeprefix('/Game/')).with_suffix('.uasset').is_file(), p

raw_box = old['box']
raw_face = old['face']
raw_window = old['casement']


# Seven more 2.26 m window bays behind the original site. The front
# and old passage doors remain on the surveyed coordinates.
EXT = 15.82
REAR = -9.40-EXT
SIDEWAYS = (-17.09, -1.27)
GAPS = [(t-1.24,t+1.24) for t in SIDEWAYS]
PIERS = (-24.54,-19.92,-14.64,-9.49,-4.10,1.18,5.55)
CENTRE = -9.51
WING = -8.81
DEPTH = 31.42
WING_DEPTH = 32.82


def long_roof(k,pts):
    def shift(y,z):
        # The central lantern moves half a bay run. Wing quoins
        # stay vertical, including their 11.35 m upper corners.
        if -620 <= y <= 310 and z >= 1135:
            return y-791
        return y-1582 if y < -700 else y
    raw_face(k,[(x,shift(y,z),z) for x,y,z in pts])


def facade_windows():
    # Keep full-resolution reveals across the new span. Lower windows
    # yield to the public doors. No scaling of panes or stone surrounds.
    def place(k,x,y,z,w,d,h):
        if y < -920:
            raw_box(k,x,y-1582,z,w,d,h)
            return
        for offset in (0,-1582):
            if z<340 and abs(y+127)<70:
                continue
            raw_box(k,x,y+offset,z,w,d,h)
    old.update(face=raw_face, box=place)
    side_source()
    old.update(face=long_roof, box=exterior_box)


side_source = old['side_windows']


def exterior_box(k, x, y, z, w, d, h):
    # The source solids used to span the entire hall. Retain the unopened
    # upper floors. Recreate plinths and belts as perimeter courses below.
    if d >= 1500 and z < 836:
        bottom = max(z,405 if x else 836)
        if z+h > bottom:
            raw_box(k, x, y, bottom, w, d, z+h-bottom)
        return
    if abs(x) >= 1690 and abs(y+127) < 70 and z < 340:
        return  # ground casement at each side exit
    raw_box(k, x, y, z, w, d, h)


def exterior_window(x, y, b, h, w, door=False):
    if door and y == 621 and x/100 in PORTALS:
        raw_box(G, x, y+11, b+h, w+34, 24, 16)
        for side in (-1, 1):
            raw_box(A, x+side*(w*.5+7), y+9, b, 15, 20, h)
        return
    raw_window(x, y, b, h, w, door)


def face(k, points, *, vertical=False, origin=(0., 0.)):
    # UE metres, +Y towards Rua dos Clerigos. Reflection and reversed
    # winding preserve outward normals. Map the new work at fitted scale.
    ps = [Vector((x, -y, z)) for x, y, z in reversed(points)]
    q = [Vector((p.x*SX, p.y*SY, p.z*SZ)) for p in ps]
    normal = (q[1]-q[0]).cross(q[2]-q[0]).normalized()
    assert normal.length > .99, (k, points)
    u = Vector((1, 0, 0)) if abs(normal.z) > .999 else Vector((-normal.y, normal.x, 0)).normalized()
    v = normal.cross(u)
    if vertical and abs(normal.z) < .1:
        u, v = v, -u
    if k in old['materials']:
        a = b = old['materials'][k][2]/100
    else:
        a, b = surfaces.span(k) if k not in (L,K) else (1, 1)
        if k == T and min(p.z for p in ps) > 3.2:
            a = b = 2.4
    faces.append(list(range(len(verts), len(verts)+len(ps))))
    verts.extend(ps)
    uv.extend(((u.dot(p)-origin[0])/a, (v.dot(p)-origin[1])/b) for p in q)
    slots.append(list(mats).index(k))


def solid(role, x, y, z, w, d, h):
    assert min(w, d, h) > 0 and z >= 0
    boxes.append([role, *[round(i, 5) for i in (x, y, z+h/2, w, d, h)]])


def box(k, x, y, z, w, d, h, block=None, omit=()):
    if block:
        solid(block, x, y, z, w, d, h)
    p = [(x+i*w/2, y+j*d/2, t) for t in (z, z+h)
         for i, j in [(-1,-1), (1,-1), (1,1), (-1,1)]]
    for index, ids in enumerate(((3,2,1,0), (4,5,6,7), (0,1,5,4),
                                 (1,2,6,5), (2,3,7,6), (3,0,4,7))):
        if index not in omit:
            face(k, [p[i] for i in ids], vertical=k == H and h > max(w,d),
                 origin=(0., z*SZ) if k in (B,T) else (0.,0.))


def segments(a, b, gaps):
    for lo, hi in gaps:
        if lo > a:
            yield (lo+a)/2, lo-a
        a = hi
    if b > a:
        yield (b+a)/2, b-a


def floor_tile(x, y, w, d):
    # A single level stone pavement. Two nested granite borders meet the
    # field tiles edge to edge, including the returns in the two wings.
    solid('Floor', x, y, 0, w, d, FLOOR)
    for k, inset in ((D,.55), (F,.17), (D,.085)):
        for s in (-1,1):
            box(k, x, y+s*(d-inset)/2, 0, w, inset, FLOOR)
            box(k, x+s*(w-inset)/2, y, 0, inset, d-inset*2, FLOOR)
        w, d = w-2*inset, d-2*inset
    box(F, x, y, 0, w, d, FLOOR)


def shell():
    floor_tile(0, CENTRE, 19.6, DEPTH)
    box(A, 0, -24.99, 0, 19.6, .46, 8.36, 'Back')
    for x, w in segments(-9.8, 9.8, [(j-1.14, j+1.14) for j in PORTALS]):
        box(A, x, 5.97, 0, w, .46, 3.11, 'Front')
        box(G, x, 6.29, 0, w, .22, .72, 'Plinth')
    box(A, 0, 5.97, 3.11, 19.6, .46, 5.25, 'Front')
    for z, h, end in [(0,.72,25.42),(3.4,.24,25.47)]:
        box(G, 0, -(end+25.14)/2, z, 19.64, end-25.14, h)
        if z:
            box(G, 0, 6.30, z, 19.64, .30, h)
        else:
            solid('BackBase', 0, -25.32, 0, 19.64, .2, h)
    solid('Roof', 0,CENTRE,8.36,19.60,DEPTH,.91)
    solid('Roof', 0,CENTRE,9.27,19.00,9.10,2.21)
    solid('Roof', 0,CENTRE,11.48,18.10,3.94,1.05)
    for s in (-1,1):
        x = s*13.40
        floor_tile(x,WING,7.2,WING_DEPTH)
        box(A,x,-24.99,0,7.2,.46,4.05,'Back')
        box(A,x,7.37,0,7.2,.46,4.05,'WingFront')
        box(A,s*10.01,6.67,0,.42,.94,4.05,'Return')
        box(A,s*9.63,CENTRE,4.05,.34,DEPTH,4.31,'Gallery')
        solid('Roof',x,WING,4.05,7.2,WING_DEPTH,7.62)
        solid('Roof',x,WING,11.67,5.8,29.62,2.91)
        for y, d in segments(REAR,7.6,GAPS):
            box(A,s*16.77,y,0,.46,d,3.1,'Side')
            box(G,s*17.10,y,0,.28,d,.75,'Plinth')
        box(A,s*16.77,WING,3.1,.46,WING_DEPTH,.95,'Side')
        for z, h, lip in [(0,.75,.24),(3.46,.22,.28)]:
            for a, end in [(-1,REAR),(1,7.6)]:
                box(G,x,end+a*(lip-.06)/2,z,7.2+2*lip,lip+.06,h)
                if z == 0:
                    solid('WingBase',x,end+a*lip/2,z,7.2+2*lip,lip,h)
            if z:
                box(G,s*17.10,WING,z,.36,WING_DEPTH,h)
            box(G,s*(9.8-lip/2),6.89,z,lip,1.42,h)
    for x in PORTALS:
        portal(x,6.20,1.14,0)
    for s in (-1,1):
        for side in SIDEWAYS:
            portal(side,17,1.24,s)


def portal(cx, depth, half, side):
    # Transoms remain fixed. The steel jambs and folded timber reveals
    # finish the through cut. No glass face crosses a walking opening.
    def part(k,u,v,z,w,d,h,block=None):
        if side:
            box(k,side*(depth+v),cx+u,z,d,w,h,block)
        else:
            box(k,cx+u,depth+v,z,w,d,h,block)
    part(D,0,.13,0,2*half,.26,FLOOR,'Floor')
    part(C,0,-.08,2.78,2*half,.018,.33,'Transom')
    part(I,0,-.08,2.752,2*half,.15,.08,'Lintel')
    part(H,0,-.23,3.05,2*half,.48,.06)
    if side:
        part(G,0,.09,3.10,2*half+.47,.32,.19)
    for s in (-1,1):
        if side:
            part(G,s*(half+.092),.10,.04,.184,.31,3.06,'Jamb')
        part(H,s*(half-.04),-.19,.04,.08,.56,3.07,'Jamb')
        part(I,s*(half-.081),.05,.04,.036,.085,2.73)
        part(D,s*(half+.026),-.46,.04,.252,.18,2.98)
        part(D,s*(half+.04),-.46,3.02,.37,.24,.14)
        if lod < 2:
            part(I,s*(half-.091),-.245,.07,.032,.18,.21)
            for z in (.23,1.35,2.53):
                part(I,s*(half-.084),-.38,z,.041,.08,.12)
    if lod < 2:
        for i in range(-2,3):
            part(I,i*half/3,-.08,2.78,.036,.06,.32)


def enamel(x,y,nx,ny,a,z,b,h,size):
    # Sample ONLY the floral outer stripe of the existing cobalt ceramic.
    # Each straight section follows the same pitch, including mitred turns.
    along = SY if nx else SX
    r = math.hypot((b-a)*along,(h-z)*SZ)
    u,v = -(h-z)*SZ*size/(2*r*along), (b-a)*along*size/(2*r*SZ)
    corners = ((a-u,z-v),(b-u,h-v),(b+u,h+v),(a+u,z+v))
    face(K,[(x-ny*t,y+nx*t,q) for t,q in corners])
    uv[-4:] = [(r/9.6,.470),(0,.470),(0,.497),(r/9.6,.497)]


def panel(x, y, nx, ny, width, bottom, height, k=T):
    # Projecting ceramic fields with a stone drip, dark inlay and deep sill.
    def strip(m,u,v,z,w,d,h):
        box(m, x+nx*v-ny*u, y+ny*v+nx*u, z,
            d if nx else w, w if nx else d, h, omit=(5 if nx==1 else 3 if nx else 2 if ny==1 else 4,))
    strip(k,0,.026,bottom,width,.058,height)
    if width > 1.15 and height > 1.3:
        def line(a,z,b,h,size=.19):
            enamel(x+nx*.063,y+ny*.063,nx,ny,a,z,b,h,size)
        r = width/2-.183
        low, high = bottom+.21, bottom+height-.21
        for s in (-1,1):
            line(-r,low if s<0 else high,r,low if s<0 else high)
            line(s*r,low-.07,s*r,high+.07)
        if width>2.2:
            mid = (low+high)/2
            rw, rh = (high-low)*.322*SZ/(SY if nx else SX),(high-low)*.322
            for s in (-1,1):
                for d in (-1,1):
                    line(0,mid+d*rh,s*rw,mid,.174)
                if r > 1.7*rw:
                    u = s*(r+rw)*.5
                    for d in (-1,1):
                        line(u-.17,mid,u,mid+d*.24,.12)
                        line(u+.17,mid,u,mid+d*.24,.12)
    if lod < 2:
        for s in (-1,1):
            strip(D,s*(width/2-.039),.055,bottom,.078,.073,height)
            strip(D,0,.058,bottom+height/2+s*(height/2-.041),width-.156,.074,.082)
            if not lod:
                strip(W,s*(width/2-.097),.06,bottom+.085,.032,.04,height-.17)
                strip(W,0,.062,bottom+height/2+s*(height/2-.102),width-.21,.04,.031)
    strip(W,0,.06,bottom-.09,width+.06,.167,.089)
    strip(W,0,.049,bottom+height,width+.04,.139,.071)


def arcades():
    # The same construction on both sides, with three segmental arches
    # and four cut-stone pilasters per wing. No rectangular plug below the arc.
    for s in (-1,1):
        x = s*9.63
        ys = PIERS
        for y in ys:
            box(D,x,y,FLOOR,.61,.66,2.92,'Pier')
            box(P,x,y,2.96,.53,.66,1.09,'Spandrel')
            box(G,x,y,FLOOR,.82,.87,.49,'PierFoot')
            box(W,x,y,.53,.73,.78,.13)
            box(W,x,y,2.79,.75,.80,.17)
            if lod < 2:
                for z in (.64,2.68):
                    box(D,x,y,z,.69,.74,.075)
                for side in (-1,1):
                    panel(x+side*.305,y,side,0,.5,.89,1.57)
        for y0, y1 in zip(ys,ys[1:]):
            span = y1-y0-.66
            middle = (y1+y0)/2
            n = (16,10,6)[lod]
            def archpoint(i, extra=0):
                t = math.pi*i/n
                return middle-(span/2+extra)*math.cos(t), 2.96+(.71+extra)*math.sin(t)
            for i in range(n):
                y,z = archpoint(i)
                b,h = archpoint(i+1)
                # Front +X, back -X and the underside of the intrados.
                for side in (-1,1):
                    def along(u, v):
                        return x+side*.265, u, v
                    poly = [along(y,z),along(b,h),along(b,4.05),along(y,4.05)]
                    face(P,poly[::side])
                    if lod < 2:
                        a,c = archpoint(i,.16)
                        r,t = archpoint(i+1,.16)
                        poly = [(x+side*.311,u,v) for u,v in [(y,z),(b,h),(r,t),(a,c)]]
                        face(D if i%2 else G,poly[::side])
                        face(D, [(x+side*.265,y,z),(x+side*.265,b,h),
                                 (x+side*.311,b,h),(x+side*.311,y,z)][::side])
                face(D,[(x-.265,y,z),(x-.265,b,h),(x+.265,b,h),(x+.265,y,z)])
            solid('Arch',x,middle,3.67,.53,span,.38)
            if lod < 2:
                box(W,x,middle,3.61,.71,.24,.31)
            panel(s*9.46,middle,-s,0,span-.19,4.53,2.58)
        box(W,s*9.32,CENTRE,4.12,.33,30.92,.19)
        box(W,s*9.27,CENTRE,7.40,.38,30.92,.20)


def lining():
    # Echo the five window heads on the inner face of the high hall.
    for x in (-7.6,-3.8,0.,3.8,7.6):
        old['face'] = lambda k, pts: raw_face(k, [(a,1145-b,c) for a,b,c in pts[::-1]])
        old['arch'](int(x*100),572,420,666,136)
        old['face'] = raw_face
        panel(x,-24.76,0,1,3.46,3.90,3.26)
        if x not in PORTALS:
            panel(x,5.74,0,-1,2.63,.65,2.43)
    for i in range(6):
        x = -9.5+3.8*i
        box(D,x,-24.675,.04,.31,.25,7.42,'Pilaster')
        box(W,x,-24.59,3.42,.51,.28,.19)
        if i not in (0,5):
            box(D,x,5.66,.04,.32,.28,7.42,'Pilaster')
            box(W,x,5.57,3.42,.51,.31,.19)
            for s in (-1,1):
                panel(x+s*.36,5.74,0,-1,.37,.69,2.39)
    box(D,0,-24.685,.04,19,.23,.51,'Dado')
    for y, t in ((5.74,-1),(-24.76,1)):
        for z,h,d,k in [(3.30,.12,.17,D),(3.48,.26,.09,T),(3.76,.11,.24,W),
                        (7.43,.17,.28,W),(7.64,.41,.13,T),(8.07,.145,.35,W)]:
            box(k,0,y+t*(d/2-.01),z,18.96,d,h)
        for z in (3.61,7.85):
            enamel(0,y+t*.15,0,t,-9.41,z,9.41,z,.264)
    for s in (-1,1):
        # Side windows line up with the retained outer casements. Restrained
        # granite spandrels run below them and stop at the public door.
        for j in (-7,-6,-5,-3,-2,-1,0,1,2,4,5,6):
            y = -8.05+2.26*j
            box(V,s*16.508,y,1.,.08,1.07,2.10)
            box(D,s*16.455,y,.87,.18,1.40,.15)
            box(D,s*16.455,y,3.10,.18,1.40,.16)
            if lod < 2:
                box(I,s*16.452,y,1.,.065,.047,2.10)
                box(I,s*16.45,y,2.43,.062,1.13,.061)
                for a in (-1,1):
                    box(H,s*16.47,y+a*.57,1.,.126,.083,2.10)
            if j in (-7,-6,-3,-2,-1,0,1,4,5):
                panel(s*16.54,y+1.13,-s,0,.81,.78,2.39)
        for y,d in segments(-24.76,7.14,GAPS):
            box(D,s*16.49,y,.04,.16,d,.49,'Dado')
            box(T,s*16.504,y,.53,.09,d,.29)
        panel(s*13.40,7.14,0,-1,5.93,.75,2.48)
        box(D,s*13.4,7.055,.04,6.52,.185,.55,'Dado')
        panel(s*13.40,-24.76,0,1,5.98,.75,2.44)
        box(D,s*13.4,-24.675,.04,6.52,.185,.55,'Dado')
        box(W,s*13.37,7.004,3.52,6.6,.30,.22)
        box(W,s*13.37,-24.61,3.52,6.6,.30,.22)
        box(W,s*16.39,WING,3.52,.29,31.67,.22)


def desk(x,y,w,return_depth=0.):
    # Fixed architectural counter and kickboard, with a continuous slab top.
    box(B,x,y,.04,w,.49,.695,'Desk')
    box(D,x,y,.735,w+.12,.62,.094,'Coping')
    if lod < 2:
        for s in (-1,1):
            enamel(x,y+s*.249,0,s,-w*.49,.56,w*.49,.56,.18)
            box(H,x+s*(w/2+.006),y,.135,.015,.48,.53)
        box(I,x,y,.05,w+.06,.54,.097)
        box(H,x,y,.66,w+.045,.545,.064)
        n = max(2, round(w/.64))
        for j in range(n+1):
            box(H,x+(j/n-.5)*(w-.055),y,.145,.055,.526,.51)
    if return_depth:
        for s in (-1,1):
            u = x+s*(w/2-.15)
            v = y-(.62+return_depth)/2
            box(B,u,v,.04,.32,return_depth,.692,'ReturnDesk')
            box(D,u,v,.732,.42,return_depth,.097,'Coping')
            box(H,u,y-.31-return_depth,.04,.38,.1,.77,'Post')


def wickets(x,y,w,count,height):
    # Glazed upper screen set back from the sill, with open transaction slots.
    pitch = w/count
    box(H,x,y,height-.12,w+.16,.39,.12,'Rail')
    box(D,x,y,height,w+.28,.5,.09,'Rail')
    for i in range(count+1):
        u=x+(i-count*.5)*pitch
        box(H,u,y,.829,.111,.19,height-.94,'Post')
        if lod < 2:
            box(I,u,y,.83,.14,.23,.095)
            box(W,u,y,height-.23,.16,.22,.11)
    for i in range(count):
        u=x+(i-(count-1)*.5)*pitch
        box(C,u,y,1.115,pitch-.111,.023,height-1.235,'Screen')
        box(H,u,y,1.087,pitch-.111,.075,.05,'Rail')
        if lod < 2:
            box(H,u,y,height-.49,pitch-.111,.077,.064)
            for j in (-1,1):
                box(I,u+j*.238*pitch,y,height-.43,.029,.048,.31)
                box(H,u+j*.32*pitch,y,.83,.045,.086,.26)
            if not lod:
                box(I,u,y+.115,.829,.37,.21,.019)


def cover():
    # A two-sided operations recess shields the mission from street fire.
    desk(0,-8.25,3.45,1.87)
    wickets(0,-8.25,3.42,4,2.17)
    for s in (-1,1):
        box(H,s*1.57,-8.935,.829,.25,.74,1.28,'Partition')
        box(D,s*1.57,-8.935,2.109,.32,.75,.08,'Rail')
        box(B,s*1.57,-9.843,.829,.25,1.076,.745,'Partition')
        box(W,s*1.57,-9.843,1.574,.31,1.076,.075,'Rail')
        box(H,s*1.57,-8.405,.829,.25,.32,.745,'Partition')
        if lod < 2:
            panel(s*1.695,-9.843,s,0,.91,.971,.39)
        for y in SIDEWAYS:
            # Tiled transverse returns break crossfire between opposite doors.
            x = s*5.09
            box(D,x,y,.04,.62,2.55,.47,'BaffleBase')
            box(A,x,y,.51,.46,2.40,1.68,'Baffle')
            box(W,x,y,2.19,.59,2.54,.12,'Cap')
            box(D,x,y,2.31,.66,2.63,.081,'Cap')
            for side in (-1,1):
                panel(x+side*.23,y,side,0,2.21,.69,1.39)
                box(H,x,y+side*1.179,.5,.5,.06,1.684)
        desk(s*5.12,-13.68,2.54)
        desk(s*5.12,-19.92,2.54)
        desk(s*13.38,-19.92,3.12)
        wickets(s*13.38,-19.92,3.05,3,2.03)
        desk(s*13.47,-13.68,1.64)
        # A second bank of low counters off the central junction has
        # inside and outside approaches without closing a wing.
        desk(s*12.69,-8.81,2.74)
        wickets(s*12.69,-8.81,2.68,3,2.03)
        # Off-centre screening leaves three clear lanes through each wing.
        desk(s*5.09,1.94,2.43)
        desk(s*5.12,-4.10,2.54)
        desk(s*13.38,-4.10,3.12)
        wickets(s*13.38,-4.10,3.05,3,2.03)
        desk(s*13.47,1.18,1.64)
        for x,y in ((s*5.74,1.94),(s*5.74,-4.1),(s*5.74,-13.68),(s*5.74,-19.92)):
            box(D,x,y,.83,.46,.43,1.47,'Pier')
            box(W,x,y,2.30,.57,.53,.125,'Capital')
            if lod<2:
                for t in (-1,1):
                    panel(x,y+t*.215,0,t,.405,1.04,1.03)
        # Three recessed service windows and a common ledge in each rear bay.
        desk(s*5.68,-24.23,5.23)
        wickets(s*5.68,-24.23,5.10,5,2.66)
        box(H,s*5.68,-24.54,.84,5.33,.4,1.96,'Backing')
        box(W,s*5.68,-24.34,2.8,5.54,.66,.17,'Cornice')
    for x in (-8.89,0,8.89):
        panel(x,-24.76,0,1,2.91 if not x else .76,.75,2.41)
    # Opposed clock faces, circular after the non-uniform district fit.
    # Both use the existing tick marks and hands of the exterior clock.
    box(H,0,-8.25,2.255,1.33,.18,1.58,'Clock')
    box(W,0,-8.25,3.835,1.47,.245,.102)
    for s in (-1,1):
        def clock_face(k, pts):
            raw_face(k,[(s*x*.759*SZ/SX,-825+s*(9+y*.8),304+z*.759) for x,y,z in pts])
        old['face'] = clock_face
        old['clock'](0,0,0)
    old['face'] = raw_face


def lantern(x,y,z):
    # z is the free light origin, 18 cm in world space under the pendant.
    ceiling = 8.29 if abs(x) < 9 else 3.97
    base = z+.14
    n = (12,8,6)[lod]
    def shade(k,low,high,r0,r1,closed=False):
        def p(j, r, h):
            a = math.tau*j/n
            return x+r*math.cos(a)/SX, y+r*math.sin(a)/SY, base+h
        for i in range(n):
            face(k,[p(i,r0,low),p(i+1,r0,low),p(i+1,r1,high),p(i,r1,high)])
        if closed:
            face(k,[p(i,r0,low) for i in reversed(range(n))])
            face(k,[p(i,r1,high) for i in range(n)])
    shade(L,0,.097,.139,.352,True)
    shade(L,.097,.265,.352,.354)
    shade(I,.265,.34,.392,.237,True)
    box(I,x,y,base+.34,.036,.042,ceiling-base-.34)
    if lod < 2:
        shade(I,.083,.103,.371,.36)
        shade(I,.34,.418,.156,.085)
        box(I,x,y,ceiling-.072,.27,.31,.078)
        for t in (-1,1):
            box(I,x+t*.219,y,base+.092,.014,.024,.191)


def ceiling():
    # Recessed plaster fields and timber mouldings break the long spans.
    box(P,0,CENTRE,8.29,19.1,30.52,.09)
    for s in (-1,1):
        box(P,s*13.21,WING,3.97,6.86,32.12,.09)
        if lod < 2:
            for y in PIERS:
                box(W,s*13.2,y,3.76,6.8,.26,.23)
                box(H,s*13.2,y,3.73,6.8,.137,.035)
            for x in (10.45,15.92):
                box(W,s*x,WING,3.83,.21,31.92,.18)
    if lod < 2:
        for i in range(6):
            x=-9.5+3.8*i
            box(W,x,CENTRE,8.04,.33,30.52,.27)
            box(H,x,CENTRE,8.008,.158,30.52,.033)
            if not lod:
                for s in (-1,1):
                    box(D,x+s*.212,CENTRE,8.18,.114,30.52,.128)
        for y in (-24.22,-19.32,-14.42,-9.51,-4.61,.3,5.20):
            box(W,0,y,8.08,19.,.35,.233)
            box(H,0,y,8.039,19.,.125,.042)
        if not lod:
            for x in (-7.6,-3.8,0.,3.8,7.6):
                for y in (-21.77,-16.87,-11.965,-7.06,-2.155,2.75):
                    for s in (-1,1):
                        box(W,x+s*1.38,y,8.19,.128,3.48,.117)
                        box(W,x,y+s*1.68,8.19,2.65,.12,.117)
    for x,y,z in LIGHTS:
        lantern(x,y,z)


def build():
    old.update(verts=verts, faces=faces, uv=uv, slots=slots, lod=lod,
               casement=exterior_window, box=exterior_box, face=long_roof, side_windows=facade_windows)
    old['build']()
    old.update(box=raw_box,face=raw_face)
    original = len(faces)
    shell()
    arcades()
    lining()
    cover()
    ceiling()
    mesh = bpy.data.meshes.new(f'StationHall{lod}')
    mesh.from_pydata(verts,[],faces)
    for m in mats.values():
        mesh.materials.append(m)
    layer = mesh.uv_layers.new(name='Surface')
    for loop in mesh.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    for poly,slot in zip(mesh.polygons,slots):
        poly.material_index = slot
    assert not mesh.validate()
    assert min(p.area for p in mesh.polygons) > 1e-8
    assert set(slots) == set(range(len(mats))), (lod,set(slots))
    obj = bpy.data.objects.new(NAME,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    print('HALL',lod,len(mesh.loop_triangles),'triangles',original,'retained source polygons')
    return obj


report = dict(materials=paths, screen=[1.,.51,.19], scale=[SX,SY,SZ], triangles=[],
              source=hashlib.sha256(source.read_bytes()).hexdigest())
for lod in range(3):
    verts,faces,uv,slots,boxes = [],[],[],[],[]
    obj = build()
    if not lod:
        bpy.ops.file.pack_all()
        assert all(im.packed_file for im in bpy.data.images)
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'SaoBentoHall.blend'),compress=True)
        report['collision'] = boxes
        report['bounds'] = [[round(fn(p[i]*sign for p in verts),5) for i,sign in enumerate((1,-1,1))]
                            for fn in (min,max)]
    assert boxes == report['collision']
    report['triangles'].append(len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(HERE/f'{NAME}_L{lod}.fbx'),use_selection=True,
        object_types={'MESH'},use_tspace=False,bake_anim=False,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE')
    bpy.data.objects.remove(obj,do_unlink=True)
(HERE/'hall.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
