"""Blender 4.5, metres, axes preserved by the direct triangle export."""
import gzip
import json
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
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
tex = grass.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = bpy.data.images.load(str(ROOT/'Assets/Environments/Pipas/Textures/ground_grass.png'))
grass.node_tree.links.new(tex.outputs[0],grass.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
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

def box(k,x,y,z,X,Y,Z,block=False):
    if block:
        solid(x,y,z,X,Y,Z)
    for i,(l,h) in enumerate(((x,X),(y,Y),(z,Z))):
        for v,sg in ((l,-1),(h,1)):
            a,b = (i+1)%3,(i+2)%3
            q = []
            for u,w in [(0,0),(1,0),(1,1),(0,1)]:
                p = [0]*3
                p[i],p[a],p[b] = v, ((x,y,z),(X,Y,Z))[u][a], ((x,y,z),(X,Y,Z))[w][b]
                q.append(p)
            face(k,q,[sg if j==i else 0 for j in range(3)])

from math import sin,cos,pi
B,W='navy','ivory'
def beam(k,a,b,r):
    a,b=Vector(a),Vector(b)
    v=(b-a).normalized()
    u=v.orthogonal().normalized()*r
    w=v.cross(u)
    corners=[u+w,w-u,-u-w,u-w]
    for i,c in enumerate(corners):
        d=corners[i-1]
        face(k,[a+c,b+c,b+d,a+d],c+d)
    for p,s in [(a,-1),(b,1)]:
        face(k,[p+c for c in corners],v*s)

def shell():
    n=[96,64,32][lod]
    for i in range(n):
        a,b=i*2*pi/n,(i+1)*2*pi/n
        m=(a+b)/2
        v=(cos(m),sin(m),0)
        def p(t,x,y,z):
            u,w=x*cos(t),y*sin(t)
            if x==13 and u<0 and abs(w)<=5.0:
                u=max(u,-11.66 if abs(w)<2.6 else -12.56)
            return (u,w,z)
        def band(k,x,y,z,X,Y,Z,out=(0,0,1)):
            face(k,[p(a,x,y,z),p(b,x,y,z),p(b,X,Y,Z),p(a,X,Y,Z)],out)
        band(S,13,24,-2,13,24,0,v)
        band(S,13,24,0,10,20,0)
        if cos(m)>0 or abs(sin(m))>.24: band(D,12.55,23.55,.006,12.43,23.43,.006)
        band(C,10,20,-.12,10,20,2.7,v)
        band(G,10.02,20.02,.16,10.02,20.02,2.54,v)
        band(B,10.09,20.09,2.54,10.09,20.09,2.84,v)
        band(C,10.25,20.25,2.84,10.25,20.25,3.04,v)
        band(C,10.25,20.25,3.04,9.7,19.7,3.04)
        band(C,10.25,20.25,2.84,10,20,2.84,(0,0,-1))
        if lod<2:
            beam(F,p(a,10.07,20.07,.04),p(a,10.07,20.07,2.56),.052)
            band(F,10.06,20.06,2.12,10.06,20.06,2.19,v)
            if not lod:
                band(F,10.06,20.06,.14,10.06,20.06,.24,v)
                if i%2==0:
                    beam(F,p(a,10.13,20.13,.85),p(a,10.13,20.13,1.42),.023)
        side=abs(cos(m))>.49
        rows=[9,6,3][lod] if side else [3,2,1][lod]
        top=3.04+(3.45*cos(m)**2 if side else .68)
        for j in range(rows):
            t=j/rows
            x,y,z=6.9+2.8*t,15+4.7*t,3.04+(top-3.04)*t
            Z=z+(top-3.04)/rows
            mat=C if i%[12,8,4][lod]==0 else B
            band(mat,x,y,z,x,y,Z,(-v[0],-v[1],0))
            band(mat,x,y,Z,x+2.8/rows,y+4.7/rows,Z)
        band(C,9.7,19.7,3.04,9.7,19.7,top,v)
        if side:
            band(G,9.73,19.73,3.33,9.73,19.73,top-.12,v)
            if lod<2:beam(W,p(a,9.8,19.8,3.04),p(a,9.8,19.8,top),.065)
        face(k='Grass',points=[(0,0,3.01),p(a,6.9,15,3.01),p(b,6.9,15,3.01)],outward=(0,0,1))
        def roof(t,f=0,h=0):
            return p(t,12.18-5.8*f,22.94-9.2*f,5.55+4.27*cos(t)**2+.56*f+h)
        for k,f,g,h,out in [(W,0,1,0,(0,0,1)),(F,0,1,-.15,(0,0,-1))]:
            face(k,[roof(a,f,h),roof(b,f,h),roof(b,g,h),roof(a,g,h)],out)
        for f,s in [(0,1),(1,-1)]:
            face(W,[roof(a,f),roof(b,f),roof(b,f,-.15),roof(a,f,-.15)],(s*v[0],s*v[1],0))
        if i%[6,4,2][lod]==0:
            beam(C,p(a,10.56,20.56,0),roof(a,.09,-.15),.145)
            beam(F,p(a,10.56,20.56,2.9),roof(a,.56,-.15),.085)
        if lod<2:
            beam(F,roof(a,0,.03),roof(a,1,.03),.033)
            beam(W,roof(a,0,-.8),roof(b,0,-.8),.065)
            beam(F,roof(a,0,-.8 if i%2 else -.14),roof(b,0,-.14 if i%2 else -.8),.047)
            if not lod:
                beam(F,roof(a,0,-.16),roof(a,1,-.16),.055)
                beam(F,roof(a,1,-.45),roof(b,1,-.45),.048)
                beam(F,roof(a,1,-.45),roof(a,1,-.15),.035)
    # Perimeter fascia and west entry gates retain human scale.
    for y in (-3.2,0,3.2):
        x=-10.26+.012*y*y
        box(D,x-.09,y-1.28,.03,x+.24,y+1.28,2.4)
        for side in (-1,1):
            box(G,x-.12,y+side*.62-.58,.12,x-.10,y+side*.62+.58,2.22)
            box(F,x-.15,y+side*.13-.02,.84,x-.12,y+side*.13+.02,1.52)
        box(W,x-.19,y-1.29,2.32,x+.25,y+1.29,2.45)
        solid(x-.12,y-1.27,0,x+.28,y+1.27,2.48)
    for i in range(32):
        a,b=i*pi/16,(i+1)*pi/16
        beam(W,p(a,1.72,1.72,3.035),p(b,1.72,1.72,3.035),.025)
    for sign in (-1,1):
        y=sign*11
        beam(W,(-1.3,y,3.65),(1.3,y,3.65),.035)
        for u in (-1.3,1.3):
            beam(W,(u,y,3.01),(u,y,3.65),.035)
            beam(F,(u,y,3.65),(u,y+sign*.65,3.02),.022)
        for u in (-3.1,3.1):
            beam(W,(u,y,3.035),(u,y-sign*2.7,3.035),.024)
        beam(W,(-3.1,y-sign*2.7,3.035),(3.1,y-sign*2.7,3.035),.024)
    for j in range(-19,20):
        x=10*(1-(abs(j)/20)**2)**.5
        solid(-x,j-.5,-2,x,j+.5,3.01)
        if abs(j)<15:
            for side in (-1,1):
                u=side*x
                solid(min(u,.70*u),j-.5,3.01,max(u,.70*u),j+.5,3.04+3.45*(x/10)**2)
    for i in range(48):
        t=i*pi/24
        x,y,z=roof(t,.5)
        solid(x-1.35,y-1.35,z-.35,x+1.35,y+1.35,z+.02)
    for j in range(-23,24):
        x=13*(1-(abs(j)/24)**2)**.5
        solid(-11.66 if abs(j)<=2 else -x,j-.5,-2,x,j+.5,0)
    for i in range(4):
        x=-13+i*.335
        h=-.72+i*.18
        box(S,x,-2.46,-1.7,x+.336,2.46,h,True)
        if lod<2:
            box(W,x,-2.46,h,x+.044,2.46,h+.005)
    for y in (-2.47,2.47):
        box(C,-12.88,y-.07,-1.7,-11.48,y+.07,.11,True)
        beam(F,(-12.84,y,.26),(-11.5,y,.98),.035)
        for x,h in [(-12.84,.26),(-11.5,.98)]:
            beam(F,(x,y,.11),(x,y,h),.032)
    for i in range(16):
        t=i*pi/8
        x,y=10.56*cos(t),20.56*sin(t)
        solid(x-.16,y-.16,0,x+.16,y+.16,3.3)
    for s in [-1,1]:
        box(W,-5.7,s*11-.025,3.02,5.7,s*11+.025,3.03)
        box(W,s*5.7-.025,-11,3.02,s*5.7+.025,11,3.03)
    box(W,-5.7,-.025,3.02,5.7,.025,3.03)
for lod in range(3):
    faces = []
    shell()

    mesh = bpy.data.meshes.new('Stadium_LOD'+str(lod))
    pts,indices = [],[]
    for k,p in faces:
        indices.append(list(range(len(pts),len(pts)+len(p))))
        pts.extend(p)
    mesh.from_pydata(pts,[],indices)
    assert not mesh.validate()
    mesh.update()
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(obj)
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
        for i in tri.loops:
            v = mesh.vertices[mesh.loops[i].vertex_index].co
            u,t = uv.data[i].uv
            rows[list(mats)[tri.material_index]].extend(round(a,6) for a in (*[q*100 for q in v],*tri.normal,u,1-t))
    assert all(abs(v.x)<=13.001 and abs(v.y)<=24.001 for v in pts)
    print('PORTO23',lod,len(mesh.loop_triangles),len(solids))
    levels.append(rows)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Stadium.blend'),compress=True)
(HERE/'Stadium.json.gz').write_bytes(gzip.compress(json.dumps([levels,solids],separators=(',',':')).encode(),mtime=0))


