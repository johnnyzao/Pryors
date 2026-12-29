"""Blender 4.5 source. Design coordinates in centimetres, +X along the uphill run."""
import bpy
from math import cos, sin, pi
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'CYCLES'
atlas = bpy.data.materials.new('Atlas')
atlas.use_nodes = True
nodes = atlas.node_tree.nodes
link = atlas.node_tree.links.new
shader = nodes.get('Principled BSDF')
for i, suffix in enumerate(('BaseColor','OpenGL','ORM')):
    node = nodes.new('ShaderNodeTexImage')
    node.location = (-810, 360-i*340)
    node.image = bpy.data.images.load(str(root / f'Atlas_{suffix}.png'))
    node.image.pack()
    if i:
        node.image.colorspace_settings.name = 'Non-Color'
    if not i:
        link(node.outputs[0],shader.inputs['Base Color'])
    elif i == 1:
        bump = nodes.new('ShaderNodeNormalMap')
        bump.location = (-400, 0)
        link(node.outputs[0],bump.inputs['Color'])
        link(bump.outputs[0],shader.inputs['Normal'])
    else:
        split = nodes.new('ShaderNodeSeparateColor')
        split.location = (-400,-310)
        link(node.outputs[0],split.inputs[0])
        link(split.outputs[1],shader.inputs['Roughness'])
        link(split.outputs[2],shader.inputs['Metallic'])
glass = bpy.data.materials.new('Glass')
glass.use_nodes = True
gs = glass.node_tree.nodes.get('Principled BSDF')
gs.inputs['Base Color'].default_value = (.034,.069,.083,1)
gs.inputs['Roughness'].default_value = .18
gs.inputs['Alpha'].default_value = .62
silver, dark, rubber, steel, pane = range(5)
signs = (-1,1)

def face(ids, mat, smooth=False):
    faces.append(tuple(reversed(ids)))
    surfaces.append((mat,smooth))

def loft(rings, mat, caps=True, smooth=False):
    k = len(verts)
    n = len(rings[0])
    for j, ring in enumerate(rings):
        verts.extend(ring)
        if j:
            for i in range(n):
                b = k + (j-1)*n
                a,c = b+i,b+(i+1)%n
                face((a,c,c+n,a+n),mat,smooth)
    if caps:
        face(range(k+n-1,k-1,-1),mat)
        face(range(len(verts)-n,len(verts)),mat)

def bar(a,b,w,h,m,n=4,r2=None):
    a,b = Vector(a),Vector(b)
    axis = (b-a).normalized()
    u = Vector((0,0,1)) if abs(axis.z)<.99 else Vector((1,0,0))
    v = axis.cross(u).normalized()
    u = v.cross(axis)
    if n==4:
        shape = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    else:
        shape = [(w*cos(i*2*pi/n),w*sin(i*2*pi/n)) for i in range(n)]
    loft([[p+f*(x*u+y*v) for x,y in shape] for p,f in [(a,1),(b,r2/w if r2 else 1)]],m,True,n>4)

def box(x,y,z,w,d,h,m):
    bar((x,y,z-h/2),(x,y,z+h/2),w,d,m)

def tube(a,b,r,m,n=10,r2=None):
    bar(a,b,r,r,m,n,r2)

def ring(z,x,y,r):
    return [(cx+r*cos(t),cy+r*sin(t),z)
            for j,(cx,cy) in enumerate([(x-r,y-r),(r-x,y-r),(r-x,r-y),(x-r,r-y)])
            for t in [(j+i/steps)*pi/2 for i in range(steps+1)]]

def cabin():
    # The hanger dogleg clears the outside lip of the sheaves.
    box(0,0,5,45,11,7,dark)
    box(0,-10,5,30,19,8,steel)
    path = [(0,-16,5),(0,-32,-12),(0,-32,-88),(0,0,-131)]
    for a,b in zip(path,path[1:]):
        bar(a,b,11,13,steel)
    for z,y in [(-12,-32),(-88,-32),(-131,0)]:
        tube((-8,y,z),(8,y,z),8,dark,10)
        if not lod:
            tube((-9,y,z),(9,y,z),4,silver,8)
    if lod<2:
        for x in signs:
            box(x*20,-8,6,6,19,11,steel)
            bar((0,0,-131),(x*64,0,-145),8,9,dark)
            tube((x*16,-21,6),(x*16,-15,6),5,rubber)
    shell = len(verts)
    box(0,0,-111,48,25,11,dark)
    loft([ring(-138,109,91,31),ring(-130,111,93,33),ring(-120,102,85,29),
          ring(-115,80,62,20)],silver)
    loft([ring(-360,84,66,21),ring(-353,99,81,27),ring(-325,109,91,31),
          ring(-301,110,92,32)],silver)
    loft([ring(-301,110,92,32),ring(-294,111,93,33)],rubber)
    loft([ring(-294,109,91,31),ring(-212,115,96,35),ring(-144,109,91,31)],pane,False,True)
    loft([ring(-144,110,92,32),ring(-138,110,92,32)],rubber)
    for s in signs:
        box(0,s*92,-218,5,12,153,dark)
        for t in signs:
            a = (s*77,t*90,-296)
            b = (s*79,t*95,-212)
            c = (s*77,t*90,-142)
            for start,end in [(a,b),(b,c)]:
                bar(start,end,7,7,dark)
            if lod<2:
                for start,end in [((s*108,t*59,-296),(s*114,t*60,-212)),
                                  ((s*114,t*60,-212),(s*108,t*59,-142))]:
                    bar(start,end,6,6,dark)
        if lod<2:
            box(s*67,0,-309,43,142,10,rubber)
            box(s*85,0,-289,8,143,39,dark)
            box(s*67,0,-330,28,110,37,dark)
            box(0,s*94,-300,136,4,5,steel)
            box(0,s*93,-158,150,3,7,rubber)
            box(0,s*91,-321,3,5,44,rubber)
            for x in signs:
                box(x*65,s*94,-233,5,7,201,silver)
                if not lod:
                    box(x*9,s*100,-256,3,3,26,steel)
                    for z in (-268,-244):
                        box(x*9,s*97,z,3,7,3,steel)
                    box(x*66,s*97,-179,8,4,12,dark)
        if not lod:
            for j in range(6):
                box(s*110,0,-320+j*2.7,2,70,1.3,dark)
            box(0,s*77,-353,117,6,6,rubber)
            box(0,s*67,-121,125,5,4,steel)
            for t in signs:
                tube((s*67,t*60,-305),(s*67,t*60,-140),1.7,steel,8)
    if lod<2:
        box(0,0,-346,183,148,5,rubber)
        box(0,0,-115,115,75,5,steel)
        if not lod:
            for x in range(-48,49,12):
                box(x,0,-112,4,58,2,dark)

    for i in range(shell,len(verts)):
        x,y,z = verts[i]
        verts[i] = x,y,z-28

def shaft():
    n = [28,16,10][lod]
    segments = (10,5,1)[lod]
    loft([[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),1000*j/segments) for i in range(n)]
          for j in range(segments+1) for r in [55-15*j/segments]],silver,True,True)
    tube((0,0,0),(0,0,7),72.5,steel,n)
    if lod<2:
        for z,r in [(8,57),(497,49),(995,42)]:
            tube((0,0,z-2),(0,0,z+2),r,steel,n)
        for s in signs:
            bar((-65,s*19,28),(-50,s*19,991),4,4,steel)
        for z in range(42,990,32 if not lod else 64):
            box(-65+.015*(z-28),0,z,3,41,3,steel)
        for z in range(64,990,160):
            box(-52+.015*z,0,z,28,39,4,steel)
    if not lod:
        for i in range(16):
            x,y = 64*cos(pi*i/8),64*sin(pi*i/8)
            tube((x,y,7),(x,y,13),3.7,dark,6)
            tube((x,y,13),(x,y,15),2,steel,6)
        for i in range(8):
            x,y = cos(pi*i/4),sin(pi*i/4)
            bar((65*x,65*y,8),(52*x,52*y,39),6,4,steel)

def crosshead():
    # Wheel crowns lie just under the cable centre. Brackets stay inboard.
    box(0,0,-23,54,492,30,steel)
    for s in signs:
        bar((0,s*29,-99),(0,s*210,-34),18,19,steel)
        box(0,s*240,-30,237,14,21,dark)
        for x in (-64,64):
            box(x,s*249,-22,105,9,13,steel)
            if lod<2:
                tube((x,s*232,-23),(x,s*254,-23),8,silver,10)
        for x in (-96,-32,32,96):
            tube((x,s*258,-22),(x,s*272,-22),20,rubber,[18,12,8][lod])
            if lod<2:
                tube((x,s*252,-22),(x,s*274,-22),14,steel,12)
                tube((x,s*238,-22),(x,s*276,-22),6,silver,8)
            else:
                tube((x,s*242,-22),(x,s*261,-22),7,steel,6)
        if lod<2:
            box(0,s*188,0,258,58,9,steel)
            for x in (-121,0,121):
                box(x,s*162,46,5,5,92,dark)
                box(x,s*191,-16,8,85,28,steel)
            for z in (48,92):
                box(0,s*162,z,247,5,5,dark)
            if not lod:
                for x in range(-115,116,10):
                    box(x,s*188,5,4,52,1.5,dark)
                for x in signs:
                    box(x*121,s*188,92,5,54,5,dark)
                    box(x*121,s*213,46,5,5,92,dark)
    if lod<2:
        box(0,0,0,110,320,9,steel)
        for s in signs:
            box(s*51,0,92,5,328,5,dark)
            for t in signs:
                box(s*51,t*155,46,5,5,92,dark)

for lod in range(3):
    steps = [5,3,1][lod]
    for part in (cabin, shaft, crosshead):
        name = part.__name__.title() + (f'_LOD{lod}' if lod else '')
        verts, faces, surfaces = [], [], []
        part()
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x*.01,-y*.01,z*.01) for x,y,z in verts],[],faces)
        assert not mesh.validate(), name
        mesh.update()
        mesh.materials.append(atlas)
        if part is cabin:
            mesh.materials.append(glass)
        uv = mesh.uv_layers.new(name='Surface')
        for p,(m,smooth) in zip(mesh.polygons,surfaces):
            assert p.area>1e-8, (name,p.index)
            p.material_index = int(m==pane)
            p.use_smooth = smooth and len(p.vertices)==4
            if m==pane:
                m=0
            axis = max(range(3),key=lambda j: abs(p.normal[j]))
            coords = [tuple(mesh.vertices[v].co[j] for j in range(3) if j!=axis) for v in p.vertices]
            for j,values in enumerate(zip(*coords)):
                low,high = min(values),max(values)
                span = max(1,high-low)
                start = .25 + .5*((m>>j)&1)
                for idx,value in zip(p.loop_indices,values):
                    uv.data[idx].uv[j] = start+.46*(value-(high+low)*.5)/span
        obj = bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.context.view_layer.update()
        print(name, tuple(round(v,3) for v in obj.dimensions),sum(len(f)-2 for f in faces))
        bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),use_selection=True,
            axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,
            mesh_smooth_type='FACE',path_mode='STRIP',use_triangles=True)
        obj.hide_set(lod>0)
        obj.hide_render = lod>0
        if part is cabin:
            obj.location = (0,2.65,10)
        if part is crosshead:
            obj.location.z = 10
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Parts.blend'),compress=True)

# Reopen the delivery files, including their UVs and material order.
for path in sorted(root.glob('*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False)
    obj, = bpy.context.scene.objects
    mesh = obj.data
    assert obj.location.length < .00001
    assert [m.name for m in mesh.materials] == (['Atlas','Glass'] if path.stem.startswith('Cabin') else ['Atlas'])
    assert all(0 < c < 1 for loop in mesh.uv_layers[0].data for c in loop.uv)
    assert all(p.area > 1e-9 for p in mesh.polygons)
    if path.stem.startswith('Cabin'):
        assert abs(min(v.co.z for v in mesh.vertices)+3.88)<.001
    elif path.stem.startswith('Shaft'):
        assert abs(obj.dimensions.z-10)<.001
    else:
        assert 5.4 < obj.dimensions.y < 5.55
    print('Verified',path.name,len(mesh.polygons))
