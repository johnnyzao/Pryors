"""Make the walk-in electronics study in metres, Blender 4.5, the street is at -Y."""
from pathlib import Path
import bpy, sys, json, math, random, struct, os
from math import sin,cos,pi,radians
from mathutils import Vector,Matrix
D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
sys.path[:0]=[str(D/'stock'),str(D/'inside')]
sys.path.insert(0,str(D))
import inside,stock,stock_export
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
import tempfile
(D/'temp').mkdir(exist_ok=True)
tempfile.tempdir=str(D/'temp')
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.cycles.transparent_max_bounces=10
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Atlantic morning')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.78,1,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.82
inside.build()
rng=random.Random(236)
dock=R/'Assets/Shared/Materials/Dock07'
materials={}; scales={}; maps={}; boxes=[]
def mapset(key,src,scale=1,folder=dock):
    path=folder/src if folder==dock else folder
    if src=='Brick':
        paths=[str(path/f'brick_{f}.png') for f in ('BaseColor','Normal','ORM')]
    else: paths=[str(path/f'{src}_{f}.png') for f in ('basecolor','normal','orm')]
    m=bpy.data.materials.new('ES_'+key)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes['Principled BSDF']
    bs.location=(20,180)
    for i,p in enumerate(paths):
        t=nt.nodes.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(p,check_existing=True)
        t.location=(-800,500-i*335)
        if i: t.image.colorspace_settings.name='Non-Color'
        if i==0: nt.links.new(t.outputs[0],bs.inputs['Base Color'])
        if i==1:
            n=nt.nodes.new('ShaderNodeNormalMap');n.location=(-320,80)
            nt.links.new(t.outputs[0],n.inputs[1]);nt.links.new(n.outputs[0],bs.inputs['Normal'])
        if i==2:
            n=nt.nodes.new('ShaderNodeSeparateColor');n.location=(-320,-225)
            nt.links.new(t.outputs[0],n.inputs[0]);nt.links.new(n.outputs[1],bs.inputs['Roughness']);nt.links.new(n.outputs[2],bs.inputs['Metallic'])
            g=nt.nodes.new('ShaderNodeGroup');g.node_tree=bpy.data.node_groups['glTF Material Output']
            nt.links.new(n.outputs[0],g.inputs[0]);g.location=(0,-300)
    materials[key]=m;scales[key]=scale;maps[m.name]=paths
for k,s in [('wall',3),('stone',.8),('navy',1),('lamp',1),('ivory',1.5),('rubber',1),('steel',1),('glass',1.6),('gate',2),('sidewalk',2),('road',3)]:
    mapset(k,k,s)
for k,s in [('tile',1.2),('floor',2.4),('enamel',2)]:
    mapset(k,k,s,D/'tiles') if (D/'tiles'/f'{k}_orm.png').exists() else mapset(k,dict(tile='wall',floor='stone',enamel='navy')[k],s)
mapset('brick','Brick',2,D/'tiles')
def simple(key,color,rough=.45,alpha=1,em=0):
    m=bpy.data.materials.new('ES_'+key);m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Alpha'].default_value=alpha
    if alpha<1:m.surface_render_method='BLENDED'
    if em:
        bs.inputs['Emission Color'].default_value=(*color,1);bs.inputs['Emission Strength'].default_value=em
    materials[key]=m
simple('clear',(.20,.29,.34),.085,.085)
simple('screen',(.012,.017,.024),.16)
simple('tube',(1,.945,.82),.45,1,3)
simple('bone',(.77,.686,.565),.44)
simple('lens',(.39,.028,.012),.27)
# Batch geometry with real-scale planar UVs. Bucket 1 is the middle distance, 2 the street silhouette.
buckets={}
part='Storefront'
def face(key,verts,l=2,uv=None):
    if uv is None:
        normal=(Vector(verts[1])-Vector(verts[0])).cross(Vector(verts[2])-Vector(verts[0])).normalized()
        a=max(range(3),key=lambda i:abs(normal[i]))
        u,v=((1,2),(0,2),(0,1))[a]
        uv=[(p[u]/scales.get(key,1),p[v]/scales.get(key,1)) for p in verts]
    b=buckets.setdefault((part,key,l),[[],[],[]])
    b[1].append(tuple(range(len(b[0]),len(b[0])+len(verts))))
    b[0].extend(verts);b[2].extend(uv)
def box(k,x,y,z,w,d,h,l=2,rot=None):
    pts=[Vector((w*(i%2-.5),d*((i>>1)%2-.5),h*((i>>2)%2-.5))) for i in range(8)]
    if rot:
        M=Matrix.Rotation(rot[1],3,rot[0]);pts=[M@p for p in pts]
    pts=[tuple(p+Vector((x,y,z))) for p in pts]
    for f in ((0,1,5,4),(3,2,6,7),(1,3,7,5),(2,0,4,6),(4,5,7,6),(2,3,1,0)):
        face(k,[pts[i] for i in f],l)
def bar(k,a,b,r,l=1,n=7):
    a=Vector(a);b=Vector(b);t=(b-a).normalized()
    x=t.orthogonal().normalized()*r;y=t.cross(x)
    ring=[x*cos(i*2*pi/n)+y*sin(i*2*pi/n) for i in range(n)]
    for i,q in enumerate(ring):
        p=ring[i-1]
        face(k,[a+p,a+q,b+q,b+p],l,[(0,0),(r*2*pi/n,0),(r*2*pi/n,(b-a).length),(0,(b-a).length)])
def clash(x,y,z,w,d,h):
    boxes.append((x-w/2,y-d/2,z-h/2,x+w/2,y+d/2,z+h/2))
def slab(k,x,y,z,w,d,h):
    box(k,x,y,z,w,d,h)
    clash(x,y,z,w,d,h)
exec(compile((D/'shell.py').read_text(encoding='utf-8-sig'),'shell.py','exec'),globals())
# Export as material batches with one slot per surface.
for (group,k,l),(vs,fs,uvs) in buckets.items():
    me=bpy.data.meshes.new(group+' '+k)
    me.from_pydata(vs,[],fs);me.materials.append(materials[k])
    layer=me.uv_layers.new(name='UVMap')
    for loop,uv in zip(layer.data,uvs):loop.uv=uv
    ob=bpy.data.objects.new(group+' '+k,me);sc.collection.objects.link(ob)
    ob['last_lod']=l
for o in sc.objects:
    if o.type=='MESH' and o.get('last_lod') is None:
        o['last_lod']=0 if 'Stock_' in o.data.name or o.name.startswith(('Server','Camera','Repair','ServiceDesk_')) else 1
        if o.name.startswith('SM_Stock_'):o['last_lod']=1
        if o.active_material and o.active_material.name=='M_ShopGlass':
            o.data.materials[0]=materials['clear']
bpy.context.view_layer.update()
for lo in inside.COLLISIONS:boxes.append(lo)
def ue_box(q):
    a,b,c,d,e,f=q
    return [round(v*100,3) for v in [a,-e,c+.04,d,-b,f+.04]]
(D/'boxes.json').write_text(json.dumps(list(map(ue_box,boxes)),indent=1))
# Compact engine input. Unreal uses centimetres, +Y faces the street and texture origin is top left.
stock_export.export_products(sc,D,stock)
def export_native():
    from collections import defaultdict
    import gzip,array
    chunks=defaultdict(lambda:array.array('f'))
    for o in sc.objects:
        if o.type!='MESH' or o.get('native_case') or o.get('study_only') or o.get('goods'):continue
        me=o.data;me.calc_loop_triangles()
        uv=me.uv_layers.active.data
        m=o.matrix_world; normal=m.inverted().transposed().to_3x3()
        for t in me.loop_triangles:
            slot=me.materials[t.material_index].name
            buf=chunks[slot,int(o['last_lod'])]
            # A few small camera facets have contradictory corner normals in the source.
            face=t.normal
            use_face=slot=='M_Camera' and sum(face.dot(me.corner_normals[j].vector) for j in t.loops)<0
            for j in t.loops:
                x,y,z=m@me.vertices[me.loops[j].vertex_index].co
                nx,ny,nz=(normal@(face if use_face else me.corner_normals[j].vector)).normalized()
                u,v=uv[j].uv
                buf.extend((100*x,-100*y,4+100*z,nx,-ny,nz,u,1-v))
    chunks=dict(sorted(chunks.items()))
    with gzip.open(D/'shop.bin.gz','wb',compresslevel=2) as f:
        for buf in chunks.values():f.write(buf.tobytes())
    manifest=dict(batches=[[k,l,len(b)//24] for (k,l),b in chunks.items()],maps={k:[str(Path(p).relative_to(R).as_posix()) if not Path(p).is_relative_to(D) else "tiles/"+Path(p).name for p in paths] for k,paths in maps.items()})
    (D/'shop.json').write_text(json.dumps(manifest,indent=2))
    print('ES_DATA',sum(len(b)//24 for b in chunks.values()),'triangles',len(boxes),'collision boxes')
export_native()
# Replaceable condensed physical lettering for the offline scene only. In Unreal it comes from Sign().
font=bpy.data.curves.new('Shop name','FONT')
font.body='ELECTRONICS';font.align_x='CENTER';font.align_y='CENTER'
font.font=bpy.data.fonts.load(str(R/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
font.size=1.16;font.space_character=1.36
font.extrude=.016;font.resolution_u=3
name=bpy.data.objects.new('Translated sign proxy',font)
sc.collection.objects.link(name);name.location=SHOP_SIGN;name.rotation_euler.x=pi/2
name.data.materials.append(materials['bone'])
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=name;name.select_set(True)
bpy.ops.object.convert(target='MESH')
name=bpy.context.object
uv=name.data.uv_layers.new() if not name.data.uv_layers.active else name.data.uv_layers.active
for i,l in enumerate(name.data.loops):uv.data[i].uv=name.data.vertices[l.vertex_index].co.xy
def light(pos,power,size=1,kind='AREA',color=(1,.945,.86),target=None):
    data=bpy.data.lights.new('Light',kind);data.energy=power;data.color=color
    obj=bpy.data.objects.new('Study '+kind,data);sc.collection.objects.link(obj)
    obj.location=pos
    if kind=='AREA':data.shape='DISK';data.size=size
    if kind=='SUN':data.angle=.15
    if target:obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
for x in SHOP_LIGHTS_X:
    for y in SHOP_LIGHTS_Y:light((x,y,3.79),105,1.7)
light((-6,-6.8,8),3.1,kind='SUN',target=(0,0,0))
for pos in [(-4.59,1.647,1.445),(-6.039,11.96,1.155)]:light(pos,5,.25,color=(1,.71,.42))
cam=bpy.data.objects.new('Street',bpy.data.cameras.new('Street'));sc.collection.objects.link(cam);sc.camera=cam
cam.location=(-3.5,-36,2.6);cam.rotation_euler=(Vector((0,-12.48,5.2))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=28;cam.data.clip_start=.025
sc.render.resolution_x=1440;sc.render.resolution_y=810
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Electronics.blend'))
if '--native-only' not in sys.argv:
    bpy.ops.export_scene.gltf(filepath=str(D/'Electronics.glb'),export_tangents=True,export_yup=True,export_image_format='AUTO',export_cameras=False,export_lights=False)
print('ELECTRONICS BUILT')


