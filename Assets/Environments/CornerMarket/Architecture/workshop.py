"""Small Blender workshop for the market. Inputs use local UE centimetres."""
import bpy
import json
import math
import os
from collections import defaultdict
from mathutils import Vector
from pathlib import Path

HERE = Path(__file__).parent.resolve()
ROOT = HERE.parents[3]
SHARED = ROOT / 'Assets/Shared/Materials/Dock07'
TOWN = ROOT / 'Assets/Environments/Shared/Town'
HOME = ROOT / 'Assets/Environments/Homes/Brick/tex'
OUT = ROOT / 'output/corner-market-01/architecture'
OUT.mkdir(exist_ok=True, parents=True)
NAME = 'SM_CornerMarket'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 1.0

materials, specs, scales = {}, {}, {}
occlusion = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
occlusion.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')

def material(name, source=None, scale=100, tint=(1,1,1), emission=None, glass=False, unreal=None):
    entry = {'color': list(tint)}
    if source:
        if isinstance(source, str):
            paths = [SHARED/source/(source+'_'+k+'.png') for k in ('basecolor','normal','orm')]
        else:
            paths = list(source)
        assert all(p.is_file() for p in paths), paths
        entry.update({k:Path(os.path.relpath(v, HERE)).as_posix() for k,v in zip(('base','normal','orm'),paths)})
    mat = bpy.data.materials.new(name)
    materials[name] = mat
    specs[name] = entry
    scales[name] = scale
    mat.use_nodes = True
    mat.use_backface_culling = not glass
    tree = mat.node_tree
    def node(t,x,y):
        n = tree.nodes.new('ShaderNode'+t)
        n.location = x,y
        return n
    link = tree.links.new
    shader = tree.nodes.get('Principled BSDF')
    shader.location = 200,400
    tree.nodes.get('Material Output').location = 530,400
    shader.inputs['Base Color'].default_value = (*tint,1)
    if source:
        def image(path,y,raw):
            t = node('TexImage',-550,y)
            t.image = bpy.data.images.load(str(path),check_existing=True)
            if raw:
                t.image.colorspace_settings.name = 'Non-Color'
            return t.outputs[0]
        color = image(paths[0],550,False)
        if tuple(tint)!=(1,1,1):
            mul = node('Mix',-130,550)
            mul.data_type='RGBA'
            mul.blend_type='MULTIPLY'
            mul.inputs[0].default_value=1.0
            mul.inputs[7].default_value=(*tint,1)
            link(color,mul.inputs[6])
            color = mul.outputs[2]
        link(color,shader.inputs['Base Color'])
        n = node('NormalMap',-130,-220)
        link(image(paths[1],-220,True), n.inputs['Color'])
        link(n.outputs[0],shader.inputs['Normal'])
        split = node('SeparateColor',-130,170)
        link(image(paths[2],170,True), split.inputs[0])
        link(split.outputs[1],shader.inputs['Roughness'])
        link(split.outputs[2],shader.inputs['Metallic'])
        ao = node('Group',200,-400)
        ao.node_tree = occlusion
        link(split.outputs[0],ao.inputs[0])
    if emission:
        entry['emissive'] = list(emission)
        shader.inputs['Emission Color'].default_value=(*(e/max(emission) for e in emission),1)
        shader.inputs['Emission Strength'].default_value=max(emission)
    if glass:
        entry['glass'] = True
        shader.inputs['Roughness'].default_value=.125
        shader.inputs['Alpha'].default_value=.105
        mat.surface_render_method='BLENDED'
    if unreal:
        entry['unreal']=unreal
    return name

parts=defaultdict(list)
component='Shell'
solids=[]

def section(name):
    global component
    component=name

def convex(vertices,faces,mat,collision=None):
    """Orient the faces after the left-handed conversion. One UV projection per flat plane."""
    verts=[Vector((x*.01,-y*.01,z*.01)) for x,y,z in vertices]
    center=sum(verts, Vector())/len(verts)
    polygons=[]
    for ids in faces:
        a,b,c=(verts[i] for i in ids[:3])
        if (b-a).cross(c-a).dot(a-center)<0:
            ids=ids[::-1]
        polygons.append(ids)
    entry=(verts,polygons,mat)
    if collision:
        solids.append((collision,entry))
    else:
        parts[component].append(entry)

def extrude(a,b,mat,collision=None):
    k=len(a)
    caps=[tuple(range(k)),tuple(range(k,2*k))]
    sides=[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
    convex(a+b,caps+sides,mat,collision)

def block(mat,x0,x1,y0,y1,z0,z1,r=0,collision=None):
    x0,x1=sorted((x0,x1))
    y0,y1=sorted((y0,y1))
    z0,z1=sorted((z0,z1))
    assert min(x1-x0,y1-y0,z1-z0)>.001,(mat,x0,x1,y0,y1,z0,z1)
    if r:
        r=min(r,(y1-y0)*.35,(x1-x0)*.35)
        xy=[(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),
            (x1-r,y1),(x0+r,y1),(x0,y1-r),(x0,y0+r)]
    else:
        xy=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    extrude([(x,y,z0) for x,y in xy],[(x,y,z1) for x,y in xy],mat,collision)

def hull(label,*bounds):
    block(None,*bounds,collision=label)

def bar(mat,a,b,radius,n=8):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()*radius
    v=axis.cross(u)
    d=[u*math.cos(math.tau*i/n)+v*math.sin(math.tau*i/n) for i in range(n)]
    extrude([a+p for p in d],[b+p for p in d],mat)

def sloped(mat,x0,x1,y0,y1,z0,z1,thickness):
    def end(x):
        return [(x,y0,z0),(x,y1,z1),(x,y1,z1-thickness),(x,y0,z0-thickness)]
    extrude(end(x0),end(x1),mat)

def mesh(name,entries,materials_on=True):
    vertices, faces, slots = [],[],[]
    for verts,polys,mat in entries:
        base=len(vertices)
        vertices.extend(verts)
        faces.extend(tuple(i+base for i in p) for p in polys)
        slots.extend([mat]*len(polys))
    me=bpy.data.meshes.new(name)
    me.from_pydata(vertices,[],faces)
    me.update()
    assert not me.validate(verbose=True),name
    if materials_on:
        keys=list(dict.fromkeys(slots))
        for key in keys:
            me.materials.append(materials[key])
        layer=me.uv_layers.new(name='Surface')
        for face,key in zip(me.polygons,slots):
            face.material_index=keys.index(key)
            normal=face.normal
            assert face.area>1e-10,(name,key,face.index)
            if abs(normal.z)>.999:
                u=Vector((1,0,0))
            else:
                u=Vector((-normal.y,normal.x,0)).normalized()
            v=normal.cross(u)
            scale=100/scales[key]
            for i,j in zip(face.loop_indices,face.vertices):
                p=vertices[j]*scale
                layer.data[i].uv=(u.dot(p),v.dot(p))
    obj=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.context.view_layer.update()

def export(metadata):
    objects={k:mesh(k,v) for k,v in parts.items()}
    select(list(objects.values()))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Market.blend'),compress=True)
    visible=mesh(NAME,[p for group in parts.values() for p in group])
    unused=set(specs)-set(m.name for m in visible.data.materials)
    assert not unused,unused
    select([visible])
    triangulate=visible.modifiers.new(name='Triangulate',type='TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=triangulate.name)
    metadata.update({'materials':specs,'triangles':len(visible.data.polygons),
                     'slot_order':[m.name for m in visible.data.materials],
                     'modules':{k:len(o.data.loop_triangles) for k,o in objects.items()},
                     'projection_cm':scales})
    bpy.ops.export_scene.gltf(filepath=str(HERE/(NAME+'.glb')),export_format='GLB',use_selection=True,
                              export_tangents=True,export_yup=True,export_image_format='AUTO')
    ucx=[]
    metadata['collision']=[]
    metadata['boxes']=[]
    for i,(label,entry) in enumerate(solids):
        name=f'UCX_{NAME}_{i:02d}'
        ucx.append(mesh(name,[entry],False))
        metadata['collision'].append({'name':name,'label':label,
            'vertices_cm':[[round(x*100,3),round(-y*100,3),round(z*100,3)] for x,y,z in entry[0]]})
        if len(entry[0])==8:
            axes=list(zip(*metadata['collision'][-1]['vertices_cm']))
            metadata['boxes'].append([(min(a)+max(a))/2 for a in axes]+[max(a)-min(a) for a in axes])
    select([visible,*ucx])
    bpy.ops.export_scene.fbx(filepath=str(HERE/(NAME+'.fbx')),use_selection=True,object_types={'MESH'},
            use_mesh_modifiers=True,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,
            global_scale=1,axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,path_mode='RELATIVE')
    (HERE/'manifest.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    print(f"MARKET {metadata['triangles']} tris, {len(materials)} materials, {len(solids)} hulls")
