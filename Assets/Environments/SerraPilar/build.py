"""Blender 4.5. Monastery made in Unreal's local centimetres, +Y into the room."""
from pathlib import Path
import math
import random
import sys
import json

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STEEL = ROOT / 'Assets/Environments/Shared/SteelProps'
REGIONS = json.loads((STEEL / 'regions.json').read_text())
DOCK = ROOT / 'Assets/Shared/Materials/Dock07'

TOWN = ROOT/'Assets/Environments/Shared/Town'
TABLE = {'SteelProps': STEEL/'T_SteelProps', 'Granite': DOCK/'stone/stone',
         'Plaster': TOWN/'T_Town_Plaster', 'Clay': TOWN/'T_Town_RoofTile',
         'Limestone': TOWN/'T_Town_Plaster'}
SPAN = {'Plaster':300,'Clay':200,'Granite':80,'Limestone':300}
MATERIALS = list(TABLE)
NAME = 'SM_SerraPilar'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
group.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')


def material(key):
    m = bpy.data.materials.new('SP_' + key)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    def texture(tag, y):
        file = str(TABLE[key]) + '_' + (tag if key != 'Granite' else tag.lower()) + '.png'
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

    if key in ('Plaster','Clay','Limestone'):
        tint=t.nodes.new('ShaderNodeMixRGB')
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1
        tint.inputs[2].default_value=(1.29,1.15,.99,1) if key=='Plaster' else (.78,.22,.11,1)
        t.links.new(b.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
        t.links.new(tint.outputs[0],b.inputs['Base Color'])
        n.inputs['Color'].links[0].from_node.image.colorspace_settings.name='Non-Color'
        inv=t.nodes.new('ShaderNodeVectorMath')
        inv.operation='MULTIPLY_ADD'
        inv.inputs[1].default_value=(1,-1,1)
        inv.inputs[2].default_value=(0,1,0)
        t.links.new(n.inputs['Color'].links[0].from_socket,inv.inputs[0])
        t.links.new(inv.outputs[0],n.inputs['Color'])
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


from math import cos,sin,pi,tau
G,L,P,C='Granite','Limestone','Plaster','Clay'
mats={k:material(k) for k in TABLE}
report=[]
def course(k,x,y,r,z,t,h,n,closed=False):
    for i in range(n):
        a,b=i*tau/n,(i+1)*tau/n
        def v(rad,angle,height):return (x+rad*cos(angle),y+rad*sin(angle),height)
        q=[v(r,a,z),v(r,b,z),v(t,b,h),v(t,a,h)]
        tex=None
        if k==C:
            tex=[(u*24/n,w/200) for u,w in [(i,z),(i+1,z),(i+1,h),(i,h)]]
        poly(k,q,outward=(0,0,1) if k==C else None,uv=tex)
        if closed:
            poly(k,[(x,y,h),q[3],q[2]])
            poly(k,[(x,y,z),q[1],q[0]])

def turn(start,x,y,a):
    for i in range(start,len(faces)):
        key,p,uv=faces[i]
        faces[i]=key,[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z) for u,v,z in p],uv

def window(x,y,z,w,h,ang=0):
    i=len(faces)
    box('dark',-w/2,-5,z,w/2,1,z+h,'f')
    if lod<2:
        for s in (-1,1):
            box(G,s*w/2-7,-11,z-4,s*w/2+7,2,z+h+5)
            box(G,-w/2-14,-17,z+h*(s+1)/2-6,w/2+14,2,z+h*(s+1)/2+7)
        if not lod:
            box('p_char',-2,-8,z,2,-5,z+h)
            for s in (.33,.67):box('p_char',-w/2,-8,z+h*s-2,w/2,-5,z+h*s+2)
    turn(i,x,y,ang)

def arch(k,x,y,z,r,d,depth,n=16):
    for i in range(n):
        a,b=pi*i/n,pi*(i+1)/n
        q=[(x+radius*cos(angle),y,z+radius*sin(angle)) for radius,angle in [(r,a),(r+d,a),(r+d,b),(r,b)]]
        poly(k,q)
        if lod<2:
            for j in (1,3):
                p,t=q[j],q[(j+1)%4]
                poly(k,[t,p,(p[0],y+depth,p[2]),(t[0],y+depth,t[2])])

def roof(x,y,w,d,h,rise):
    a,b=w/2,d/2
    pts=[(x+u,y+v,h) for u,v in [(-a,-b),(a,-b),(a,b),(-a,b)]]
    e=max(a-b,0);f=max(b-a,0)
    for i in range(4):
        p,q=pts[i],pts[(i+1)%4]
        def top(p):return (x+math.copysign(e,p[0]-x),y+math.copysign(f,p[1]-y),h+rise)
        u,v=top(q),top(p)
        edge=Vector(q)-Vector(p)
        corners=[p,q,u]+([v] if u!=v else [])
        poly(C,corners,uv=[(Vector(k).dot(edge.normalized())/200,(k[2]-h)*2.1/200) for k in corners])
        if lod<2:line(C,p,v,7,steps=6)

def main():
    # Granite coping around the cliff edge. Leave the entire approach open.
    for z,h,r in [(-6,82,16),(82,95,21)]:
        box(G,-2050-r,1318-r,z,2050+r,1318+r,h)
        for side in (-2050,2050):
            box(G,side-r,-1030,z,side+r,1318-r,h)
    n=(64,40,24)[lod]
    x,y=-800,-40
    for k,r,z,t,h in [(P,835,-14,835,1180),(G,852,-15,852,100),(G,855,705,855,735),
                      (G,874,1115,874,1150),(L,860,1150,860,1180),(G,883,1180,883,1203)]:
        course(k,x,y,r,z,t,h,n,True)
    for i in range(16):
        a=tau*i/16
        if i not in (0,1,15):
            window(x+835*sin(a),y-835*cos(a),811,98,220,a)
            if lod<2:
                p=len(faces)
                box(G,-23,-853,97,23,-828,1118)
                turn(p,x,y,a+pi/16)
    # Ring walk, piers, coping and the shallow tiled cupola.
    for i in range((96,48,16)[lod]):
        a=tau*i/(96,48,16)[lod]
        u,v=x+840*cos(a),y+840*sin(a)
        r=16 if i%((6,3,1)[lod])==0 else 6
        line(G,(u,v,1200),(u,v,1280),r,steps=6,caps=False)
    for a,b in [(1203,1215),(1273,1288)]:
        course(G,x,y,856,a,856,b,n)
        course(G,x,y,856,b,820,b,n)
    for i in range((10,6,4)[lod]):
        step=1.42/(10,6,4)[lod]
        a,b=i*step,(i+1)*step
        course(C,x,y,790*cos(a),1201+582*sin(a),790*cos(b),1201+582*sin(b),n)
    for k,z,h,r,t in [(G,1760,1800,157,157),(L,1800,1900,109,109),(G,1895,1916,133,133),(G,1916,1970,116,32)]:
        course(k,x,y,r,z,t,h,12,True)
    for i in range(8):
        a=tau*i/8
        window(x+109*sin(a),y-109*cos(a),1820,32,55,a)
    line('black',(x,y,1965),(x,y,2070),5)
    line('black',(x-31,y,2038),(x+31,y,2038),5)
    # Projecting westwork with a raised three-bay order and pediment.
    box(L,-1330,-1000,-8,-270,-670,1130)
    for z,h,d in [(0,67,30),(490,523,40),(546,562,26),(1060,1090,29),(1110,1148,53)]:
        box(G,-1350,-1000-d,z,-250,-995,z+h-z)
    for dx in (-469,-223,223,469):
        for z,h in [(59,494),(557,1063)]:
            box(G,x+dx-28,-1039,z,x+dx+28,-993,h)
            if lod<2:
                for q in (z,h-24):box(L,x+dx-39,-1047,q,x+dx+39,-1011,q+24)
    poly(L,[(-1350,-1005,1146),(-250,-1005,1146),(x,-1005,1350)])
    poly(L,[(-250,-965,1146),(-1350,-965,1146),(x,-965,1350)])
    for s in (-1,1):
        poly(G,[(x+s*550,-1005,1146),(x+s*550,-965,1146),(x,-965,1350),(x,-1005,1350)],(s,0,1))
        line(G,(x+s*557,-1023,1145),(x,-1023,1355),23,steps=8)
        window(x+s*346,-1001,670,96,235)
        window(x+s*346,-1001,181,85,155)
        if lod<2:
            line(G,(x+s*491,-1007,1170),(x+s*491,-1007,1290),30,4)
    window(x,-1002,647,195,308)
    arch(G,x,-1044,955,98,24,44)
    box('walnut',x-133,-1051,0,x+133,-999,364)
    for s in (-1,1):
        box(G,x+s*158-26,-1066,0,x+s*158+26,-1027,372)
        if lod<2:
            for j in range(4):
                z=14+84*j
                box('b_walnut',x+s*65-58,-1056,z,x+s*65+58,-1051,z+75)
                box('walnut',x+s*65-49,-1060,z+8,x+s*65+49,-1056,z+67)
            box('brass',x+s*12-3,-1069,120,x+s*12+3,-1061,152)
    box(G,x-195,-1070,365,x+195,-1020,394)
    for s in (-1,1):line(G,(x+s*196,-1054,396),(x,-1054,470),13)
    # Cloister quadrangle with a circular uncovered court and a tiled ambulatory.
    for X,Y,W,D,H in [(910,-804,1960,430,672),(910,816,1960,430,710),
                      (1667,6,446,1190,675),(102,6,345,1190,666)]:
        box(P,X-W/2,Y-D/2,-12,X+W/2,Y+D/2,H)
        for z,t in [(0,76),(H-28,H+4)]:
            box(G,X-W/2-9,Y-D/2-9,z,X+W/2+9,Y+D/2+9,t)
        roof(X,Y,W+42,D+42,H+4,128)
    for i in range(10):
        for z in (125,411):window(61+i*187,-1019,z,79,158)
    for i in range(12):
        for z in (125,411):window(1890,-911+i*165,z,72,152,pi/2)
    for i in range(10):
        for z in (125,411):window(61+i*187,1031,z,79,158,pi)
    for i in range(24):
        a=tau*i/24
        u,v=860+474*cos(a),474*sin(a)
        line(G,(u,v,0),(u,v,338),15,13,steps=8)
        if lod<2:
            line(L,(u,v,308),(u,v,343),23,23,steps=8)
            start=len(faces)
            arch(G,0,0,332,51,13,21,8)
            turn(start,860+466*cos(a+pi/24),466*sin(a+pi/24),a-pi/2+pi/24)
    course(G,860,0,465,388,465,429,48)
    course(C,860,0,450,425,665,537,48)
    course(G,860,0,665,-5,665,537,48)
    course(G,860,0,455,0,0.1,0,48)
    # Square bell tower with open arched lights and a stepped stone cap.
    X,Y=110,-590
    box(P,X-205,Y-205,-12,X+205,Y+205,1287)
    for z,r,h in [(671,217,27),(1040,223,33),(1275,225,47),(1558,229,37)]:
        box(G,X-r,Y-r,z,X+r,Y+r,z+h)
    for a in range(4):
        j=len(faces)
        for s in (-1,1):
            box(G,s*161-47,-206,1314,s*161+47,-112,1560)
            box(G,s*186-19,-211,694,s*186+19,-198,1276)
        arch(G,0,-203,1441,96,26,81,12)
        box(G,-142,-201,1536,142,-115,1561)
        turn(j,X,Y,a*pi/2)
    line('brass',(X,Y,1370),(X,Y,1480),65,28,steps=12)
    course(G,X,Y,195,1592,148,1651,12,True)
    course(G,X,Y,148,1651,38,1788,12,True)
    line(G,(X,Y,1788),(X,Y,1837),17,7)

for lod in range(3):
    faces=[]
    rng=random.Random(82)
    main()
    obj,slots=batch(NAME,(0,0,0),True)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    assert not obj.data.validate()
    bpy.ops.export_scene.fbx(filepath=str(HERE/f'{NAME}_L{lod}.fbx'),use_selection=True,
        object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,bake_anim=False,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
    report.append(sum(len(p.vertices)-2 for p in obj.data.polygons))
    obj.name=NAME+f'_LOD{lod}'
    obj.hide_set(lod!=0)
    obj.hide_render=lod!=0
print(report)
(HERE/'report.json').write_text(json.dumps(report))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'SerraPilar.blend'),compress=True)

