"""Blender 4.5 in background. All construction dimensions in TestZone centimetres.
The model pivot is at the centre of the estate. Each atlas retains its own original UVs.
"""
import bpy, sys, json, bmesh
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi

D = Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(D))

ROOT = D.parents[2]
ENV = D.parent
FIRST = ENV/'Homes/First/tex'
STEEL = ENV/'Shared/SteelProps'
DOCK = ROOT/'Assets/Shared/Materials/Dock07'
TOWN = ENV/'Shared/Town'
# Shared maps with a linear tint: lime render, woven cloth and fired clay. Keep in step with import_house.py.
TINTS = {'render':('wall',(1.,.85,.55)),'felt':('ochre',(.055,.33,.62)),'RoofTile':(None,(.63,.196,.084))}
(D/'fbx').mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
mats,info = {},{}
rect=json.loads((STEEL/'regions.json').read_text())
kitchen=json.loads((ENV/'Homes/pieces/HomeClock/regions.json').read_text())
srgb,normal,orm="BaseColor","Normal","ORM"

def files(name):
    if name=='RoofTile': return [TOWN/f'T_Town_RoofTile_{c}.png' for c in ('BaseColor','Normal','ORM')]
    if name in TINTS: name=TINTS[name][0]
    if name in ('stone','wall','lamp','glass','ochre','gate'):
        return [DOCK/name/f'{name}_{c}.png' for c in ('basecolor','normal','orm')]
    if name=="SteelProps": base=STEEL/'T_SteelProps'
    elif name=="HomeKitchen": base=ENV/'Homes/sheets/T_HomeKitchen'
    else: base=FIRST/('T_Old'+name)
    return [Path(str(base)+'_'+i+'.png') for i in (srgb,normal,orm)]

def material(name):
    if name in mats: return mats[name]
    m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
    mats[name]=m
    t=m.node_tree; link=t.links.new; node=t.nodes.new; b=t.nodes['Principled BSDF']
    maps=[]
    for i,f in enumerate(files(name)):
        n=node('ShaderNodeTexImage');n.location=(-800,300-320*i)
        n.image=bpy.data.images.load(str(f),check_existing=True)
        if i: n.image.colorspace_settings.name='Non-Color'
        maps.append(n.outputs[0])
    if name=='Marks':link(maps[0].node.outputs['Alpha'],b.inputs['Alpha']);m.surface_render_method='BLENDED'
    if name in TINTS:
        mix=node('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
        link(maps[0],mix.inputs[6]);mix.inputs[7].default_value=(*TINTS[name][1],1)
        link(mix.outputs[2],b.inputs['Base Color'])
    else: link(maps[0],b.inputs['Base Color'])
    n=node('ShaderNodeNormalMap');n.location=(-430,-60)
    link(maps[1],n.inputs[1]);link(n.outputs[0],b.inputs['Normal'])
    sep=node('ShaderNodeSeparateColor');sep.location=(-430,-350)
    link(maps[2],sep.inputs[0]);link(sep.outputs[1],b.inputs['Roughness']);link(sep.outputs[2],b.inputs['Metallic'])
    g=bpy.data.node_groups.get('glTF Material Output')
    if not g:
        g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
        g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    group=node('ShaderNodeGroup');group.node_tree=g;group.location=(0,-430);link(sep.outputs[0],group.inputs[0])
    return m

scales={'wall':300,'stone':80,'glass':160,'Boards':275,'Plaster':285,'Shingle':190,'lamp':100,'render':300,'felt':55,'RoofTile':200,'gate':200}
def uvmap(tag,points):
    size=1024
    if tag in scales: return tag,[(x/scales[tag],y/scales[tag]) for x,y in points]
    if tag.startswith('K_'): name='HomeKitchen'; spec=kitchen[tag[2:]];size=2048
    else: name='SteelProps';spec=rect[tag]
    x,y,w,h=spec
    a,b=zip(*points)
    def span(q,v):return (q-min(v))/max(.0001,max(v)-min(v))
    coords=[(span(u,a),span(v,b)) for u,v in points]
    if (max(b)-min(b)>max(a)-min(a))!=(h>w) and tag!='K_clock': coords=[(v,u) for u,v in coords]
    return name,[((x+2+u*(w-4))/1024,1-(y+h-2-v*(h-4))/size) for u,v in coords]

def face(tag,ps,uv=None,direct=False):
    if uv is None:
        p,q,r=[Vector(x) for x in ps[:3]]
        n=(q-p).cross(r-p);axis=max(range(3),key=lambda j:abs(n[j]))
        uv=[tuple(v[j] for j in range(3) if j!=axis) for v in ps]
    if not direct: tag,uv=uvmap(tag,uv)
    F.append((tag,ps,uv))

def box(t,x,y,z,w,d,h,turn=0,skip=''):
    pts=[(x+u*cos(turn)-v*sin(turn),y+u*sin(turn)+v*cos(turn),z+q) for q in (-h/2,h/2) for v in (-d/2,d/2) for u in (-w/2,w/2)]
    for k,ix in zip('fbwetu',[(0,1,5,4),(3,2,6,7),(2,0,4,6),(1,3,7,5),(4,5,7,6),(0,2,3,1)]):
        if k not in skip: face(t,[pts[i] for i in ix])

def beam(t,p,q,r,n=6,sides=True):
    p,q=Vector(p),Vector(q);v=(q-p).normalized()
    a=v.orthogonal().normalized()*r;b=v.cross(a)
    circle=[a*cos(i*2*pi/n)+b*sin(i*2*pi/n) for i in range(n)]
    for i,e in enumerate(circle):
        f=circle[i-1]
        face(t,[p+f,p+e,q+e,q+f],[(0,0),(r*6/n,0),(r*6/n,(q-p).length),(0,(q-p).length)])
    if sides:
        uv=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n)) for i in range(n)]
        face(t,[q+e for e in circle],uv)
        face(t,[p+e for e in circle[::-1]],uv[::-1])

def assemble(name):
    verts,polys,coords,slots,idx=[],[],[],[],[]
    for tag,ps,uv in F:
        if tag not in slots:slots.append(tag)
        idx.append(slots.index(tag))
        ids=list(range(len(verts),len(verts)+len(ps)))
        verts.extend([(-x*.01,y*.01,z*.01) for x,y,z in ps])
        polys.append(ids[::-1]);coords.extend(uv[::-1])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],polys)
    for tag in slots:mesh.materials.append(material(tag))
    mesh.polygons.foreach_set('material_index',idx)
    tex=mesh.uv_layers.new(name='UVMap')
    tex.data.foreach_set('uv',[x for p in coords for x in p])
    mesh.color_attributes.new('Screen','BYTE_COLOR','CORNER').data.foreach_set('color',[0.,0.,0.,1.]*len(coords))
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/f'{name}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')
    info[name]=dict(slots=slots,triangles=sum(len(v)-2 for v in polys))
    return obj
