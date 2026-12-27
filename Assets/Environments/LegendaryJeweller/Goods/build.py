"""Rebuild the five self-contained game displays. Units here are centimetres.
Coordinates are viewer right, away, up. The prop kit handles UE export."""
from math import sin, cos, pi, tau, radians, atan2, sqrt
from pathlib import Path
import json
import runpy
import sys
import bpy
from mathutils import Vector, Matrix

D = Path(__file__).resolve().parent
ROOT = next(p for p in D.parents if (p/'Pryors.uproject').is_file())
KIT = ROOT/'.agents/skills/pryors-decor/scripts'
sys.dont_write_bytecode = True
sys.path.insert(0,str(KIT))
from prop_kit import Kit

X, Y, Z = Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))
V = Vector


def tilt(origin, degrees, axis='X', scale=1):
    rotation = Matrix.Rotation(radians(degrees),3,axis)
    return lambda v: V(origin)+scale*(rotation @ V(v))


def blend(v):
    return V((v.y,-v.x,v.z))


def face(points, name, uv=None, normals=None):
    if uv is None:
        uv = [(0,1),(1,1),(1,0),(0,0)][:len(points)]
    x,y,w,h = kit.regions[name]
    if normals is None:
        normals = [(points[1]-points[0]).cross(points[2]-points[0]).normalized()]*len(points)
    mesh.poly([blend(v)*.01 for v in points], [blend(n) for n in normals], [(x+u*w,y+v*h) for u,v in uv])


def belt(bottom, top, region, smooth=True, v0=1, v1=0):
    """Join sections arranged anticlockwise about the sweep axis."""
    n = len(bottom)
    def normal(section,i):
        tangent = (section[(i+1)%n]-section[i-1]).normalized()
        return tangent.cross(top[i]-bottom[i]).normalized()
    for i in range(n):
        j = (i+1)%n
        a, b = i/n,(i+1)/n
        norms = [normal(section,index) for section,index in
                 ((bottom,i),(bottom,j),(top,j),(top,i))] if smooth else None
        face([bottom[i],bottom[j],top[j],top[i]],region,[(a,v0),(b,v0),(b,v1),(a,v1)],norms)


def cap(points, name, uv, reverse=False):
    if not name:
        return
    if reverse:
        points,uv = points[::-1],uv[::-1]
    # Fan from the centre avoids thin triangles around the rim on long faces.
    mid = sum(points,V())/len(points)
    for i in range(len(points)):
        face([mid,points[i-1],points[i]],name,[(.5,.5),uv[i-1],uv[i]])


def section(n, exponent=1):
    for i in range(n):
        a = i*tau/n
        c,s = cos(a),sin(a)
        power = lambda v: abs(v)**exponent*(1 if v>=0 else -1)
        yield power(c),power(s)


def turned(transform, profile, n, wall, top=None, bottom=None, exponent=1):
    """Profile rows give elevation, radii, and optional centre displacement."""
    ring = list(section(n,exponent))
    uv = [(.5+x*.5,.5-y*.5) for x,y in ring]
    before = None
    for i, row in enumerate(profile):
        z,rx,ry,cx,cy = (*row,0,0)[:5]
        after = [transform((cx+x*rx,cy+y*ry,z)) for x,y in ring]
        if before is None:
            cap(after,bottom,uv,True)
        else:
            reg = wall if isinstance(wall,str) else wall[i-1]
            belt(before,after,reg)
        before = after
    cap(after,top,uv)


def block(transform, size, region, top=None, bottom=True):
    w,d,h = size
    corners = [(-1,-1),(1,-1),(1,1),(-1,1)]
    a,b = [[transform((x*w*.5,y*d*.5,z)) for x,y in corners] for z in [0,h]]
    belt(a,b,region,False)
    uv = [(0,1),(1,1),(1,0),(0,0)]
    face(b,top or region,uv)
    if bottom:
        face(a[::-1],region,uv[::-1])


def cord(path, radius, sides, region, closed=False):
    """Smooth wire sweep. Twisted strand normals are on the trim sheet."""
    m = len(path)
    tangent = lambda i: (path[(i+1)%m if closed else min(m-1,i+1)]-
                         path[i-1 if closed else max(0,i-1)]).normalized()
    t = tangent(0)
    axis = min((X,Y,Z),key=lambda q: abs(q.dot(t)))
    rings, normals = [],[]
    for i,p in enumerate(path):
        t = tangent(i)
        b = t.cross(axis).normalized()
        axis = b.cross(t)
        ns = [axis*c+b*s for c,s in section(sides)]
        rings.append([p+radius*normal for normal in ns])
        normals.append(ns)
    count = m if closed else m-1
    for i in range(count):
        j = (i+1)%m
        for k in range(sides):
            l = (k+1)%sides
            indices = [(i,k),(i,l),(j,l),(j,k)]
            face([rings[a][b] for a,b in indices],region,
                 [(i/count,k/sides),(i/count,(k+1)/sides),((i+1)/count,(k+1)/sides),((i+1)/count,k/sides)],
                 [normals[a][b] for a,b in indices])


def plinth(width, depth, height, lod):
    n = (20,12,8)[lod]
    w,d = width*.5,depth*.5
    contour = [(0,w-.3,d-.3),(.22,w,d),(.43,w,d),(.53,w-.1,d-.1),
               (height-.3,w-.15,d-.15),(height,w-.42,d-.42)]
    walls = ['aged','gold','aged','velvet','velvet']
    if lod:
        contour = [(0,w,d),(height,w,d)]
        walls = 'velvet'
    turned(V,contour,n,walls,'velvet','black',.34)


def pendant(transform,lod):
    sections = (28,16,12)[lod]
    sides = (5,4,3)[lod]
    def pear(i):
        a = tau*i/sections
        return (2.76*sin(a)*(1-.44*cos(a)),3.66*cos(a))
    for scale, offset, radius, surface in [(1,0,.205,'wire'),(.43,.48,.134,'gold')]:
        cord([transform((scale*x,offset+scale*y,0)) for x,y in map(pear,range(sections))],
             radius*pendant_scale,sides,surface,True)
    # Interior pierced scrolls meet the outer frame and pearl loop.
    for sign in (-1,1):
        for cx,cy,r,dir in ((1.55,-1.95,.99,-1),(2.08,.04,.79,1),(1.21,1.8,.59,1)):
            if lod==2:
                continue
            steps = (15,7,5)[lod]
            pts = []
            for j in range(steps):
                f = j/(steps-1)
                a = -pi*.5+dir*f*(tau*1.27 if not lod else tau)
                radius = r*(1-.79*f)
                pts.append(transform((sign*(cx+radius*cos(a)),cy+radius*sin(a),.018)))
            cord(pts,(.124 if not lod else .149)*pendant_scale,(4,3,3)[lod],'gold')
        cord([transform((sign*x,y,-.04)) for x,y in
              [(.06,3.54),(1.24,2.13),(2.05,1.05),(2.69,-.88),(1.53,-2.61),(.04,-3.49)]],
             .113*pendant_scale,3,'gold')
    if lod<2:
        cord([transform((0,-3.54,-.055)),transform((0,-1.04,-.055))],.104*pendant_scale,sides,'wire')
        cord([transform((0,.88,.04)),transform((0,3.69,.04))],.096*pendant_scale,sides,'gold')
    # Drop hangs on a small pin above the broad part of the central opening.
    pearl = lambda p: transform((p[0],p[2],.03-p[1]))
    turned(pearl,[(-.54,.21,.21),(-.32,.53,.53),(.17,.57,.57),(.89,.18,.18)],
           (12,8,6)[lod],'pearl','gold','pearl')
    turned(pearl,[(.8,.22,.22),(1.04,.28,.28),(1.21,.17,.17)],(8,6,4)[lod],'gold','gold')
    turned(pearl,[(3.37,.17,.24),(4.31,.53,.36),(4.56,.43,.33)],(10,6,4)[lod],
           'wire','gold','gold')


def necklace(lod):
    global pendant_scale
    plinth(19.6,19.5,1.45,lod)
    stand = tilt((0,-6.5,1.32),42)
    # Tapered block carries the rear of the tilted easel.
    block(lambda p: V((p[0],5.42+p[1],1.27+p[2]+.89*p[1])),(8.7,2.25,9.95),'velvet')
    turned(lambda p: stand((p[0],9+p[1],p[2])),
           [(-.72,8.35,8.97),(.04,8.35,8.97),(.24,8.14,8.82)],
           (20,12,8)[lod],['aged','velvet'],'velvet','velvet',.31)
    pendant_scale = 1
    pendant(lambda p: stand((p[0],5.42+p[1],.46+p[2])),lod)
    for sign in (-1,1):
        path = [stand((sign*x,y,.416)) for x,y in
                [(0,9.52),(2.7,10.46),(4.71,12.41),(5.63,14.76),(5.78,16.9)]]
        path.append(stand((sign*5.79,17.1,.05)))
        cord(path,.168,(6,4,3)[lod],'wire')


def window(lod):
    global pendant_scale
    n = (24,16,12)[lod]
    # Wide upholstered shoulder tapers to a low collar and to the foot.
    turned(V,[(0,13,9),(.32,13.4,9.4),(1.98,13.4,9.4),(2.3,12.96,9)],
           (20,12,8)[lod],['aged','linen','linen'],'linen','black',.34)
    profile = [(2.27,8.6,6.42,0,-1),(6.1,9.02,6.9,0,-1.2),(23,13.34,8.6,0,-1),
               (31,16.98,8.5,0,.05),(34.64,17.22,8.66,0,.67),(37.05,13.04,8.5,0,1.22),
               (39.14,9.27,8.03,0,1.95),(41.1,8.3,7.7,0,2.1),(45.98,8.15,7.45,0,2.17)]
    if lod:
        profile = [profile[i] for i in ([0,2,3,4,5,6,8] if lod==1 else [0,2,4,6,8])]
    turned(V,profile,n,'linen','linen',exponent=.84)
    if lod<2:
        turned(V,[(45.43,8.19,7.53,0,2.17),(45.57,8.19,7.53,0,2.17)],n,'aged')
    pendant_scale = 1.15
    pendant(tilt((0,-9.78,22.94),86,scale=pendant_scale),lod)
    for sign in (-1,1):
        path = [(0,-9.28,27.81),(3.36,-8.91,29.3),(6.87,-8.16,31.9),
                (9.17,-6.89,35.04),(9.71,-4.83,37.57),(9.58,-1.6,38.94)]
        # Carry the chain above the neck seam and continue across the back.
        for degrees in (0,15,30,45,60,75,90):
            a = radians(degrees)
            path.append((9.3*cos(a)**.84,1.98+8.22*sin(a)**.84,39.25))
        cord([V((x*sign,y,z)) for x,y,z in path],.227,(6,4,3)[lod],'wire')

def signet(lod):
    plinth(9.8,9.3,1.3,lod)
    n = (28,16,12)[lod]
    turned(V, [(1.26,3.8,3.5),(3.8,3.5,3.2),(4.32,3.07,2.77)],n,'velvet','black')
    # Tilt the shank in a velvet slot. The crown rotates with its shoulders.
    yaw = tilt((0,0,5.51),24,'Z')
    oblique = tilt((0,0,0),37)
    at = lambda p: yaw(oblique(p))
    rings = []
    for i in range(n):
        a = tau*i/n
        flare = ((cos(a)+1)*.5)**3
        r = 1.94+.49*flare
        w = .52+.92*flare
        spec = [(1.58,-w*.94),(r-.14,-w),(r,-w*.88),(r,w*.88),(r-.14,w),(1.58,w*.94)]
        if lod:
            spec = [(1.58,-w),(r,-w),(r,w),(1.58,w)]
        rings.append([at((rr*sin(a),yy,rr*cos(a))) for rr,yy in spec])
    for i in range(n):
        a,b = rings[i-1],rings[i]
        for j in range(len(a)):
            k = (j+1)%len(a)
            def ns(index,l):
                tangent = rings[(index+1)%n][l]-rings[index-1][l]
                return (rings[index][k]-rings[index][j]).cross(tangent).normalized()
            slot = (2 if not lod else 1)==j and cos(tau*i/n)>-.36
            face([a[j],a[k],b[k],b[j]],'shoulder' if slot else 'gold',
                 [(0,1),(0,0),(1,0),(1,1)],[ns(i-1,j),ns(i-1,k),ns(i,k),ns(i,j)])
    turned(at,[(1.74,1.19,1.25),(2.47,1.33,1.48),(2.61,1.21,1.35)],
           (16,12,8)[lod],'gold','gold','gold',.31)
    turned(at,[(2.605,1.06,1.21),(2.83,1.06,1.21),(2.939,.966,1.111)],
           (16,12,8)[lod],'onyx','onyx',exponent=.31)


def brilliant(centre, r, lod, seed):
    n = (12,8,6)[lod]
    def band(scale,height,phase=0):
        return [centre+r*V((scale*cos(a),scale*sin(a),height))
                for a in ((i+phase)*tau/n for i in range(n))]
    table = band(.51,.43,.5)
    crown = band(.8,.275)
    girdle = band(1,.035,.5)
    groups = [girdle,crown,table] if lod<2 else [girdle,table]
    for i in range(n):
        k = (i*3+seed)%5
        for j,(a,b) in enumerate(zip(groups,groups[1:])):
            face([a[i-1],a[i],b[i]],f'facet{(k+j)%5}')
            face([a[i-1],b[i],b[i-1]],f'facet{(k+2+j)%5}')
        face([table[i-1],table[i],centre+r*.43*Z], 'facet2' if i%2 else 'facet1')
        face([girdle[i],girdle[i-1],centre-r*.71*Z],f'facet{(k+1)%5}')


def diamonds(lod):
    n = (20,12,8)[lod]
    base = tilt((0,-1.37,0),0)
    top = tilt((0,4.25,7.44),78)
    turn = lambda f,p,m,t,b=None: turned(f,p,n,m,t,b,.31)
    if not lod:
        turn(base,[(0,5.9,4.52),(.33,6.21,4.93),(2.58,6.21,4.93),(2.84,5.96,4.69)],
             'case','linen','case')
        turn(top,[(-1.45,5.89,4.58),(-1.2,6.21,4.93),(-.15,6.21,4.93),(0,6.02,4.8)],
             'case','case','case')
    else:
        turn(base,[(0,6.21,4.93),(2.84,6.21,4.93)],'case','linen','case')
        turn(top,[(-1.45,6.21,4.93),(0,6.21,4.93)],'case','case','case')
    turn(base,[(2.83,5.76,4.45),(3.07,5.56,4.26)],'aged','black')
    turn(top,[(-.02,5.78,4.48),(.27,5.51,4.25)],'aged','linen')
    for i, (x,y,r) in enumerate([(-2.44,-1.3,1.13),(.44,.77,.94),(.85,-2.81,.68),(2.95,-1.07,.59)]):
        brilliant(V((x,y,3.19)),r,lod,i)
    button = tilt((0,-6.27,1.6),90)
    turned(button,[(0,.62,.62),(.27,.53,.53)],(12,8,6)[lod],'aged','gold')


def watch(lod):
    plinth(13,13,1.28,lod)
    n = (28,16,12)[lod]
    tab = tilt((0,0,5.91),53)
    # Pad and strap are concentric about the transverse axis. Tangency keeps the
    # underside of the leather in contact round both ends, including the buckle.
    at = lambda p: tab((p[2],p[0],p[1]))
    profile = [(-3.94,4.48,4.04),(-3.46,4.75,4.37),(3.46,4.75,4.37),(3.94,4.48,4.04)]
    turned(at,profile,n,'velvet','velvet','velvet')
    if lod<2:
        for i in (-1,1):
            turned(at,[(3.72*i-.086,4.64,4.28),(3.72*i+.086,4.64,4.28)],n,'aged')
    # Strap under the lugs.
    spans = (26,14,9)[lod]
    path = []
    for i in range(spans+1):
        a = .455+(tau-.91)*i/spans
        path.append([tab((s*w,ry*sin(a),rz*cos(a))) for ry,rz,w,s in
                     [(4.7,4.34,1.44,-1),(4.7,4.34,1.44,1),(4.99,4.58,1.44,1),(4.99,4.58,1.44,-1)]])
    for i in range(spans):
        for j in (1,2,3):
            k = (j+1)%4
            face([path[i][j],path[i+1][j],path[i+1][k],path[i][k]],
                 'strap' if j==2 else 'case',
                 [(1,i/spans),(1,(i+1)/spans),(0,(i+1)/spans),(0,i/spans)])
    if not lod:
        block(lambda p: tab(V(p)+V((0,0,-4.76))),(3.31,1.17,.23),'gold')
        block(lambda p: tab(V(p)+V((0,-.013,-4.82))),(2.96,.79,.19),'case')
    if lod<2:
        for x in (-1.6,1.6):
            for side in (-1,1):
                block(lambda p: tab((x+p[0],side*2.18+p[1],4.02+p[2]-.69*p[1]*side)),
                      (.36,1.28,.6),'gold')
    profile = [(4.21,2.75,2.75),(4.43,3.04,3.04),(5.01,3.04,3.04),
               (5.14,2.94,2.94),(5.28,2.92,2.92),(5.42,2.77,2.77),(5.42,2.64,2.64),(5.33,2.53,2.53)]
    walls = ['aged','gold','gold','aged','gold','gold','aged']
    if lod:
        profile = [(4.21,3.04,3.04),(5.28,3.04,3.04),(5.42,2.53,2.53)]
        walls = 'gold'
    turned(tab,profile,(36,20,12)[lod],walls,'dial','gold')
    turned(lambda p: tab((p[2],p[0],4.84+p[1])),
           [(2.99,.38,.38),(3.38,.49,.49),(3.54,.4,.4)],(16,8,6)[lod],'flutes','gold')


def export(name,builder):
    global kit,mesh
    folder = D/name
    folder.mkdir(exist_ok=True)
    spec = dict(id='Jeweller'+name, title=name, family='JewellerGoods', sheet='..', budget=2500,
                content='LegendaryJeweller/Goods', lod_screen=[1.,.046,.016] if name!='WindowBust' else [1.,.075,.035],
                meshes={'': dict(parts=['Display'],collision=[])})
    (folder/'prop.json').write_text(json.dumps(spec,indent=2))
    kit = Kit(str(folder/'build.py'))
    bpy.context.preferences.filepaths.save_version = 0

    def build(level):
        global mesh
        mesh = kit.mesh()
        builder(level)
        vertices = [p for points,normals,uv in mesh.faces for p in points]
        bounds = [(min(p[k] for p in vertices),max(p[k] for p in vertices)) for k in range(3)]
        # Keep the pivot and extents fixed across all three authored levels.
        extent = [hi-lo for lo,hi in bounds]
        if level==0:
            spec['size_cm'] = [round(extent[k]*100,3) for k in [1,0,2]]
            assert max(spec['size_cm'][:2]) <= (36 if name=='WindowBust' else 35)
            assert spec['size_cm'][2] < (50 if name=='WindowBust' else 29)
            (folder/'prop.json').write_text(json.dumps(spec,indent=2))
        centre = [(a+b)*.5 for a,b in bounds]
        centre[2] = bounds[2][0]
        for p in vertices:
            for k,axis in enumerate([1,0,2]):
                p[k] = (p[k]-centre[k])*spec['size_cm'][axis]/(100*extent[k])
        return {'Display': (mesh,(0,0,0))}

    kit.finish(build)
    runpy.run_path(str(KIT/'export_prop.py'),run_name='__main__')


for name, builder in [('Necklace',necklace),('Ring',signet),('Diamonds',diamonds),('Watch',watch),('WindowBust',window)]:
    export(name,builder)
