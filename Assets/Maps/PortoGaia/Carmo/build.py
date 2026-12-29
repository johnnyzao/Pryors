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
scales = dict(stone=.8, granite=1.5, plaster=3, wood=1.6, iron=1, glass=1.6, roof=2)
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


def front(y,z,w,h,d,m='granite',base=13.57):
    block(-base-d/2,y,z,d,w,h,m)


def arch(y,z,r,h,d,m):
    shape = [(y-r,z),(y+r,z)]+[(y+r*cos(pi*i/16),z+h+r*sin(pi*i/16)) for i in range(17)]
    solid([[(x,t,v) for t,v in shape] for x in (-13.59,-13.6-d)],m)
    for width,rad in [(.09,.12),(.25,.055)]:
        arc = [(y+(r+width)*cos(pi*i/16),z+h+(r+width)*sin(pi*i/16)) for i in range(17)]
        sweep([(-13.65-d,t,v) for t,v in [(y+r+width,z),*arc,(y-r-width,z)]],rad)
    front(y,z-.15,2*r+.65,.19,d+.31)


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


def curl(y,z,side,r,depth=14.05):
    sweep([( -depth,y+side*r*(1-i/27)*cos(i*.38),z+r*(1-i/27)*sin(i*.38))
           for i in range(24)],.075)


# The side bays step back to keep projecting trim inside the plot.
block(.8,0,-1,28.8,19.1,16.45,'plaster')
block(0,9.73,.78,15.2,.54,7.97,'plaster')
block(.8,0,-1,28.86,19.4,1.78,'stone')
block(0,9.79,-1,15.24,.42,1.78,'stone')
front(0,-1,19.47,16.42,.095,'stone',13.52)
for z,h,w in [(.68,.1,19.65),(8.76,.18,19.78),(9,.1,19.66),(14.78,.24,19.63),
              (15.06,.16,19.82),(15.26,.32,19.97)]:
    block(.8,0,z,29.03,w,h)
for side in [-1,1]:
    for x in (-13.03,-7.97,7.97,14.61):
        block(x,side*9.67,-1,.73,.6,16.3,'stone')
        for z in (.08,8.71,14.46):
            block(x,side*9.7,z,.95,.6,.35)
    for x in (-10.55,-5.24,0,5.24,11.31):
        for z in [10.26,2.38]:
            if side==1 and z<9 and abs(x)<8:
                continue
            block(x,side*9.57,z,1.58,.13,3.04,'glass')
            for a in [-1,1]:
                block(x+a*.89,side*9.68,z-.1,.22,.34,3.22)
            for h in [-.24,3.04]:
                block(x,side*9.72,z+h,2.25,.48,.23)
            for i in range(-2,3):
                block(x+i*.31,side*9.68,z,.042,.08,3.04,'iron')
            for h in [.66,1.51,2.37]:
                block(x,side*9.69,z+h,1.61,.07,.045,'iron')

# Gable and tiled pitches.
solid([[(x,-9.54,15.38),(x,9.54,15.38),(x,0,18.88)] for x in [-13.55,15.2]],'plaster')
for side in (-1,1):
    solid([[(x,0,18.85),(x,side*9.94,15.34),(x,side*9.94,15.62),(x,0,19.13)]
           for x in [-13.62,15.42]],'roof')
    for y in [side*3.1,side*8.95]:
        block(15.27,y,-1,.22,.71,16.5,'stone')
    for y in [side*2.35,side*6.37]:
        block(15.24,y,9.86,.13,1.7,3.3,'glass')
        for h in (9.67,13.16):
            block(15.31,y,h,.35,2.24,.2)
        for a in (-.92,0,.92):
            block(15.3,y+a,9.82,.18,.15,3.4)
        block(15.29,y,11.5,.17,1.82,.09,'iron')

# West portal, split leaves with raised and recessed joinery.
for i in range(3):
    block((-15.3+i*.55-13.55)/2,0,-.55,1.75-i*.55,6.2-i*.23,.7+i*.15,'stone')
front(0,.445,3.74,5.66,.125,'iron')
for side in [-1,1]:
    front(side*.897,.45,1.77,5.53,.174,'wood')
    for c in [.46,1.33]:
        for z,h in [(.63,.82),(1.66,1.37),(3.25,1.31),(4.8,1.01)]:
            # Sloping raised panel and a separate mitred perimeter bead.
            solid([[(-13.57-depth,side*c+i*(.37-inset),z+h/2+j*(h/2-inset))
                    for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                   for inset,depth in [(0,.17),(.024,.218),(.056,.218),(.079,.183),
                                       (.108,.183),(.157,.248)]],'wood')
    for z in [.54,1.51,3.1,4.62,5.88]:
        front(side*.895,z,1.78,.11,.253,'wood')
    for a in (.065,.9,1.735):
        front(side*a,.46,.088,5.5,.257,'wood')
    front(side*.24,1.47,.155,.38,.275,'iron')
    sweep([(-13.85,side*.24,1.79),(-13.95,side*.24,1.76),(-13.95,side*.24,1.56),
           (-13.85,side*.24,1.53)],.026,'iron')
    for offset,w,d in [(1.94,.26,.38),(2.18,.22,.32),(2.34,.12,.43)]:
        front(side*offset,.45,w,5.82,d)
for z,w,h,d in [(6.0,4.7,.28,.36),(6.28,4.98,.16,.51),(6.44,5.17,.105,.62)]:
    front(0,z,w,h,d)

# Paired giant pilasters with layered bases and capitals.
for side in [-1,1]:
    for center in (3.5,8.9):
        y = side*center
        front(y,-1,1.16,16.64,.52)
        for z,h,w,d in [(-1,1.4,1.59,.78),(.4,.55,1.45,.72),(.95,.16,1.55,.76),
                        (1.11,.17,1.34,.63),(6.53,.32,1.33,.63),(6.85,.3,1.5,.76),
                        (7.15,.22,1.82,.88),(7.55,.86,1.32,.68),(8.41,.2,1.55,.76),
                        (13.7,.52,1.32,.67),(14.22,.23,1.65,.83),(14.45,.17,1.76,.89)]:
            front(y,z,w,h,d)
        for a in (-1,1):
            front(y+a*.42,8.64,.117,4.95,.61)
            curl(y+a*.37,13.83,a,.245,14.31)
        for j in range(6):
            turn(-14.12,y,13.4-j*.42,[(0,.052),(.21,.17-j*.014),(.34,.075)],n=6)
    # Travertine-like statuary set inside dark arched reveals.
    y = side*5.87
    arch(y,2.22,.87,2.17,.12,'iron')
    front(y,1.64,1.97,.45,.44)
    figure(y,2.4,1.21,side)
    curl(y,5.86,side,.37)
    arch(y,8.91,1.03,3.24,.12,'glass')
    for i in range(-4,5):
        v=i*.218
        front(y+v,8.91,.039,3.24+sqrt(1.03**2-v*v),.197,'iron')
    for i in range(9):
        front(y,9.11+i*.409,2.04,.038,.203,'iron')
    for i in (-1,0,1):
        for j in range(4):
            sweep([(-13.8,y+i*.61+.26*cos(k*pi/4),9.38+j*.79+.37*sin(k*pi/4))
                   for k in range(9)],.033,'granite',4)
    curl(y,8.63,side,.38)
    for j in range(5):
        a=side*(4.44+j*.73)
        turn(-14.0,a,7.59,[(0,.17),(.16,.1),(.38,.17),(.54,.106),(.8,.19)])
arch(0,9.24,1.12,2.28,.165,'glass')
figure(0,9.46,1.47,1,-14.11)
for i in range(-2,3):
    a=i*.38
    front(a,9.24,.037,2.28+sqrt(1.12**2-a*a),.213,'iron')
for h in [9.71,10.48,11.25,12.02]:
    front(0,h,1.98,.035,.224,'iron')
for a in (-1,1):
    turn(-13.99,1.49*a,9.1,[(0,.28),(.25,.2),(3.03,.17),(3.36,.27)])
    curl(a*1.05,13.17,a,.49)
for z,w,h,d in [(7.36,19.8,.26,.82),(8.37,19.69,.2,.79),(14.61,19.65,.32,.78),
                (14.93,19.95,.21,.9),(15.14,19.8,.26,.98)]:
    if z<14:
        front(0,z,w,h,d)
    else:
        for side in (-1,1):
            front(side*(w/4+.86),z,w/2-1.72,h,d)
            sweep([(-13.53-d,side*y,z+rise) for y,rise in
                   [(1.74,h/2),(1.54,.46),(1.17,.77),(.53,1.04),(0,1.35)]],h*.52)
for i in range(-4,5):
    turn(-14.05,i*.64,7.6,[(0,.18),(.13,.11),(.34,.18),(.63,.09),(.79,.18)])

# Broken curvilinear pediment and cartouche.
profile=[(0,20.87),(.58,20.13),(1.25,19.65),(2.49,19.31),(3.19,19.35),
         (3.22,18.99),(3.7,18.36),(4.56,17.92),(5.72,17.78),(6.13,18.26),(7.44,18.26),
         (7.81,17.44),(8.48,16.79),(9.42,16.42)]
for side in (-1,1):
    for a,b in zip(profile,profile[1:]):
        solid([[(x,side*y,z) for x,z in [(-13.92,15.37),(-13.29,15.37),(-13.29,h),(-13.92,h)]]
               for y,h in (a,b)],'stone')
    for delta,r in [(0,.18),(-.32,.112),(-.57,.065)]:
        sweep([(-14.05,side*y,z+delta) for y,z in profile],r)
    for y,h in [(2.15,19.37),(6.77,18.24)]:
        front(side*y,h,.91,.56,.67)
        front(side*y,h+.56,1.05,.14,.76)
        figure(side*y,h+.86,1.11,side)
    for y in [2.67,6.77]:
        front(side*y,15.37,.54,2.47,.56)
    turn(-13.96,side*8.96,16.13,[(0,.41),(.45,.32),(.68,.17),(.79,.41),
         (1.23,.57),(1.56,.36),(1.64,.44),(1.8,.16),(2.32,.045)])
    curl(side*1.08,16.86,side,.65,14.21)
    curl(side*4.83,16.56,-side,.77,14.13)
    for j in range(7):
        y=side*(3.52+j*.39)
        z=17.47-.43*sin(pi*j/6)
        turn(-14.03,y,z,[(0,.046),(.17,.145),(.29,.095)],n=6)
    sweep([(-14.16,side*y,z) for y,z in [(0,19.73),(.73,19.38),(1.34,19.31),(1.56,18.8)]],.1)
for y,z,w,h in [(0,17.98,1.09,1.31),(0,14.6,1.31,.84)]:
    sweep([(-14.32,y+w*cos(i*pi/12),z+h*sin(i*pi/12)) for i in range(25)],.154)
    solid([[(x,y+w*cos(i*pi/12),z+h*sin(i*pi/12)) for i in range(24)]
           for x in [-13.88,-14.28]],'granite' if z>16 else 'glass')
    if z>16:
        front(y,z-.59,.115,1.25,.16,'granite',14.26)
        front(y,z+.14,1.0,.13,.16,'granite',14.26)
    else:
        for sign in (-1,1):
            for step in range(-4,5):
                offset=step*.19
                span=sqrt(1-offset**2)
                sweep([(-14.34, w*(offset+u*span)/sqrt(2),z+sign*h*(offset-u*span)/sqrt(2))
                       for u in (-1,1)],.032,'iron',4)
front(0,20.6,.64,.5,.68)
front(0,21.08,.196,2.92,.224,'granite',13.73)
front(0,23.12,1.96,.208,.236,'granite',13.73)

mesh=bpy.data.meshes.new('SM_Carmo')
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
    if p.material_index==list(scales).index('plaster') and p.center.x < -13.78:
        p.use_smooth=True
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
assert min(v[0] for v in verts)>=-15.31 and max(v[0] for v in verts)<=15.5
assert all(abs(v[1])<=10.00001 for v in verts)
assert not any(abs(x)<7.5 and y<=-9.999 and .84<z<8.64 for x,y,z in verts)
fbx=str(HERE/'SM_Carmo.fbx')
bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,axis_forward='-Y',axis_up='Z',
                         mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,path_mode='STRIP')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Carmo.blend'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Carmo.blend'))
assert len([i for i in bpy.data.images if i.packed_file])==21
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx,use_image_search=False)
obj=bpy.context.selected_objects[0]
assert len(obj.data.uv_layers)==1 and len(obj.data.materials)==7
print('CARMO FBX CHECK',len(obj.data.polygons),list(obj.dimensions))

