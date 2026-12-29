"""Rebuild the reduced church exterior in Blender 4.5. Input coordinates are Unreal metres."""
from pathlib import Path
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector
import bpy
import bmesh

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2]
MAPS = ASSETS/'Environments/Pharmacy/surfaces/maps'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scales = dict(stone=.8, granite=1.5, plaster=3, wood=1.6, iron=1, glass=1.6, roof=2, azulejo=1.6)
verts, faces, ids = [], [], []


def solid(rings, mat):
    """Closed loft with matching profile counts."""
    n = len(rings[0])
    start = len(verts)
    for row in rings:
        assert len(row) == n
        verts.extend((x, -y, z) for x,y,z in row)
    faces.append(tuple(range(start+n-1, start-1, -1)))
    for row in range(len(rings)-1):
        for i in range(n):
            a, b = start+row*n+i, start+row*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(verts)-n, len(verts))))
    ids.extend([list(scales).index(mat)]*(2+n*(len(rings)-1)))


def block(x,y,z,dx,dy,dz,mat='granite'):
    solid([[(x+i*dx/2,y+j*dy/2,h) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
           for h in (z,z+dz)],mat)


def turn(x,y,z,profile,mat='granite',n=8):
    solid([[(x+r*cos(tau*i/n),y+r*sin(tau*i/n),z+h) for i in range(n)]
           for h,r in profile],mat)


def sweep(points,r,mat='granite',n=6):
    p = list(map(Vector,points))
    rings = []
    for i, v in enumerate(p):
        tangent = (p[min(i+1,len(p)-1)]-p[max(i-1,0)]).normalized()
        a = tangent.cross(Vector((1,0,0))).normalized()
        if a.length < .5:
            a = tangent.cross(Vector((0,1,0))).normalized()
        b = tangent.cross(a)
        rings.append([v+r*(a*cos(tau*k/n)+b*sin(tau*k/n)) for k in range(n)])
    solid(rings,mat)


# West front faces -X. Dimensions are independent of any city parcel.
def face(y,z,w,h,depth=.1,m='granite',x=-11):
    block(x-depth/2,y,z,depth,w,h,m)

def arc(x,y,z,r,thick,start=0,end=pi,mat='granite',count=24):
    sweep([(x,y+r*cos(a),z+r*sin(a)) for a in
           [start+(end-start)*i/count for i in range(count+1)]],thick,mat,8)

def opening(x,y,z,w,h):
    r=w/2
    shape=[(y-r,z),(y+r,z)]+[(y+r*cos(pi*i/12),z+h+r*sin(pi*i/12)) for i in range(13)]
    solid([[(u,v,t) for v,t in shape] for u in (x+.02,x-.04)],'glass')
    arc(x-.085,y,z+h,r+.08,.105)
    for sign in (-1,1):
        face(y+sign*(r+.08),z,.19,h,.19,'granite',x)
    face(y,z-.12,w+.54,.14,.27,'granite',x)

def figure(y,z,s,side,x=-14.02):
    # Faceted drapery, shoulders, bowed head, forearms and mantle folds.
    def pt(a,b,c):
        return (x+s*a,y+s*b*side,z+s*c)
    if z<3:
        # Two street-level figures. Folds follow hip shift and mantle tension.
        def carve(rows,n=12):
            solid([[pt(a+u*cos(tau*k/n),b+v*sin(tau*k/n),h) for k in range(n)]
                   for h,a,b,u,v in rows],'plaster')
        def cord(path,r):
            sweep([pt(*q) for q in path],s*r,'plaster',7)
        def bead(a,b,h,u,v,w):
            carve([(h+i*w,a,b,u*f,v*f) for i,f in
                   [(-.98,.2),(-.58,.82),(.17,.99),(.7,.71),(.98,.2)]],8)
        robe=[]
        for h,a,b,u,v in [(0,0,0,.24,.31),(.09,0,0,.24,.32),(.28,0,.025,.22,.28),
                          (.63,-.02,.04,.18,.21),(.89,0,.012,.16,.19),(1.04,0,0,.157,.18),
                          (1.21,-.019,0,.176,.22),(1.34,-.014,0,.155,.245),(1.4,0,0,.114,.13)]:
            row=[]
            for k in range(32):
                q=tau*k/32
                flare=1+(.127-.052*h)*cos(8*q+1.6*h+sin(4*h))+.045*sin(5*q+3*h)
                row.append(pt(a+u*cos(q)*flare,b+v*sin(q)*flare,h))
            robe.append(row)
        solid(robe,'plaster')
        carve([(1.35,0,0,.082,.08),(1.45,-.03,0,.073,.072),(1.55,-.06,0,.077,.08)])
        carve([(1.423,-.133,0,.038,.041),(1.447,-.119,0,.079,.065),
               (1.496,-.108,0,.101,.091),(1.55,-.092,0,.121,.106),
               (1.59,-.085,0,.116,.104),(1.617,-.08,0,.132,.113),
               (1.665,-.068,0,.115,.104),(1.71,-.054,0,.07,.07)])
        carve([(1.527,-.215,0,.019,.022),(1.543,-.219,0,.026,.021),
               (1.6,-.197,0,.013,.012)],7)
        cord([(-.198,-.032,1.492),(-.213,0,1.496),(-.198,.032,1.492)],.007)
        bead(-.035,0,1.656,.135,.133,.081)
        for sign in (-1,1):
            cord([(-.205,.014*sign,1.605),(-.202,.048*sign,1.613),(-.173,.082*sign,1.606)],.012)
            cord([(-.202,.02*sign,1.577),(-.199,.045*sign,1.572),(-.182,.07*sign,1.58)],.0075)
            cord([(-.142,sign*.044,1.699),(-.143,sign*.105,1.644),
                  (-.082,sign*.121,1.56),(-.06,sign*.132,1.47),(-.10,sign*.153,1.382)],.034)
            cord([(-.07,sign*.187,1.334),(-.14,sign*.157,1.283),(-.187,sign*.067,1.18),
                  (-.199,sign*.012,1.16)],.025)
            cord([(.01,sign*.19,1.31),(-.037,sign*.249,1.21),
                  (-.086,sign*.266,1.07),(-.138,sign*.223,1.036)],.102)
            wrist=1.154+sign*.063
            cord([(-.139,sign*.232,1.049),(-.21,sign*.171,1.09),
                  (-.243,sign*.079,wrist)],.066)
            bead(-.259,sign*.043,wrist+.017,.044,.055,.064)
            for k in range(3):
                cord([(-.082,sign*(.263-k*.017),1.065),(-.148,sign*(.195-k*.04),.91-k*.047),
                      (-.198,sign*(.075-k*.03),.875-k*.052),(-.159,-sign*.135,.97-k*.055)],.019)
        turn(x,y,z-.15,[(0,.39*s),(.09,.39*s),(.16,.33*s)])
        return
    def loft(rows):
        solid([[pt(a+u*cos(tau*k/9),b+v*sin(tau*k/9),h) for k in range(9)]
               for h,a,b,u,v in rows],'plaster')
    loft([(0,0,0,.24,.31),(.26,0,.025,.22,.26),(.72,.02,-.04,.18,.22),
          (1.03,0,0,.17,.19),(1.32,-.03,.02,.17,.29),(1.44,.0,0,.11,.14)])
    loft([(1.39,-.06,0,.08,.08),(1.5,-.11,.02,.135,.12),(1.66,-.08,.02,.15,.14),
          (1.75,-.065,.01,.085,.08)])
    for a in [-1,1]:
        sweep([pt(0,.22*a,1.31),pt(-.12,.32*a,1.04),pt(-.29,.08*a,1.13+.14*a)],.085*s,'plaster')
        sweep([pt(-.13,.16*a,1.23),pt(-.18,.06*a,.75),pt(-.195,.17*a,.08)],.042*s,'plaster',5)
    turn(x,y,z-.15,[(0,.39*s),(.09,.39*s),(.16,.33*s)])


def crest(x,y,z,s=1):
    turn(x,y,z,[(a*s,b*s) for a,b in [(0,.26),(.17,.26),(.24,.17),(.4,.13),
            (.55,.22),(.72,.19),(.84,.09),(1.6,.02)]],n=8)

def roof(x,y,z,l,w,rise):
    solid([[(a,y-w/2,z),(a,y+w/2,z),(a,y,z+rise)] for a in (x-l/2,x+l/2)],'roof')
    sweep([(x-l/2,y,z+rise),(x+l/2,y,z+rise)],.105,'roof')

block(1,0,-.55,22,12.6,13.65,'stone')
roof(1,0,13.1,22.3,13.1,2.1)
block(-10.48,0,-.5,1.04,9.3,14.4,'stone')
# Twin belfries with tiered square drums and eight ribs on each dome.
for side in (-1,1):
    y=side*6.66
    block(-8.66,y,-.55,5.08,4.92,16.75,'stone')
    for z,h,d in [(-.1,.94,.18),(.84,.18,.26),(7.7,.16,.13),(13.85,.19,.15),
                  (15.67,.24,.14),(15.91,.29,.26),(18.94,.18,.15),(19.12,.28,.32)]:
        block(-8.66,y,z,5.08+2*d,4.92+2*d,h)
    for j in (-1,1):
        face(y+j*2.15,.94,.45,14.7,.21,'granite',-11.19)
        for z in (3.3,9.5,12.6):
            face(y+j*.85,z,.18,1.01,.04,'glass',-11.2)
    for i in range(6):
        face(y+(i-2.5)*.81,14.04,.45,.63,.23,'granite',-11.2)
    # Open bell chamber, visible through the sides.
    for u in (-1,1):
        for v in (-1,1):
            block(-8.66+u*1.94,y+v*1.86,16.2,1.18,1.15,2.76)
            crest(-8.66+u*2.25,y+v*2.16,19.4,1.25)
    for v in (-1,1):
        block(-8.66,y+v*1.86,18.42,3,1.14,.52)
        block(-8.66+v*1.94,y,18.42,1.16,3,.52)
        for i in range(12):
            a,b=pi*i/12,pi*(i+1)/12
            outline=[(1.26*cos(t),17.42+1.26*sin(t)) for t in (a,b)]
            outline += [(u,18.86) for u,h in reversed(outline)]
            solid([[(-8.66+v*d,y+u,h) for u,h in outline] for d in (1.36,2.52)],'granite')
            solid([[(-8.66+u,y+v*d,h) for u,h in outline] for d in (1.36,2.43)],'granite')
        sweep([(-8.66+1.26*cos(i*pi/20),y+v*2.43,17.42+1.26*sin(i*pi/20)) for i in range(21)],.165)
        arc(-8.66+v*2.51,y,17.42,1.26,.17)
    turn(-8.66,y,16.7,[(0,.8),(.1,.8),(.25,.62),(.7,.47),(.95,.42),(1.11,.22),(1.21,.12)],'iron',16)
    block(-8.66,y,17.9,.18,.18,1.14,'iron')
    profile=[(0,2.31),(.28,2.31),(.4,2.11),(.8,2.02),(1.23,1.82),
             (1.66,1.48),(2.05,.91),(2.3,.46),(2.46,.31),(2.61,.39)]
    turn(-8.66,y,19.4,profile,'granite',24)
    for i in range(8):
        a=i*pi/4
        sweep([(-8.66+r*cos(a),y+r*sin(a),19.4+h) for h,r in profile],.061)
    crest(-8.66,y,22.01,1.16)
    # Aisles and clerestory.
    block(2.94,side*7.16,-.45,17.88,2.16,8.35,'stone')
    for i in range(5):
        x=-5.4+i*3.6
        block(x,side*8.34,0,.62,.7,8.24)
        block(x,side*8.34,8.24,.77,.84,.21)
        block(x,side*6.35,8.15,.58,.54,4.95)
        block(x+1.7,side*6.32,9.5,.76,.1,2.6,'glass')
        for q in (-1,1):
            block(x+1.7+q*.44,side*6.38,9.47,.15,.22,2.72)
        block(x+1.7,side*6.38,12.12,1.08,.24,.14)
        block(x+1.7,side*6.39,9.47,.045,.04,2.7,'iron')
        block(x+1.7,side*6.42,9.37,1.08,.31,.14)
    block(2.96,side*7.2,7.88,17.96,2.36,.2,'roof')

# Crenellated screen and deep archivolt around the rose.
for i in range(10):
    face((i-4.5)*.91,13.9,.54,.69,.58,'stone',-10.54)
face(0,13.67,9.1,.23,.22)
for s in (-1,1):
    face(s*4.02,0,.48,9.24,.42)
    crest(-11.25,s*3.96,14.05)
for r,d in [(3.84,.12),(4.03,.15),(4.22,.075)]:
    arc(-11.28,0,9.24,r,d,count=40)
face(0,14.13,.19,1.84,.24,'granite',-10.84)
face(0,15.28,1.12,.18,.24,'granite',-10.84)
z=10.22
solid([[(x,2.01*cos(i*tau/48),z+2.01*sin(i*tau/48)) for i in range(48)]
       for x in (-10.98,-11.05)],'glass')
for r,d in [(2.22,.105),(2.05,.12),(1.83,.07),(.49,.08),(.3,.045)]:
    arc(-11.15,0,z,r,d,0,tau,count=48)
for i in range(12):
    a=i*tau/12
    sweep([(-11.15,r*cos(a),z+r*sin(a)) for r in (.46,1.85)],.064)
    b=a+pi/12
    arc(-11.15,1.44*cos(b),z+1.44*sin(b),.365,.044,0,tau,count=16)
# Portal, carved jambs and studded oak leaves.
for i in range(5):
    face(0,0,7-i*.34,.16*(i+1),2.76-i*.34,'granite')
face(0,.8,3.06,4.28,.07,'iron')
for s in (-1,1):
    face(s*.76,.81,1.48,4.2,.115,'wood')
    for j in range(3):
        y=s*(.25+j*.5)
        for k in range(4):
            face(y,1.03+k*.98,.411,.79,.146,'wood')
            for v in (-1,1):
                face(y+v*.154,1.11+k*.98,.044,.045,.18,'iron')
    arc(-11.21,s*.23,2.34,.116,.024,0,tau,'iron',16)
    for j in range(2):
        y=s*(1.79+.61*j)
        face(y,.79,.62,.83,.68)
        turn(-11.43,y,1.62,[(0,.32),(.14,.32),(.24,.23),(.38,.25),(3.16,.19),
                            (3.24,.26),(3.39,.24),(3.51,.34),(3.65,.34)],n=12)
        face(y,5.23,.74,.24,.81)
    sweep([(-11.48,s*2.94,5.86),(-11.48,s*1.02,6.58),(-11.48,s*.78,6.54)],.15)
    sweep([(-11.54,s*(1.47+.48*(1-i/24)*cos(.34*i)),6.07+.45*(1-i/24)*sin(.34*i)) for i in range(24)],.086)
    crest(-11.43,s*2.57,5.87,.82)
for h,w,d in [(5.07,5.24,.39),(5.43,5.66,.74),(5.64,6.03,.89)]:
    face(0,h,w,.22,d)
opening(-11.04,0,5.88,.96,.78)
figure(0,5.98,.65,1,-11.28)
# Lateral gallery, with genuine open bays and a stepped approach.
for i in range(4):
    block(1,-9.41,0,12.6-i*.2,3.46-i*.49,.16*(i+1))
for i in range(4):
    x=-4.82+i*3.88
    block(x,-9.82,.64,.85,.85,.73)
    turn(x,-9.82,1.37,[(0,.39),(.19,.39),(.32,.31),(2.4,.27),(2.51,.35),(2.74,.4)])
    block(x,-9.82,4.11,.87,.87,.28)
    block(x,-9.82,6.28,.49,.5,.75)
    crest(x,-9.82,7.03,.85)
    if i<3:
        for y in (-10.09,-9.61):
            sweep([(x+1.94+1.92*cos(j*pi/24),y,4.29+1.54*sin(j*pi/24)) for j in range(25)],.245)
        for j in range(1,10):
            turn(x+j*.388,-9.82,6.22,[(0,.107),(.21,.068),(.4,.114),(.65,.07)],n=6)
block(1,-9.22,5.98,12.55,2.34,.33)
block(1,-9.82,6.84,12.62,.39,.16)
for i in range(3):
    x=1+i*3.88-3.88
    block(x,-8.28,1.18,2.86,.13,3.65,'azulejo')
    for z in (1.14,4.81):
        block(x,-8.35,z,3.02,.16,.12)
    for s in (-1,1):
        block(x+s*1.46,-8.35,1.24,.11,.16,3.62)
# Low return rails flank the gallery steps.
for sign in (-1,1):
    for j in range(8):
        x=1+sign*(2.15+j*.51)
        turn(x,-10.78,.27,[(0,.13),(.13,.135),(.4,.075),(.56,.13),(.7,.08),(.81,.125)])
    block(1+sign*3.96,-10.78,1.06,4.12,.28,.14)
    for dx in (1.97,5.89):
        x=1+sign*dx
        block(x,-10.78,.16,.41,.42,1.13)
        turn(x,-10.78,1.29,[(0,.23),(.08,.22),(.19,.12),(.39,.24),(.53,.19),(.62,.24),(.68,.1),(.85,.03)])
# Rear glazing and dressed stone surrounds.
for y in (-3.4,0,3.4):
    block(12.02,y,5.1,.09,1.27,5.64,'glass')
    for s in (-1,1):
        block(12.1,y+s*.72,5,.24,.18,5.92)
    for h in (4.9,10.88):
        block(12.1,y,h,.31,1.81,.17)

mesh=bpy.data.meshes.new('SM_Cathedral')
# Short front south, gallery east. Keep a margin on both long boundaries.
verts=[(.94*x,-.94*y+.80,.94*z) for x,y,z in verts]
assert all(abs(x)<16.5 and abs(y)<9.93 for x,y,z in verts)
print("Bounds",[(min(a),max(a)) for a in zip(*verts)])
mesh.from_pydata(verts,[],faces)
assert not mesh.validate()
obj=bpy.data.objects.new(mesh.name,mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
for key in scales:
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    for i,suffix in enumerate(['basecolor','normal','orm']):
        folder=ASSETS/'Shared/Materials/Dock07/stone' if key=='stone' else MAPS
        tex=nodes.new('ShaderNodeTexImage')
        tex.location=(-830,300-380*i)
        tex.image=bpy.data.images.load(str(folder/f'{key}_{suffix}.png'))
        if i:
            tex.image.colorspace_settings.name='Non-Color'
        if not i:
            if key=='glass':
                tint=nodes.new('ShaderNodeMixRGB')
                tint.blend_type='MULTIPLY'
                tint.inputs[0].default_value=1
                tint.inputs[2].default_value=(.044,.045,.047,1)
                link(tex.outputs[0],tint.inputs[1])
                link(tint.outputs[0],shader.inputs['Base Color'])
            else:
                link(tex.outputs[0],shader.inputs['Base Color'])
        elif i==1:
            normal=nodes.new('ShaderNodeNormalMap')
            normal.location=(-470,-50)
            link(tex.outputs[0],normal.inputs['Color'])
            link(normal.outputs[0],shader.inputs['Normal'])
        else:
            split=nodes.new('ShaderNodeSeparateColor')
            split.location=(-480,-390)
            link(tex.outputs[0],split.inputs[0])
            link(split.outputs[1],shader.inputs['Roughness'])
            link(split.outputs[2],shader.inputs['Metallic'])
    mesh.materials.append(mat)
for p,idx in zip(mesh.polygons,ids):
    p.material_index=idx
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for e in bm.edges)
bm.to_mesh(mesh)
bm.free()
mesh.update()
uv=mesh.uv_layers.new(name='Metric')
for p in mesh.polygons:
    assert p.area>1e-7
    n=p.normal
    t=Vector((0,0,1)).cross(n).normalized() if abs(n.z)<.86 else Vector((1,0,0))
    b=n.cross(t).normalized()
    t=b.cross(n)
    s=list(scales.values())[p.material_index]
    for j in p.loop_indices:
        v=mesh.vertices[mesh.loops[j].vertex_index].co
        u0,v0=v.dot(t)/s,v.dot(b)/s
        if p.material_index==list(scales).index('wood'):
            if max(mesh.vertices[k].co.z for k in p.vertices)-min(mesh.vertices[k].co.z for k in p.vertices)>.14:
                u0,v0=v0,-u0*1.7
        uv.data[j].uv=(u0,v0)
fbx=str(HERE/'SM_Cathedral.fbx')
bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,axis_forward='-Y',axis_up='Z',
                         mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,path_mode='STRIP')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Cathedral.blend'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Cathedral.blend'))
assert len([i for i in bpy.data.images if i.packed_file])==24
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx,use_image_search=False)
obj=bpy.context.selected_objects[0]
assert len(obj.data.uv_layers)==1 and len(obj.data.materials)==8
print('CATHEDRAL FBX CHECK',len(obj.data.polygons),list(obj.dimensions))


