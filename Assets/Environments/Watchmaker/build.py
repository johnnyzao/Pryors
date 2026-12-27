"""Blender 4.5 in background. All construction dimensions in TestZone centimetres.
The model pivot is at the centre of the estate. Each atlas retains its own original UVs.
"""
import bpy, math, sys, json, os, bmesh
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin, cos, pi, atan2, radians

D = Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(D))
import villa, upstairs
ROOT = D.parents[2]
RUN = ROOT/'output/legendary-house-01'
ENV = D.parent
FIRST = ENV/'Homes/First/tex'
OLD = ROOT/'output/bairro/primeira-casa/modelo/pecas'
STEEL = ENV/'Shared/SteelProps'
DOCK = ROOT/'Assets/Shared/Materials/Dock07'
(D/'fbx').mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
mats,info = {},{}
rect=json.loads((STEEL/'regions.json').read_text())
kitchen=json.loads((ENV/'Homes/pieces/HomeClock/regions.json').read_text())
house=json.loads((OLD.parent/'folhas/house_regions.json').read_text())
srgb,normal,orm="BaseColor","Normal","ORM"

def files(name):
    if name=="Tile": return [D/'tex'/f'{c}.png' for c in ('basecolor','normal','orm')]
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
    link(maps[0],b.inputs['Base Color'])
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

scales={'wall':300,'stone':80,'Tile':112,'glass':160,'Boards':275,'Plaster':285,'Shingle':190,'lamp':100,'ochre':55,'gate':200}
def uvmap(tag,points):
    size=1024
    if tag in scales: return tag,[(x/scales[tag],y/scales[tag]) for x,y in points]
    if tag.startswith('H_'): name='House'; spec=house[tag[2:]];size=2048
    elif tag.startswith('K_'): name='HomeKitchen'; spec=kitchen[tag[2:]];size=2048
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

def surface(t,x0,x1,y,z0,z1,back=False):
    p=[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)]
    face(t,p[::-1] if back else p)

def wall(y,sgn,x0,x1,z0,z1,ceramic=False):
    if x0>=x1 or z1<=z0: return
    t='Tile' if ceramic else 'wall'
    surface(t,x0,x1,y+sgn*.05,z0,z1,sgn>0)
    surface('Plaster',x0,x1,y-sgn*22,z0,z1,sgn<0)

def old(name,x,y,z,yaw=0,scl=(1,1,1)):
    """Bake a copy of a first-house piece into this room's batch, preserving the original UVs."""
    key=(name,lod)
    if key not in cache:
        src=OLD/name
        f=src/f'SM_{name}_LOD{lod}.glb'
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(f))
        raw=[]
        for o in set(bpy.data.objects)-before:
            if o.type=='MESH':
                uv=o.data.uv_layers[0].data
                for p in o.data.polygons:
                    raw.append(([o.matrix_world@o.data.vertices[v].co for v in p.vertices],[tuple(uv[i].uv) for i in p.loop_indices]))
            bpy.data.objects.remove(o,do_unlink=True)
        cache[key]=(json.loads((src/'prop.json').read_text())['family'][3:],raw)
    tag,polys=cache[key]
    m=Matrix.Translation((x,y,z)) @ Matrix.Rotation(radians(yaw),4,'Z') @ Matrix.Diagonal((-100*scl[0],100*scl[1],100*scl[2],1))
    for pp,uu in polys: face(tag,[m@v for v in pp[::-1]],uu[::-1],True)

def rooms():
    # Full-width reception with one 6.2 m opening into the rear gallery.
    box('Boards',1500,1100,4,2999,2199,8)
    for a,b in [(550,950),(1570,2978)]:
        box('Plaster',(a+b)/2,1111,207.5,b-a,22,399,skip='tu')
        for s in (-1,1):box('walnut',(a+b)/2,1111+s*12,15,b-a,2.2,14)
    box('Plaster',1260,1111,370,620,22,74,skip='wet')
    for s in (-1,1):
        box('walnut',1260+s*314,1111,169,12,30,322)
        box('wood',1260+s*322,1111,169,7,33,322)
        box('brass',1260+s*315,1111,31,16,34,8)
    box('walnut',1260,1111,333,656,34,14)
    for a,b in [(1122,1450),(1900,2178)]:
        box('Plaster',851,(a+b)*.5,207.5,22,b-a,399,skip='tu')
        for x in (839,863):box('walnut',x,(a+b)*.5,15,2,b-a,14)
    box('Plaster',851,1675,370,22,450,74)
    for y in (1446,1904):box('walnut',851,y,170,33,11,324)
    box('walnut',851,1675,333,35,482,14)
    for y,x in [(23,1500),(2177,2170)]:
        for s in (-1,1):box('walnut',x+104*s,y,155.5,12,5,295)
        box('walnut',x,y,308,220,5,10)
        for a,b in [(22,x-109),(x+109,2978)]:box('walnut',(a+b)/2,y,15,b-a,2.4,14)
    for x in (23,2977):box('walnut',x,1100,15,2,2156,14)
    for x,y in [(1000,670),(2080,615),(2612,480),(412,1668),(1300,1668),(2270,1668)]:
        old('OldLamp',x,y,407,90,(.96,.96,.8))
    # Salon and watch bench. Keep a wide route along the full entrance front.
    old('OldRug',2050,593,8.2,90,(1.36,1.35,1))
    old('OldRug',1015,672,8.2,0,(1.08,1.1,1))
    old('OldDoormat',1500,121,8.25,-90,(1.35,1.3,1))
    old('OldChair',2448,165,8,-122)
    old('OldSwitch',1646,22,131,90)
    old('OldSwitch',1630,1122,128,90)
    old('OldSocket',2346,1100,42,-90)
    old('OldSocket',2977,1267,47,180)
    old('OldBoxOpen',923,2060,8,1)
    old('OldBag',2871,1250,8,-74)
    old('OldNewsFolded',1920,1634,8.15,27)
    old('OldNotes',1200,1548,8.15,124)
    old('OldNewsOpen',1940,812,8.2,23)
    old('OldBottle',2565,970,8,0)
    old('OldCanFlat',2536,948,8,25)
    old('OldMug',2601,72,84,38)
    old('OldNotes',1724,1067,98.1,-82)
    old('OldNewsFolded',1702,1072,98.3,112)
    old('OldNewsFolded',706,1148,98.3,22)
    old('OldLaptop',2570,2116,84.1,-87)
    old('OldChair',2688,1990,8,66)
    old('OldMug',2502,2108,84,0)
    # Freestanding reading tables and a sideboard leave open loops around the lounge.
    def table(x,y,w,d,h):
        box('walnut',x,y,8+h-3,w,d,6)
        box('wood',x,y,8+h-10,w-10,d-10,8)
        for a in (-1,1):
            for b in (-1,1):
                u=x+a*(w/2-9);v=y+b*(d/2-9)
                box('walnut',u,v,8+(h-9)*.5,9,9,h-9)
                if not lod:box('brass',u,v,10,9.3,9.3,4)
    table(1010,680,148,90,44)
    old('OldNewsOpen',1014,682,52.1,13)
    old('OldMug',958,663,52.1,55)
    table(2120,620,184,100,44)
    old('OldNotes',2076,636,52.2,-26)
    old('OldBottle',2170,604,52.1,20)
    old('OldMug',2148,632,52.1,60)
    # Family dining room with six full-sized chairs.
    table(1520,1630,358,126,78)
    old('OldRug',1520,1630,8.12,0,(1.25,1.22,.55))
    for x in (1400,1520,1640):
        for s in (-1,1):
            old('OldChair',x,1630+s*112,8,-s*90)
            beam('K_ceramic',(x,1630+s*41,86),(x,1630+s*41,87.6),13,18)
            old('OldMug',x+26,1630+s*37,86.2,25)
    old('OldBottle',1508,1633,86,52)
    old('OldBottle',1539,1632,86,-20)
    for x in (1435,1700):old('OldKitchen',x,2176,8,-90)
    old('OldMug',1438,2143,98,36)
    old('OldBottle',1761,2156,98,60)
    # The former packing room has become a long workshop. Benches at the edges frame the walkway.
    for y in (1430,1900):
        table(118,y,110,310,82)
        box('p_green',118,y,90.34,81,172,.65)
        for j in range(3):
            old('OldBoxShut',92,y+97*(j-1),90.7,3*j,(.72,.72,.72))
        old('OldChair',238,y,8,172)
    for y in (1280,1840):
        table(2894,y+86,92,286,82)
        old('OldBoxOpen',2895,y,90,4)
        old('OldBoxShut',2884,y+86,90,13)
        old('OldNotes',2893,y+156,90.2,24)
    old('OldRug',2430,1587,8.1,-7,(1.06,1.02,.58))
    for i in range(3):
        old('OldBoxShut',2770+i*54,921,8,i*5)
    # Reuse the detailed loupe bench and case stand at their original object scale.
    # Mat, articulated magnifier, timing movement, tweezers and two tobacco tins.
    box('p_green',2548,72,84.25,69,39,.45)
    beam('black',(2504,50,84),(2504,50,86),10,16)
    for x in (2502,2506):
        beam('black',(x,50,86),(x-4,58,125),.95)
        beam('black',(x-4,58,125),(x+22,69,134),.95)
    beam('steel',(2496,58,125),(2504,58,125),3,10)
    beam('black',(2525,69,134),(2530,69,125),2)
    if lod<2:
        for i in range(18):
            def ring(a):return (2540+10*cos(a),69+10*sin(a),125-cos(a)*3)
            beam('black',ring(i*pi/9),ring((i+1)*pi/9),1.8,5,False)
        for x,y,r in [(2542,73,3.8),(2561,64,2.3),(2565,78,2.9)]:
            beam('brass',(x,y,84.5),(x,y,85.5),r,16)
            beam('dark',(x,y,85.5),(x,y,85.7),r*.68,12)
            beam('brass',(x,y,85.7),(x,y,86),r*.26,8)
        for i in (-1,1):beam('steel',(2524,84,84.8),(2538,83+i*1.6,84.8),.35)
    # Tall standing work table with open middle reserved for the watch case.
    box('walnut',2938,540,87.6,68,112,4.8)
    for x in (2909,2967):
        for y in (490,590): box('walnut',x,y,46.6,6,6,77.2)
        box('wood',x,540,80,4,100,11)
        box('walnut',x,540,22,4,100,5)
    for y in (490,590):box('wood',2938,y,80,58,4,11)
    old('OldNotes',2942,503,90.2,32,(.83,.83,1))
    old('OldMug',2956,578,90,90)
    # Pendulum regulator and a pair of different-sized clock faces.
    box('walnut',1654,1092,178,42,12,75)
    box('dark',1654,1085,163,32,3,33)
    box('brass',1654,1083,167,1,1,24)
    beam('brass',(1654,1084,155),(1654,1081,155),7,18)
    for x,z,r,trim in [(1654,195,17,'brass'),(1711,223,24,'walnut'),(1752,177,17,'steel')]:
        y=1086 if x==1654 else 1099.9
        n=32 if not lod else 20
        beam(trim,(x,y,z),(x,y-6,z),r,n)
        beam('black',(x,y-6,z),(x,y-6.8,z),r*.91,n)
        q=[(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]
        face('K_clock',[(x+u*r*.87,y-7,z+v*r*.87) for u,v in q],q)
    villa.stairs(globals())
    upstairs.furnish(globals())

def assemble(name):
    verts,polys,coords,slots,idx=[],[],[],[],[]
    for tag,ps,uv in F:
        if tag not in slots:slots.append(tag)
        idx.append(slots.index(tag))
        ids=list(range(len(verts),len(verts)+len(ps)))
        verts.extend([(-(x-1500)*.01,(y-1100)*.01,z*.01) for x,y,z in ps])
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

cache={}
full=[]
for lod in range(3):
    F=[]
    villa.build(globals())
    for part in ('House','Rooms'):
        if part=='Rooms':
            F=[];rooms()
        obj=assemble(f'SM_Watchmaker{part}_LOD{lod}')
        if lod: obj.hide_render=True;obj.hide_set(True)
        else: full.append(obj)
bpy.ops.object.select_all(action='DESELECT')
for ob in full: ob.select_set(True)
bpy.context.view_layer.objects.active=full[0]
bpy.ops.export_scene.gltf(filepath=str(D/'Watchmaker.glb'),use_selection=True,export_tangents=True,export_vertex_color='NONE')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Watchmaker.blend'))
(D/'mesh.json').write_text(json.dumps(info,indent=2))
print('WATCHMAKER BUILD PASS',info)


