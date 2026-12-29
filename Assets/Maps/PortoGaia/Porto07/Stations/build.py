"""Run with Blender 4.5 in background. Metres, Z up, line at positive X."""
from pathlib import Path
import math
import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
assets = here.parents[3]
C, S, G, A = range(4)
bpy.context.preferences.filepaths.save_version = 0


def materials():
    result = []
    for name, key in zip(('Concrete', 'Steel', 'Glass', 'Aluminium'), ('brushed_concrete', 'lamp', 'glass', 'steel')):
        mat = bpy.data.materials.new(name)
        result.append(mat)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        connect = mat.node_tree.links.new
        shader = nodes['Principled BSDF']
        for k, (channel, suffix) in enumerate(zip(('basecolor','normal','orm'),('diff','nor_gl','arm'))):
            if key == 'brushed_concrete':
                path = next((assets/'Environments/Foz/Models/Studies/KnollPolyHaven').rglob(f'{key}_{suffix}_1k.jpg'))
            else:
                path = assets/'Shared/Materials/Dock07'/key/f'{key}_{channel}.png'
            node = nodes.new('ShaderNodeTexImage')
            node.image = bpy.data.images.load(str(path), check_existing=True)
            node.location = (-900, 350-340*k)
            if k:
                node.image.colorspace_settings.name = 'Non-Color'
            if k == 0:
                connect(node.outputs[0], shader.inputs['Base Color'])
            if k == 1:
                normal = nodes.new('ShaderNodeNormalMap')
                normal.location = (-400, 0)
                connect(node.outputs[0], normal.inputs[1])
                connect(normal.outputs[0], shader.inputs['Normal'])
            if k == 2:
                split = nodes.new('ShaderNodeSeparateColor')
                split.location = (-400, -300)
                connect(node.outputs[0], split.inputs[0])
                connect(split.outputs[1], shader.inputs['Roughness'])
                connect(split.outputs[2], shader.inputs['Metallic'])
    return result


def prism(m, ring, offset, collision=False):
    n = len(ring)
    vertices = [Vector(v) for v in ring]
    delta = Vector(offset)
    if (vertices[1]-vertices[0]).cross(vertices[2]-vertices[0]).dot(delta) < 0:
        vertices.reverse()
    vertices += [v+delta for v in vertices]
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i,j,n+j,n+i))
    if collision:
        hulls.append((vertices,faces))
    if m is None:
        return
    start = len(points)
    points.extend(vertices)
    polys.extend(tuple(start+i for i in f) for f in faces)
    ids.extend([m]*len(faces))


def box(m,x,y,z,w,d,h,hit=False):
    prism(m,[(x+i*w/2,y+j*d/2,z-h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],(0,0,h),hit)


def run(m,p,q,width,height,hit=False):
    a,b = Vector(p),Vector(q)
    v = b-a
    side = Vector((-v.y,v.x,0)).normalized()*width/2
    prism(m,[a-side,b-side,b+side,a+side],(0,0,height),hit)


def pipe(m,p,q,r,n=8):
    a,v = Vector(p),Vector(q)-Vector(p)
    u = v.orthogonal().normalized()*r
    w = v.normalized().cross(u)
    prism(m,[a+u*math.cos(math.tau*i/n)+w*math.sin(math.tau*i/n) for i in range(n)],v)


def terminal(lower):
    # Physical space between the guiding channels and the platform is left open.
    for sign in (-1,1):
        y = sign*2.65
        box(S,4.35,y,8.35,8.8,.33,.2)
        if lod < 2:
            for x in range(9):
                box(A,x,y,8.49,.14,.67,.29)
                if not lod:
                    for side in (-1,1):
                        pipe(S,(x,y+.21*side,8.25),(x,y+.31*side,8.25),.15,12)
        for x in (-8.56,-4.65,.2,4.8,8.5):
            if not (lower and sign < 0 and x == .2):
                box(S,x,sign*4.74,5.92,.22,.21,5.38)
    if lod < 2:
        for i in range(16):
            p,q = [(-2.65*math.sin(math.pi*j/16),2.65*math.cos(math.pi*j/16),8.23) for j in (i,i+1)]
            run(S,p,q,.33,.23)
        for x in (-6,-2,2,6):
            box(S,x,0,8.58,.22,10.4,.21)
    box(C if not lower else A,0,0,8.88,17.92,11.86,.42,True)
    box(S,0,0,9.1,17.58,11.53,.04)
    for sign in (-1,1):
        box(A if lower else C,0,sign*5.82,9.22,17.91,.16,.34)
        box(S if lower else C,sign*8.83,0,9.22,.16,11.53,.34)
    if not lod:
        for x in range(-8,9):
            box(A,x,0,9.13,.033,11.5,.034)


def stairs():
    # Open-riser stair with continuous stringers and a closed gate at the landing.
    for i in range(18):
        x,z = 3.8-.31*i,.18*(i+1)
        if lod < 2:
            box(S,x,-5.01,z-.04,.32,1.31,.08)
            if not lod:
                box(A,x+.155,-5.01,z-.015,.028,1.30,.035)
    run(None,(3.96,-5.01,.02),(-1.62,-5.01,3.16),1.36,.105,True)
    if lod == 2:
        run(S,(3.96,-5.01,.02),(-1.62,-5.01,3.16),1.36,.105)
    for y in (-5.69,-4.33):
        run(A,(3.94,y,-.09),(-1.65,y,3.15),.096,.28)
        run(G,(3.91,y,.17),(-1.65,y,3.41),.035,.91,True)
        run(A,(3.91,y,1.08),(-1.65,y,4.32),.072,.065)
        if not lod:
            for i in range(7):
                box(S,3.91-.927*i,y,.61+.54*i,.047,.048,1.05)
    box(S,-1.68,-5.01,4.3,.09,1.43,2.14,True)
    box(G,-1.62,-5.01,4.5,.04,1.31,1.51)
    for y in (-5.69,-5.01,-4.33):
        box(A,-1.59,y,4.3,.07,.07,2.16)


def lower_station():
    terminal(True)
    box(C,0,1.03,3.01,17.95,9.8,.46,True)
    for x,w in ((-5.3,7.36),(6.48,5.0)):
        box(C,x,-4.9,3.01,w,2.06,.46,True)
    for x in (-6.7,0,6.7):
        for y in (-3.15,3.95):
            box(C,x,y,1.33,1.33,.75,2.91,True)
            if not lod:
                box(S,x,y,.095,1.39,.81,.2)
                box(C,x,y,2.66,1.59,1.03,.29)
                box(S,x,y,2.77,1.7,1.11,.07)
    stairs()
    for sign in (-1,1):
        box(G,0,sign*5.77,5.96,17.3,.052,5.45,True)
        for z in (3.3,7.61,8.59):
            box(S,0,sign*5.78,z,17.53,.15,.13)
        count = (56,28,14)[lod]
        for i in range(count+1):
            x = -8.78+i*17.56/count
            run(A,(x-.075,sign*5.82,2.86),(x+.075,sign*5.94,2.86),(.062,.085,.14)[lod],6.54)
            if not lod and i%4 == 0:
                box(S,x,sign*5.79,5.99,.069,.11,5.4)
    box(G,-8.6,0,5.92,.06,11.56,5.38,True)
    for i in range(-16,17,(1,2,4)[lod]):
        box(A,-8.79,i*.336,6.09,.34,.064,6.46)
    if not lod:
        for y in (-2.67,2.67):
            for x in (-6.7,6.7):
                pipe(A,(x,y,.04),(x,y,2.8),.07)
                for z in (.3,1.9,2.7):
                    box(S,x,y,z,.18,.37,.056)
    box(C,-6.8,0,1.32,2.4,4.46,2.96,True)
    for side in (-1,1):
        box(S,-6.8,side*2.24,1.29,1.92,.04,2.37)
        if lod < 2:
            for i in range(10):
                box(A,-6.8,side*2.28,1.55+i*.075,1.73,.064,.038)


def upper_station():
    terminal(False)
    box(C,0,0,1.51,17.94,11.86,3.46,True)
    box(C,-6.86,0,5.94,4.16,11.78,5.45,True)
    for s in (-1,1):
        box(C,1.95,s*5.64,4.21,13.93,.53,2.04,True)
        box(G,1.92,s*5.49,6.38,13.95,.08,2.32,True)
        box(C,1.96,s*5.65,8.12,13.96,.5,1.18,True)
        for i in range(8):
            box(S,-4.8+1.94*i,s*5.54,6.36,.1,.17,2.31)
        # Angled blades rise over the side galleries and fold onto the terrace.
        run(C,(-5,s*5.67,4.61),(8.64,s*5.67,7.85),.38,.67,True)
        run(C,(-4.65,s*4.7,4.15),(8.55,s*5.26,7.3),.19,.8)
        run(C,(-4.65,s*5.12,4.03),(8.55,s*5.46,7.18),.97,.2)
        box(C,8.6,s*5.03,5.98,.65,1.43,5.5,True)
        box(C,-8.79,s*3.94,4.84,.41,3.8,9.94)
        if lod < 2:
            for i in range(6):
                box(S,-7.95+i*3.12,s*5.934,1.62,.022,.018,3.22)
    # Folded parapets trace the switchback across the roof.
    for p,q in [((-8.6,5.5),(-1.1,1.6)),((-1.1,1.6),(-3.1,-.8)),
                ((-3.1,-.8),(2.3,-4.4)),((2.3,-4.4),(.5,.4)),
                ((.5,.4),(8.48,-4.96)),((8.48,-4.96),(8.48,4.94)),
                ((8.48,4.94),(4.1,2.58))]:
        run(C,(*p,9.1),(*q,9.1),.29,.72,True)
    box(S,-8.964,0,1.46,.028,3.62,2.98)
    box(G,-8.98,0,1.69,.013,3.28,1.97)
    if lod < 2:
        for y in (-1.6,0,1.6):
            box(A,-8.986,y,1.55,.026,.076,2.72)
        for z in (1,1.25,2.72):
            box(A,-8.986,0,z,.026,3.35,.067)
    if not lod:
        for s in (-1,1):
            for i in range(4):
                box(S,-7.38+i*2.6,s*5.95,.91,1.86,.04,.57)
                for j in range(5):
                    box(A,-7.38+i*2.6,s*5.977,.72+j*.094,1.77,.035,.024)


def make(name,verts,faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate(), name
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj


for station, build in [('Lower',lower_station),('Upper',upper_station)]:
    for lod in range(3):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        points,polys,ids,hulls = [],[],[],[]
        build()
        label = station + (f'_LOD{lod}' if lod else '')
        obj = make(label,points,polys)
        mesh = obj.data
        for mat in materials():
            mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name='Surface')
        for face,m in zip(mesh.polygons,ids):
            face.material_index = m
            axis = max(range(3),key=lambda j: abs(face.normal[j]))
            for k in face.loop_indices:
                x,y,z = points[mesh.loops[k].vertex_index]
                a,b = ((y,z),(x,z),(x,y))[axis]
                scale = (2.8,1,1.6,1)[m]
                uv.data[k].uv = (a/scale,b/scale)
        bpy.context.view_layer.objects.active = obj
        if not lod:
            mod = obj.modifiers.new('Corner highlights','BEVEL')
            mod.width = .009
            mod.segments = 1
            mod.limit_method = 'ANGLE'
            mod.harden_normals = True
            for i,(vs,fs) in enumerate(hulls):
                body = make(f'UCX_{station}_{i:02}',vs,fs)
                body.display_type = 'WIRE'
                body.hide_render = True
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(here/(label+'.blend')),compress=True)
        bpy.ops.export_scene.fbx(filepath=str(here/(label+'.fbx')),object_types={'MESH'},
            axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,
            mesh_smooth_type='FACE',path_mode='STRIP')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(here/(label+'.fbx')),use_image_search=False)
        model = bpy.data.objects[label]
        assert len(model.data.uv_layers) and len(model.data.materials)==4
        assert model.dimensions.x<=18.001 and model.dimensions.y<=12.001
        assert len(bpy.data.objects)==1+(0 if lod else len(hulls))
        print('CHECK', label,tuple(round(d,3) for d in model.dimensions),len(model.data.loop_triangles),len(bpy.data.objects)-1)

