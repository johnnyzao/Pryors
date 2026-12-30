"""Blender 4.5, metres, north +Y. Export split surfaces for Geometry Script."""
import bpy, json, math, sys
from math import sin, cos, pi, tau
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parent
central = '--central' in sys.argv
variant = 'BoavistaCentral' if central else 'Boavista'
bpy.ops.wm.read_factory_settings(use_empty=True)
groups = {}


def face(mat, *pts):
    groups.setdefault(mat, []).append(pts)


def polar(r, a, z):
    return r*cos(a), r*sin(a), z


def ring(mat, profile, n=64, a=0, b=tau):
    for i in range(n):
        x, y = a+(b-a)*i/n, a+(b-a)*(i+1)/n
        for (r, z), (s, h) in zip(profile, profile[1:]):
            pts = [polar(r,x,z), polar(r,y,z), polar(s,y,h), polar(s,x,h)]
            face(mat, *dict.fromkeys(pts))


def oval(m, center, radii, rot=0, n=10, rows=6):
    def at(i,j):
        a, t = tau*i/n, pi*(j/rows-.5)
        x,y,z = radii
        if j in (0, rows):
            return (center[0],center[1],center[2]+z*sin(t))
        return (center[0]+x*cos(t)*cos(a)*cos(rot)-y*cos(t)*sin(a)*sin(rot),
                center[1]+x*cos(t)*cos(a)*sin(rot)+y*cos(t)*sin(a)*cos(rot),
                center[2]+z*sin(t))
    for i in range(n):
        for j in range(rows):
            p = [at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)]
            face(m, *(p[1:] if j==0 else p[:3] if j==rows-1 else p))


def tube(m, path, n=8):
    last = []
    for i, (*p,r) in enumerate(path):
        v = (Vector(path[min(len(path)-1,i+1)][:3])-Vector(path[max(0,i-1)][:3])).normalized()
        u = v.cross(Vector((0,1,0)) if abs(v.y)<.9 else Vector((1,0,0))).normalized()
        w = v.cross(u)
        row = [tuple(Vector(p)+r*(u*cos(tau*j/n)+w*sin(tau*j/n))) for j in range(n)]
        if last:
            for j in range(n):
                face(m,last[j-1],last[j],row[j],row[j-1])
        else:
            face(m,*reversed(row))
        last = row
    face(m,*last)


def fuse(start, density, budget):
    """Unify the overlapping wax studies before exporting a continuous cast."""
    polys=groups['patina'][start:]
    del groups['patina'][start:]
    coords=list(dict.fromkeys(v for poly in polys for v in poly))
    ids={v:j for j,v in enumerate(coords)}
    data=bpy.data.meshes.new('Casting')
    data.from_pydata(coords,[],[[ids[v] for v in poly] for poly in polys])
    data.update()
    obj=bpy.data.objects.new('Casting',data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    data.remesh_voxel_size=density
    data.use_remesh_preserve_volume=False
    bpy.ops.object.voxel_remesh()
    smooth=obj.modifiers.new('Blend','SMOOTH')
    smooth.factor=.69
    smooth.iterations=4
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    dec=obj.modifiers.new('Reduce','DECIMATE')
    dec.ratio=min(1.,budget/len(obj.data.loop_triangles))
    dec.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=dec.name)
    xyz=[tuple(v.co) for v in obj.data.vertices]
    for tri in obj.data.loop_triangles:
        face('patina',*(xyz[j] for j in tri.vertices))
    bpy.data.objects.remove(obj,do_unlink=True)


# The retained street mesh has a 90 mm kerb. Carry a table over it.
if central:
    outer,edge,island=16.8,19.5,1.48
    arms=[math.atan2(-dy,dx) for dx,dy in [(-81,5),(92,-30),(-1,75),(33.11,-65.17)]]
    segments=192
else:
    outer,edge,island=12,13.98,1.
    arms=[pi-.008,.136,-1.469]
    segments=96
ring('road',[(outer,.105),(5.65*island,.105)],segments)
for i in range(segments):
    a,b = i*tau/segments,(i+1)*tau/segments
    if all(abs(math.remainder((a+b)/2-t,tau))>(.595 if central else .53) for t in arms):
        ring('paving',[(edge,.008),(outer,.105)],1,a,b)
        ring('stone',[(outer,.105),(outer,.135),(outer-.18,.135),(outer-.18,.105)],1,a,b)
    else:
        ring('road',[(edge,.008),(outer,.105)],1,a,b)
    if central:
        ring('light',[(8.94,.114),(8.83,.114)],1,a,b)
        if i%12<5:
            ring('light',[(12.85,.114),(12.71,.114)],1,a,b)
    elif i%3==0:
        ring('light',[(6.02,.113),(5.93,.113)],1,a,b)
approach_faces={key:len(polys) for key,polys in groups.items()}
ring('paving',[(5.8,.115),(0,.115)],96)
ring('dark',[(5.84,-.09),(5.84,.105),(5.8,.115)],96)
for i in range(48):
    a=i*tau/48
    ring('stone',[(5.85,.015),(5.85,.113),(5.82,.14),(5.55,.14),(5.55,.11)],2,a+.001,a+tau/48-.001)
for i in range(4):
    a=i*pi/2
    ring('grass',[(5.53,.125),(3.48,.125)],18,a+.17,a+pi/2-.17)
    ring('stone',[(3.51,.115),(3.51,.16),(3.38,.16),(3.38,.115)],18,a+.17,a+pi/2-.17)
ring('dark',[(3.33,.12),(3.15,.12)],64)
# Tapered stone drums, recessed joints and octagonal base.
ring('stone',[(2.91,.11),(2.91,.25),(2.88,.28),(2.64,.28),(2.64,.41),(2.61,.44),
              (2.37,.44),(2.37,.57),(2.33,.61),(1.64,.61),(1.64,.76),(1.56,.84),
              (1.56,1.05),(1.48,1.15),(1.45,2.52),(1.63,2.65),(1.63,2.82),
              (1.58,2.87),(1.15,2.87)],8,pi/8,tau+pi/8)
ring('dark',[(1.18,2.81),(1.18,2.99),(1.09,3.05),(1.03,3.05)],32)
ring('stone',[(1.06,3.01),(1.06,3.18),(.93,3.25),(.9,3.48),(.82,3.53)],48)
for i in range(13):
    z=3.51+i*.56
    r=.85-i*.012
    ring('stone',[(r-.035,z),(r,z+.02),(r-.012,z+.54),(r-.047,z+.56)],48)
ring('stone',[(.67,10.76),(.79,10.8),(.8,10.94),(.98,11.07),(1.04,11.25),
              (1.04,11.36),(.92,11.38),(0,11.38)],48)
for z,r in [(3.49,.88),(10.75,.72),(11.3,1.06)]:
    ring('bronze',[(r-.04,z-.052),(r,z-.035),(r,z+.035),(r-.04,z+.05)],48)
for i in range(24):
    a=i*tau/24
    oval('patina',polar(.89,a,11.02),(.065,.092,.17),a,6,4)
# Bronze laurel on the central drum, rising from two bound stems.
for s in (-1,1):
    path=[]
    for i in range(23):
        t=i/22*pi*.92
        a=-pi/2+s*.72*sin(t)
        z=4.62-.66*cos(t)
        path.append((*polar(.86,a,z),.026))
        if i%2==0:
            oval('patina',polar(.89,a,z),(.054,.092,.13),a,6,4)
    tube('bronze',path,5)
# Cast figures in the round. The rear group reaches above the gunwales.
for i in range(8):
    a=i*pi/4
    def point(r,t,z):
        return r*cos(a)-t*sin(a),r*sin(a)+t*cos(a),z
    for n,t in enumerate((-.29,.29) if i%2==0 else (0,)):
        start=len(groups['patina'])
        k=i*2+n
        h=1.98+.105*sin(k*2.7)
        lean=.12*cos(k*1.3)
        r=1.715+.034*cos(k)
        shift=.08*sin(k*2.3)
        def part(x,y,z,rx,ry,rz):
            oval('patina',point(r+x,t+y,z),(rx,ry,rz),a,8,5)
        def limb(path,sides=7):
            tube('patina',[(*point(r+x,t+y,z),w) for x,y,z,w in path],sides)
        # Both boots meet the octagonal step. The coat opens at the front.
        for s in (-1,1):
            step=.062*s*cos(k+1)
            foot=.66
            part(.155+step,s*.161,foot,.208,.072,.062)
            part(.128+step,s*.161,.623,.211,.085,.044)
            limb([(.078+step,s*.16,foot,.068),(.038+step,s*.15,.96,.076),
                  (.125+step,s*.14,1.12,.09),(.005,s*.087,1.43,.107)])
            limb([(.035+step,s*.15,.94,.085),(.04+step,s*.15,.984,.092)],8)
        limb([(-.05,0,1.18,.228),(-.012,0,1.39,.18),(.008,0,1.53,.145),
              (lean,shift,h-.165,.185),(lean,shift,h-.075,.121)])
        for j in (-2,-1,0,1,2):
            limb([(.133-.017*abs(j),j*.081,1.18,.03),(.157-.018*abs(j),j*.055,1.38,.023),
                  (.15-.021*abs(j),j*.043,1.53,.012)],5)
        limb([(.01,0,1.48,.168),(.02,0,1.54,.166)])
        part(lean,shift,h-.14,.138,.235,.109)
        part(lean,shift,h-.035,.087,.09,.11)
        part(lean+.027,shift,h+.099,.111,.095,.147)
        part(lean+.06,shift,h+.043,.082,.084,.085)
        part(lean+.13,shift,h+.087,.034,.02,.048)
        part(lean+.133,shift,h+.026,.014,.036,.012)
        part(lean+.099,shift,h,.037,.058,.035)
        for s in (-1,1):
            part(lean+.112,shift+s*.036,h+.129,.014,.042,.016)
            part(lean+.101,shift+s*.045,h+.074,.026,.037,.027)
            part(lean+.009,shift+s*.094,h+.082,.024,.016,.036)
            part(lean-.046,shift+s*.07,h+.125,.057,.042,.093)
            raised=(s==1 and k%3==0) or (i==2 and s<0)
            elbow=(lean+.15,shift+s*.265,h+(.095 if raised else -.34),.068)
            hand=(lean+.24,shift+s*(.37 if raised else .092),h+(.31 if raised else -.27+.134*sin(k+s)),.049)
            limb([(lean,shift+s*.16,h-.14,.088),elbow,hand])
            part(*hand[:3],.066,.054,.072)
            limb([(.15,0,1.51,.018),(lean+.18,shift+s*.081,h-.18,.036),
                  (lean+.097,shift+s*.112,h-.085,.02)],5)
        if i!=2 and k%3!=1:
            limb([(lean+.002,shift,h+.166,.13),(lean-.02,shift,h+.287,.112),
                  (lean-.024,shift,h+.312,.126)],10)
            part(lean+.116,shift,h+.166,.081,.096,.018)
        else:
            part(lean-.028,shift,h+.186,.124,.117,.086)
        for j in range(4):
            part(.17+lean*j/4,shift*j/4,1.58+.064*j,.016,.016,.016)
        fuse(start,.012,1750)
        for s in (-1,1):
            step=.062*s*cos(k+1)
            limb([(.078+step,s*.161,.625,.067),(.067+step,s*.156,.776,.064),
                  (.04+step,s*.15,.967,.079)],9)
            part(lean+.098,shift+s*.041,h+.104,.018,.024,.009)
            part(lean+.108,shift+s*.04,h+.129,.014,.038,.009)
        part(lean+.129,shift,h+.031,.014,.03,.008)
        for j in range(4):
            part(.17+lean*j/4,shift*j/4,1.58+.064*j,.016,.016,.016)
        if i in (0,4,7) and n==0:
            tube('patina',[(*point(r+lean+.24,t+shift+.37,.58),.031),
                           (*point(r+lean+.24,t+shift+.37,2.88),.016)],7)
# Sinking boat on the north relief. Curved gunwales and exposed ribs.
for s in (-1,1):
    rows=[]
    for j in range(17):
        t=j/8-1
        h=.64+.28*t*t+.115*t
        row=[(1.4*t,1.77+s*w*(1-t*t),h+z) for w,z in ((0,0),(.31,.16),(.43,.45),(.45,.58))]
        if rows:
            for k in range(3):
                quad=[rows[-1][k],row[k],row[k+1],rows[-1][k+1]]
                face('patina',*(quad if s<0 else reversed(quad)))
        rows.append(row)
        if j%3==2:
            tube('bronze',[(*p,.024) for p in row],5)
    tube('bronze',[(*row[-1],.047) for row in rows],6)
for x in (-.68,.64):
    tube('patina',[(x,1.42,1.73,.038),(x+.19,2.38,.88,.046),(x+.23,2.55,.69,.096)],6)
# Opposite side, field gun with bored muzzle and two spoked wheels.
for s in (-1,1):
    x=s*.48
    points=[(x,-1.89+.44*cos(j*tau/20),1.11+.44*sin(j*tau/20),.059) for j in range(21)]
    tube('patina',points,6)
    for p in points[:-1:2]:
        tube('patina',[(x,-1.89,1.11,.032),(*p[:3],.023)],5)
    tube('patina',[(x-.13,-1.89,1.11,.103),(x+.13,-1.89,1.11,.103)])
tube('patina',[(0,-1.39,1.24,.226),(0,-1.92,1.42,.183),(0,-2.46,1.61,.14),
               (0,-2.52,1.63,.18),(0,-2.58,1.65,.18)],14)
for j in range(16):
    def rim(q,r):
        return (r*cos(q),-2.609+.32*r*sin(q),1.66+r*sin(q))
    p,q=tau*j/16,tau*(j+1)/16
    face('patina',rim(p,.18),rim(q,.18),rim(q,.112),rim(p,.112))
    face('patina',rim(p,.18),rim(q,.18),(rim(q,.18)[0],-2.5,rim(q,.18)[2]),
         (rim(p,.18)[0],-2.5,rim(p,.18)[2]))
# A spread eagle below the lion. Feather tips fall away from the crown.
oval('patina',(.28,0,11.53),(.8,.33,.23))
for s in (-1,1):
    for j in range(10):
        x=.73-j*.12
        tube('patina',[(x,0,11.53,.12),(x-.09,s*.74,11.57,.14),
                       (x-.32,s*(1.23+.23*sin(j*.36)),11.22+j*.023,.022)],6)
# Lion with a raised head, asymmetric gait, mane and curved tail.
start=len(groups['patina'])
oval('patina',(-.08,0,12.25),(1.06,.40,.48),0,16,10)
oval('patina',(-.82,0,12.26),(.5,.46,.54))
for s in (-1,1):
    k=.16*s
    tube('patina',[(-.85,s*.24,12.42,.285),(-.66+k,s*.31,12.01,.21),
                   (-1.02+k,s*.31,11.81,.12),(-.94+k,s*.31,11.5,.1)])
    tube('patina',[(.57,s*.23,12.41,.24),(.48+k,s*.3,12.04,.17),
                   (.73+k,s*.31,11.67,.105),(.89+k,s*.31,11.54,.12)])
    for x in (-.85+k,.98+k):
        oval('patina',(x,s*.31,11.47),(.21,.14,.16))
    oval('patina',(1.0,s*.27,13.18),(.105,.11,.14))
    oval('patina',(1.325,s*.205,13.03),(.052,.042,.04))
    oval('patina',(1.307,s*.203,13.103),(.143,.086,.055))
    oval('patina',(1.298,s*.188,12.875),(.169,.146,.19))
oval('patina',(.73,0,12.67),(.65,.535,.76),0,14,10)
for i in range(18):
    a=tau*i/18
    tube('patina',[(.96,.4*cos(a),12.71+.56*sin(a),.16),
                   (.55,.46*cos(a),12.66+.73*sin(a),.14),
                   (.24,.37*cos(a),12.53+.66*sin(a),.025)],6)
oval('patina',(1.09,0,12.96),(.36,.34,.39))
oval('patina',(1.4,0,12.87),(.26,.26,.154))
oval('patina',(1.605,0,12.94),(.09,.131,.08))
oval('patina',(1.37,0,12.68),(.215,.20,.083))
tube('patina',[(-1.07,0,12.42,.083),(-1.49,.02,12.22,.058),(-1.68,.04,12.35,.055),
               (-1.72,.1,12.78,.047),(-1.53,.16,13.04,.055),(-1.32,.19,13.08,.094),
               (-1.18,.19,12.96,.02)])
fuse(start,.024,3500)

def source_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    tint = {'bronze':(.26,.125,.045),'patina':(.061,.108,.088),'grass':(.115,.16,.052)}
    if name in tint:
        shader.inputs['Base Color'].default_value = (*tint[name],1)
        shader.inputs['Metallic'].default_value = 0 if name=='grass' else .74
        shader.inputs['Roughness'].default_value = .75 if name=='grass' else .61
        return mat
    family = {'dark':'stone','paving':'sidewalk','light':'white'}.get(name,name)
    folder = root.parents[2]/'Shared/Materials/Dock07'/family
    def texture(channel,x,y):
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(folder/f'{family}_{channel}.png'),check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if channel=='basecolor' else 'Non-Color'
        tex.location = (x,y)
        return tex.outputs[0]
    color = texture('basecolor',-850,320)
    if name=='dark':
        mix = tree.nodes.new('ShaderNodeMixRGB')
        mix.location=(-490,320)
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        mix.inputs[2].default_value=(.24,.23,.21,1)
        tree.links.new(color,mix.inputs[1])
        color=mix.outputs[0]
    tree.links.new(color,shader.inputs['Base Color'])
    normal = tree.nodes.new('ShaderNodeNormalMap')
    normal.location=(-470,-300)
    tree.links.new(texture('normal',-850,-300),normal.inputs['Color'])
    tree.links.new(normal.outputs[0],shader.inputs['Normal'])
    split = tree.nodes.new('ShaderNodeSeparateColor')
    split.location=(-470,0)
    tree.links.new(texture('orm',-850,0),split.inputs[0])
    tree.links.new(split.outputs[1],shader.inputs['Roughness'])
    tree.links.new(split.outputs[2],shader.inputs['Metallic'])
    return mat


export = {}
for name, polys in groups.items():
    first=approach_faces.get(name,0)
    polys[first:]=[[(x*island,y*island,z*island+.08) for x,y,z in poly] for poly in polys[first:]]
    mesh = bpy.data.meshes.new(name)
    coords = list(dict.fromkeys(v for poly in polys for v in poly))
    ids = {v:i for i,v in enumerate(coords)}
    faces = {frozenset(poly):[ids[v] for v in poly] for poly in polys}
    mesh.from_pydata(coords,[],list(faces.values()))
    assert not mesh.validate(), name
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(source_material(name))
    if name in ('patina','bronze'):
        for poly in mesh.polygons:
            poly.use_smooth=True
    uv = mesh.uv_layers.new()
    scale = dict(stone=.8,dark=.8,road=3,paving=2,grass=3).get(name,1)
    for f in mesh.polygons:
        axis=max(range(3),key=lambda j:abs(f.normal[j]))
        for k in f.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[k].vertex_index].co
            u,v=((y,z),(x,z),(x,y))[axis]
            uv.data[k].uv=(u/scale,v/scale)
    data=[]
    for tri in mesh.loop_triangles:
        for k in tri.loops:
            x,y,z=mesh.vertices[mesh.loops[k].vertex_index].co
            u,v=uv.data[k].uv
            nx,ny,nz=mesh.corner_normals[k].vector
            if Vector((nx,ny,nz)).dot(tri.normal)<.05:
                nx,ny,nz=tri.normal
            data.append([round(q,4) for q in (100*x,-100*y,100*z,u,-v,nx,-ny,nz)])
    export[name]=data
    print(name,len(data)//3)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/(variant+'.blend')),compress=True)
(root/(variant+'.json')).write_text(json.dumps(export,separators=(',',':')))
