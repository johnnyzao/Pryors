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
for key, scale in dict(Concrete=3, stone=.8, steel=1, lamp=1, glass=1.6).items():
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

pane = bpy.data.materials.new('pane')
pane.use_nodes = True
bsdf = pane.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (.58,.76,.80,1)
bsdf.inputs['Alpha'].default_value = .18
bsdf.inputs['Roughness'].default_value = .12
mats['pane'] = (pane,1)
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

def slope(k,x,X,y,Y,z,Z,h):
    a,b,c,d = (x,y,z),(X,y,z),(X,Y,Z),(x,Y,Z)
    low = [(u,v,w-h) for u,v,w in (a,b,c,d)]
    face(k,[a,b,c,d],(0,0,1))
    face(k,low,(0,0,-1))
    for j,n in enumerate([(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]):
        face(k,[[a,b,c,d][j-1],[a,b,c,d][j],low[j],low[j-1]],[( -1,0,0),(0,-1,0),(1,0,0),(0,1,0)][j])

def shell():
    # The long north facade has a raking crown, two folded soffits and a recessed entrance.
    A,B,E,H = (-8.4,-6.4,4.6),(8.4,-6.4,4.6),(8.4,-6.4,12.6),(-8.4,-6.4,11.8)
    a,b,e,h = (-8.4,10.6,4.6),(8.4,10.6,4.6),(8.4,10.6,12.6),(-8.4,10.6,11.8)
    t,u = (-5.25,12.55,9.3),(5.25,12.55,9.3)
    l,r = (-5.25,12.55,4.6),(5.25,12.55,4.6)
    face(C,[A,B,E,H],(0,-1,0))
    face(C,[H,E,e,h],(0,0,1))
    face(C,[e,h,t,u],(0,1,1))
    face(C,[l,r,u,t],(0,1,0))
    face(C,[a,h,t,l],(-1,1,0))
    face(C,[b,e,u,r],(1,1,0))
    face(C,[a,l,r,b],(0,0,-1))
    face(C,[A,(-5.25,-6.4,-.25),(5.25,-6.4,-.25),B],(0,-1,0))
    face(C,[a,(-5.25,10.6,-.25),(5.25,10.6,-.25),b],(0,1,0))
    for sign,top in [(-1,11.8),(1,12.6)]:
        x = sign*8.4
        face(C,[(x,-6.4,4.6),(x,10.6,4.6),(x,10.6,top),(x,-6.4,top)],(sign,0,0))
        face(C,[(x,-6.4,4.6),(x,10.6,4.6),(sign*5.25,10.6,-.25),(sign*5.25,-6.4,-.25)],(sign,0,-1))
        def side(k,depth,thick,y,Y,z,Z):
            i,j = sorted([sign*(8.4+depth),sign*(8.4+depth+thick)])
            box(k,i,y,z,j,Y,Z)
        side(D,.005,.065,-5.78,8.35,4.7,top-.24)
        side(G,.071,.02,-5.68,8.25,4.79,top-.34)
        count = (29,15,7)[lod]
        # Folded sheets catch alternating highlights as the camera passes the hall.
        if lod < 2:
            for j in range(count):
                y = -5.68+j*13.93/count
                for d0,d1 in ((0,.5),(.5,1)):
                    y0,y1 = y+d0*13.93/count,y+d1*13.93/count
                    x0,x1 = sign*(8.50+(.07 if d0==.5 else 0)),sign*(8.50+(.07 if d1==.5 else 0))
                    face(G,[(x0,y0,4.8),(x1,y1,4.8),(x1,y1,top-.35),(x0,y0,top-.35)],(sign,0,0))
        for j in range(count+1):
            y = -5.68+j*13.93/count
            side(F,.09,.10,y-.025,y+.025,4.74,top-.30)
        for z in [4.76,7.1,9.52,top-.31]:
            side(D,.09,.115,-5.75,8.31,z-.05,z+.05)
        # Lower inclined glazing runs in the plane of the concrete soffit.
        def strip(y,Y,z,Z,k,offset):
            xx = lambda v: sign*(5.25+3.15*(v+.25)/4.85+offset)
            face(k,[(xx(z),y,z),(xx(Z),y,Z),(xx(Z),Y,Z),(xx(z),Y,z)],(sign,0,-1))
        strip(-5.0,7.9,.12,2.88,G,.025)
        for j in range(13 if lod<2 else 4):
            y = -5+j*12.9/(12 if lod<2 else 3)
            strip(y-.04,y+.04,.08,2.92,D,.055)
        strip(-5.08,7.98,1.31,1.4,F,.065)
    # Back service access, clerestory at the crown and glazed vestibule.
    for y,sg,x,X,z,Z,n in [(10.6,1,-3.5,3.5,.04,2.65,7),(-6.4,-1,2.45,5.92,10.06,12.17,5),(-6.4,-1,-3.85,3.2,1.86,4.32,8),(-6.4,-1,3.4,5.18,.03,1.28,4)]:
        def front(k,l,r,b,t,d):
            lo,hi = sorted([y+sg*d,y+sg*(d+.035)])
            box(k,l,lo,b,r,hi,t)
        front(D,x-.08,X+.08,z-.045,Z+.055,.009)
        front(G,x,X,z,Z,.048)
        if lod<2:
            for j in range(n+1):
                q = x+(X-x)*j/n
                front(F,q-.023,q+.023,z,Z,.095)
            front(F,x,X,Z-.39,Z-.35,.095)
    if lod==0:
        for x in (-.43,-.23):
            box(F,x-.019,-6.64,2.58,x+.019,-6.6,3.18)
            for z in [2.59,3.15]:
                box(F,x-.019,-6.61,z,x+.019,-6.49,z+.023)
    solid(-5.4,-6.4,-.25,5.4,10.6,4.6)
    for j in range(1,10):
        w = 5.4+.33*j
        solid(-w,-6.4,j*.5, w,10.6,j*.5+.5)
    solid(-8.4,-6.4,4.6,8.4,10.6,11.8)
    solid(-5.25,10.6,4.6,5.25,12.55,9.3)

def entry():
    box(S,-9.85,-14.85,-.25,9.85,14.85,.025,True)
    box(C,-2.61,-8.22,1.56,2.61,-6.39,1.86,True)
    slope(C,-2.58,2.58,-11.94,-8.22,.025,1.86,.28)
    for side in (-2.62,2.59):
        slope(F,side,side+.03,-11.94,-8.22,.18,2.015,.43)
    for i in range(12):
        y = -11.94+.31*i
        z = .025+(1.86-.025)*(i+1)/12
        if lod<2:
            box(S,-2.59,y,z-.154,2.59,y+.31,z)
            if lod==0:
                box(D,-2.54,y+.026,z,2.54,y+.052,z+.004)
        solid(-2.6,y,z-.32,2.6,y+.31,z)
    for s in (-1,1):
        x = s*2.56
        slope(F,x-.035,x+.035,-11.94,-8.22,1.04,2.875,.055)
        box(F,x-.035,-8.22,2.82,x+.035,-6.4,2.875)
        for i in range(5):
            y = -11.94+.93*i
            z = .025+(1.86-.025)*i/4
            box(F,x-.024,y,z,x+.024,y+.048,z+1.01)
            if i<4:
                solid(x-.05,y,z,x+.05,y+.93,z+1.09)
                face('pane',[(x,y+.045,z+.18),(x,y+.928,z+.61),
                             (x,y+.928,z+1.414),(x,y+.045,z+.975)],(s,0,0))
        solid(x-.05,-8.22,1.84,x+.05,-6.4,2.88)
        if lod<2:
            for y in (-7.35,-6.52):
                box(F,x-.024,y,1.86,x+.024,y+.048,2.87)
        face('pane',[(x,-8.17,1.94),(x,-6.49,1.94),(x,-6.49,2.83),(x,-8.17,2.83)],(s,0,0))
    if lod<2:
        for j in range(-9,10):
            x = j*1.04
            box(D,x-.006,-14.84,.025,x+.006,-6.41,.028)
        for j in range(8):
            y = -14.6+j*1.04
            box(D,-9.84,y,.025,9.84,y+.012,.028)
        for x in (-3.05,3.05):
            box(D,x-.08,-11.6,.026,x+.08,-6.43,.035)
            if lod==0:
                for j in range(41):
                    y = -11.59+j*.125
                    box(F,x-.07,y,.035,x+.07,y+.012,.04)

for lod in range(3):
    faces = []
    shell()
    entry()
    mesh = bpy.data.meshes.new('CasaDaMusica_LOD'+str(lod))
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
    assert all(abs(v.x)<=9.95 and abs(v.y)<=14.95 for v in pts)
    print('PORTO22',lod,len(mesh.loop_triangles),len(solids))
    levels.append(rows)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'CasaDaMusica.blend'),compress=True)
(HERE/'CasaDaMusica.json.gz').write_bytes(gzip.compress(json.dumps([levels,solids],separators=(',',':')).encode(),mtime=0))
