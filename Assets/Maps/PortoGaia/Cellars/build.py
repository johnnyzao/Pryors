"""Rebuild the river lodges with Blender 4.5 in background mode."""
from pathlib import Path
import json
from math import sin,cos,pi,atan2
import bpy,bmesh
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scales=dict(granite=1.5,plaster=3,wood=1.6,iron=1,glass=1.6,roof=2,stone=.8,paint=1)
materials={}
for key in scales:
    m=materials[key]=bpy.data.materials.new(key)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    for j,suffix in enumerate(['basecolor','normal','orm']):
        directory=ASSETS/'Environments/Pharmacy/surfaces/maps'
        if key=='stone':directory=ASSETS/'Shared/Materials/Dock07/stone'
        node=nodes.new('ShaderNodeTexImage')
        node.location=(-900,260-330*j)
        node.image=bpy.data.images.load(str(directory/f'{key}_{suffix}.png'))
        if j:node.image.colorspace_settings.name='Non-Color'
        if not j:link(node.outputs[0],shader.inputs['Base Color'])
        if j==1:
            n=nodes.new('ShaderNodeNormalMap')
            n.location=(-460,-80)
            link(node.outputs[0],n.inputs[1])
            link(n.outputs[0],shader.inputs['Normal'])
        if j==2:
            n=nodes.new('ShaderNodeSeparateColor')
            n.location=(-460,-400)
            link(node.outputs[0],n.inputs[0])
            link(n.outputs[1],shader.inputs['Roughness'])
            link(n.outputs[2],shader.inputs['Metallic'])

def prism(profile,y,depth,mat):
    a=len(V)
    n=len(profile)
    for t in (y-depth/2,y+depth/2):
        V.extend(transform(Vector((x,t,z))) for x,z in profile)
    F.extend([tuple(range(a,a+n)),tuple(range(a+n,a+2*n))])
    for i in range(n):
        j=(i+1)%n
        F.append((a+i,a+j,a+j+n,a+i+n))
    M.extend([list(scales).index(mat)]*(n+2))

def box(x,y,z,w,d,h,mat):
    prism([(x+i*w/2,z+j*h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],y,d,mat)

def bar(x,z,X,Z,y,w,mat='iron'):
    a=atan2(Z-z,X-x)
    u,v=-sin(a)*w/2,cos(a)*w/2
    prism([(x+u,z+v),(X+u,Z+v),(X-u,Z-v),(x-u,z-v)],y,w,mat)

def arch(x,y,z,r,thick):
    for i in range(13):
        a,b=i*pi/13+.003,(i+1)*pi/13-.003
        prism([(x+t*cos(q),z+t*sin(q)) for q,t in
               [(a,r),(b,r),(b,r+thick),(a,r+thick)]],y,.22,'stone')

def gate(x,y,z):
    r=1.62
    top=z+2.68
    prism([(x-r,z),(x+r,z)]+[(x+r*cos(a*pi/20),top+r*sin(a*pi/20)) for a in range(21)],y-.045,.11,'wood')
    arch(x,y-.14,top,r,.32)
    for s in (-1,1):
        box(x+s*1.78,y-.14,z+1.32,.32,.22,2.72,'stone')
        box(x+s*1.78,y-.15,top,.46,.30,.15,'stone')
        for h in (.48,2.31):
            box(x+s*1.12,y-.13,z+h,.98,.05,.095,'iron')
        box(x+s*.15,y-.16,z+1.24,.055,.09,.3,'iron')
    for i in range(-6,7):
        h=2.68+(r*r-(i*.24)**2)**.5
        box(x+i*.24,y-.104,z+h/2,.034 if i else .075,.024,h,'iron')
    box(x,y-.15,top,3.24,.07,.13,'iron')

def window(x,y,z,w,h,bars=False):
    box(x,y-.025,z,w,.065,h,'glass')
    for s in (-1,1):
        box(x+s*(w+.15)/2,y-.075,z,.15,.17,h+.24,'stone')
        box(x,y-.092,z+s*(h+.16)/2,w+.44,.23,.16,'stone')
    box(x,y-.15,z-h/2-.16,w+.52,.30,.095,'stone')
    for j in (range(-3,4) if bars else [0]):
        box(x+j*w/8,y-.085,z,.045 if bars else .078,.07,h,'iron')
    box(x,y-.089,z+h*.11,w,.08,.063,'iron')

def sign(word,width,z,y,height):
    # Separate raised letters, two rails, riveted uprights and rear kickers.
    curve=bpy.data.curves.new(word,'FONT')
    curve.body=word
    curve.space_character=1.16
    curve.resolution_u=4
    curve.extrude=.035
    curve.offset=.006
    global letter_count
    obj=bpy.data.objects.new(word,curve)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj,do_unlink=True)
    xs,ys,_=zip(*(v.co for v in mesh.vertices))
    start=len(V)
    letter_count=len(mesh.vertices)
    for v in mesh.vertices:
        a,b,c=v.co
        V.append(Vector((width*((a-min(xs))/(max(xs)-min(xs))-.5),y-c*4,z+height*(b-min(ys))/(max(ys)-min(ys)))))
    for p in mesh.polygons:
        F.append(tuple(start+i for i in p.vertices))
        M.append(list(scales).index('paint' if p.normal.z>.5 else 'iron'))
    bpy.data.meshes.remove(mesh)
    for h in (.16,.81):box(0,y+.19,z+h*height,width+.2,.13,.115,'iron')
    for i in range(len(word)+1):
        x=width*(i/len(word)-.5)
        box(x,y+.28,z+height*.42-2.25,.13,.13,4.5+height*.84,'iron')
        for j in range(2):
            box(x,y+.28+j*2,z-3.85,.32,.34,1.3,'iron')
        a=Vector((x,y+.28,z+.73*height))
        b=Vector((x,y+2.28,z-3.7))
        axis=(b-a).normalized()
        side=axis.cross(Vector((1,0,0)))*.065
        k=len(V)
        for p in (a,b):
            V.extend(p+Vector((i*.065,0,0))+side*j for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)])
        F.extend(tuple(k+j for j in f) for f in [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        M.extend([3]*6)

report={}
for lot,W,D,eave,bays,word,span,rise,letter in [
        (39,60,27,6.8,5,'BLACKFIN',36,2.36,4.25),
        (458,25,27,8.4,1,'WREN',18,3.05,3.65),
        (459,25,18,6.3,2,'ASHFORD',21,2.6,3.15)]:
    V,F,M=[],[],[]
    transform=lambda v:v
    w,d=W-.94,D-.94
    y=-d/2
    base={39:-9.6,458:-9.2,459:-6.3}[lot]
    plinth={39:-4.1,458:-3.35,459:-.5}[lot]
    box(0,0,(base+plinth)/2,w,d,plinth-base,'granite')
    box(0,0,(eave+plinth)/2,w,d,eave-plinth,'plaster')
    for h in ([eave-.27,eave-.07] if lot==39 else [plinth,eave-.27,eave-.07]):
        box(0,0,h,w+.28,d+.28,.17,'stone')
    step=w/bays
    for j in range(bays):
        x=(j-(bays-1)/2)*step
        s=step/2
        prism([(x-s,eave),(x+s,eave),(x,eave+rise)],0,d,'plaster')
        for side in (-1,1):
            t=x+side*(s+.07)
            prism([(x,eave+rise),(t,eave-.03),(t,eave+.16),(x,eave+rise+.19)],0,d+.67,'roof')
            for end in (-1,1):
                bar(x,eave+rise-.09,t,eave-.11,end*(d/2+.18),.17,'stone')
        box(x,0,eave+rise+.21,.25,d+.69,.16,'roof')
        for end in (-1,1):
            transform=lambda v:Vector((v.x,-end*v.y,v.z))
            window(x,y,eave+.78,1.25,.66,True)
            transform=lambda v:v
    for i in range(bays+1):
        x=(i-bays/2)*(w-.51)/bays
        box(x,y-.11,(base+eave)/2,.4,.24,eave-base,'stone')
        box(x+.16,y-.29,(base+eave)/2,.108,.108,eave-base,'iron')
        for k in range(-5,int(eave),2):box(x+.16,y-.28,k,.18,.17,.055,'iron')
    for i in range(bays):
        x=(i-(bays-1)/2)*step
        gate(x,y,{39:-8.62+(x+30)*.0595,458:-8.02,459:-5.16}[lot]-.15)
    count=5 if lot==458 else bays*3
    for i in range(count):
        x=(i-(count-1)/2)*w/count
        if (i!=2 if lot==458 else i%3!=1):
            height=-7.02+(x+30)*.0595 if lot==39 else plinth-1.42
            window(x,y,height,1.86,1.15,True)
        if lot==458:window(x,y,-1.62,1.42,1.7)
        for k in range(2 if lot!=459 else 1):
            window(x,y,eave-2.2-k*3.58,1.42,2 if lot==458 else 1.64,k==1)
    # Secondary elevations have shallower, protected openings above the hill.
    for side in (-1,1):
        transform=lambda v:Vector((-side*v.y,side*v.x,v.z))
        for i in range(5):window((i-2)*d/5,-w/2,eave-2.24,1.37,1.76,True)
    transform=lambda v:Vector((-v.x,-v.y,v.z))
    for i in range(int(w/4)):
        window((i-(int(w/4)-1)/2)*4,y,eave-2.15,1.52,1.48,True)
    transform=lambda v:v
    start_letters=len(V)
    if lot==458:
        for x in (-10.9,-6.9,-2.85,2.85,6.9,10.9):
            box(x,y-.07,2.48,.43,.18,11.63,'stone')
            for h in (-3.15,7.86):
                box(x,y-.12,h,.74,.28,.32,'stone')
        for h in (.18,.39):box(0,y-.12,h,w,.26,.12,'stone')
    sign(word,span,eave+rise+.87,y+2.35,letter)
    name=f'SM_Cellars{lot}'
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(V,[],F)
    for m in materials.values():mesh.materials.append(m)
    for p,i in zip(mesh.polygons,M):p.material_index=i
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if start_letters<=v.index<start_letters+letter_count],dist=.0001)
    caps=[f for f in bm.faces if all(start_letters<=v.index<start_letters+letter_count for v in f.verts)]
    bm.normal_update()
    bmesh.ops.beautify_fill(bm,faces=caps,edges=list({e for f in caps for e in f.edges if e.is_manifold and e.calc_face_angle()<.001}))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv=mesh.uv_layers.new(name='Metric')
    for p in mesh.polygons:
        n=p.normal
        t=Vector((0,0,1)).cross(n).normalized() if abs(n.z)<.9 else Vector((1,0,0))
        b=n.cross(t).normalized()
        t=b.cross(n)
        scale=list(scales.values())[p.material_index]
        for j in p.loop_indices:
            v=mesh.vertices[mesh.loops[j].vertex_index].co
            uv.data[j].uv=(v.dot(t)/scale,v.dot(b)/scale)
    assert max(abs(v.x) for v in V)<W/2 and max(abs(v.y) for v in V)<D/2
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(HERE/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',
                             mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,path_mode='STRIP')
    obj.location.x={39:-50,458:0,459:31}[lot]
    report[lot]=dict(name=word,triangles=len(mesh.loop_triangles),width=w,depth=d,base=base,eave=eave,
                     letter_bottom=eave+rise+.87,letter_height=letter)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Cellars.blend'))
bpy.ops.wm.open_mainfile(filepath=str(HERE/'Cellars.blend'))
assert len([i for i in bpy.data.images if i.packed_file])==24
for lot,row in report.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(HERE/f'SM_Cellars{lot}.fbx'),use_image_search=False)
    mesh=bpy.context.selected_objects[0].data
    assert len(mesh.polygons)==row['triangles'] and len(mesh.materials)==8 and mesh.uv_layers
    print(lot,row,'degenerate',sum(p.area<1e-9 for p in mesh.polygons))
(HERE/'lots.json').write_text(json.dumps(report,indent=2)+'\n')

