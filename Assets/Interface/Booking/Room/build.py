"""Blender 4.5. Fixed apparatus and fittings in booking-room centimetres."""
import bpy, math, json
from pathlib import Path
from mathutils import Vector as V
from math import sin, cos, pi
D=Path(__file__).resolve().parent
A=D.parents[2]
S=A/'Environments/Shared/SteelProps'
R=json.loads((S/'regions.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(path):
    m=bpy.data.materials.new(path.stem)
    m.use_nodes=True
    t=m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(path))
    m.node_tree.links.new(t.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs[0])
    return m
steel=material(S/'T_SteelProps_BaseColor.png')
def world(p):return V((p[0],-p[1],p[2]))*.01
def face(points,colour):
    start=len(verts)
    verts.extend(world(V(p)+offset) for p in reversed(points))
    faces.append(list(range(start,len(verts))))
    colours.append(colour)
def box(p,d,c):
    x,y,z=p
    a,b,h=[s/2 for s in d]
    v=[(x+i*a,y+j*b,z+k*h) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for f in [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]:
        face([v[j] for j in f],c)
def spin(p,axis,profile,c,n=12):
    w=V(axis).normalized()
    u=w.orthogonal().normalized()
    v=w.cross(u)
    count=max(4,n//(1,2,3)[lod])
    ring=None
    for z,r in profile:
        new=[V(p)+w*z+r*(cos(i*2*pi/count)*u+sin(i*2*pi/count)*v) for i in range(count)]
        if ring is not None:
            for i in range(count):
                q=[ring[i-1],ring[i],new[i],new[i-1]]
                if (q[0]-q[1]).length<.0001:q.pop(0)
                elif (q[2]-q[3]).length<.0001:q.pop()
                face(q,c)
        ring=new
def tube(a,b,r,c='black',n=8):
    axis=V(b)-V(a)
    spin(a,axis,[(0,r),(axis.length,r)],c,n)
def wire(points,r=.45,c='black'):
    for a,b in zip(points,points[1:]):tube(a,b,r,c,6)
def kit():
    global offset
    offset=V((146,0,0))
    # The tripod carries a geared column, quick release and shoe-mounted flash.
    for i in range(3):
        q=2*pi*i/3
        def leg(r,z):return (-36+r*cos(q),185+r*sin(q),z)
        tube(leg(2,136),leg(32,1),1.25)
        if lod<2:
            tube(leg(2,136),leg(16,73),1.73,'p_char')
            tube(leg(16,73),leg(17,68.5),2,'steel')
            tube(leg(0,89),leg(21,50.5),.68,'steel')
        if not lod:spin(leg(32,0),(0,0,1),[(0,2.4),(1,2.4),(4,1.55)],'black',8)
    spin((-36,185,0),(0,0,1),[(87,2),(132,2),(132,5),(138,5),(138,3),(144,3),(144,5),(146,5)],'p_char')
    box((-36,185,147),(15,10,2),'black')
    tube((-36,185,143),(-29,205,133),1)
    box((-36,185,161.5),(4,4,8),'black')
    box((-36,185,170),(15,9,10),'p_char')
    box((-36,180.3,170),(13,.55,8),'steel')
    box((-36,179.9,170),(12,.35,7),'p_white')
    if not lod:
        for i in range(6):box((-36,179.66,167.5+i),(12,.14,.13),'light')
        box((-36,189.6,170),(10,.3,4),'screen')
        for x in (-40,-38,-36):box((x,189.8,166.5),(1,.5,.5),'steel')
    wire([(-29,186,169),(-24,187,167),(-22,188,157),(-23,189,147),(-27,189,143),(-31,188,145),(-31,187,152)],.3)
    offset=V((247,-14,0))
    # Silver return lip and enamel shell, socket, bulb, tilting support and flex.
    p=(-101,126,211)
    w=V((-146,-112,-66)).normalized()
    spin(p,w,[(-22,0),(-22,6),(-10,6),(-7,11),(0,17),(8,21),(9,21)],'p_char',32)
    spin(p,w,[(9,21),(9,20.2),(1,16),(-6,10),(-9,5),(-9,0)],'steel',32)
    spin(p,w,[(-9,4),(-4,4),(-3,3),(1,5),(5,4),(7,0)],'p_white',16)
    spin((-101,126,0),(0,0,1),[(0,24),(2,24),(4,17),(5,2.4),(105,2.4),(106,1.6),(196,1.6)],'p_char',24)
    if lod<2:
        for h in (100,188):tube((-101,126,h),(-101,126,h+5),3,'steel')
        for i in (-1,1):
            wire([(-101,126,193),(-101+14*i,126+11*i,193),(-101+14*i,126+11*i,211),p],1.2,'steel')
    wire([V(p)-22*w,(-79,147,211),(-81,149,186),(-91,137,138),(-98,126,100),(-96,126,38),(-82,128,4),(-76,129,.6),(-39,140,.6),(-16,138,.6),(-6,135,3),(-6,135,32)],.58)
    offset=V((-226,-25,0))
    # Cup, dark residue, rolled rim, handle. Ink pad and lid.
    spin((136,202,76),(0,0,1),[(0,3.3),(.4,3.65),(9,4.35),(9.3,4.25),(9.3,3.9),(1,3.3)],'p_cream',20)
    spin((136,202,76),(0,0,1),[(2,3.42),(2,0)],'walnut',20)
    if not lod:spin((136,202,76),(0,0,1),[(6.3,3.66),(6.1,3.66)],'walnut',20)
    wire([(140,202,83),(142.8,202,83),(143.6,202,81),(143,202,79),(139.6,202,78)],.65,'p_cream')
    box((118,217,76.8),(13,9,1.6),'p_char')
    box((118,217,77.7),(11.8,7.8,.4),'velvet')
    box((118,207.8,76.4),(13,9,.8),'black')
    if lod<2:box((118,207.8,76.9),(11.8,7.8,.25),'p_navy')
    offset=V((0,0,0))
    # Skirting, wall service run, junctions and a shielded edge light.
    box((40,-55,4),(410,1.6,8),'p_char')
    box((244,172,5),(2,454,10),'p_char')
    tube((-165,-53.8,16),(245,-53.8,16),1.1,'steel')
    for x in (-132,118):
        box((x,-53,16),(10,6,10),'p_char')
        tube((x,-53.8,21),(x,-53.8,281),1,'steel')
        if lod<2:
            for z in (35,96,173,246):box((x,-53.7,z),(4,3,1.6),'p_char')
    box((-132,-53,123),(10,6,14),'p_char')
    box((-132,-49.5,123),(5,1.8,7),'p_cream')
    box((242,121,32),(6,11,11),'p_char')
    tube((242,121,37),(242,121,281),1,'steel')
    # Heavy mullions and window sash.
    for y in range(-30,211,40):
        box((-164,y,151),(4,2.4,250),'p_char')
    for z in range(26,277,50):box((-164,90,z),(4.1,240,2.5),'black')
    box((-152,-30,155),(8,9,250),'p_char')
    for z in range(46,275,37):
        tube((-148,-30,z),(-146.8,-30,z),1.25,'brass')
        box((-146.7,-30,z),(.3,1.7,1.7),'steel')
    # Locked wire property cupboard, solid rear, angle rails and shelves.
    box((173,-53,123),(82,2,122),'p_char')
    for x in (132,214):
        box((x,-36,123),(2,36,124),'p_char')
        box((x,-17,123),(3,3,124),'black')
    for z in (62,101,142,184):box((173,-36,z),(82,36,2),'steel')
    for x in range(134,214,(4,8,12)[lod]):box((x,-16.6,123),(.38,.45,120),'p_char')
    for z in range(64,184,(4,8,12)[lod]):box((173,-16.2,z),(80,.45,.38),'black')
    box((135,-15,120),(4,3,6),'brass')
    wire([(134,-15,123),(134,-15,126),(136,-15,126),(136,-15,123)],.52,'steel')
    # Evidence tins with overhanging lids and recessed handles.
    for x,z in [(154,143),(193,143),(194,63)]:
        box((x,-35,z+10),(33,26,20),'p_grey')
        box((x,-35,z+20),(34,27,2),'steel')
        box((x,-21.5,z+11),(12,1,4),'black')
        box((x,-20.8,z+12),(11,.6,1.5),'steel')
    # Bench slats, channel frame and anchored feet.
    for i in range(7):box((173,-32+i*5.6,43),(124,5.1,3),'steel')
    for x in (122,224):
        box((x,-15,40),(4,41,4),'p_char')
        for y in (-30,0):
            box((x,y,19),(5,5,38),'steel')
            box((x,y,.6),(9,9,1.2),'p_char')
    box((173,-26,32),(102,3,4),'black')
    # Drain and folded stainless intake tray.
    box((70,53,.08),(72,9,.16),'black')
    for i in range(0,72,(2,4,6)[lod]):box((35+i,53,.2),(.8,9,.22),'steel')
    box((-32,188,76.45),(36,24,.9),'steel')
    for k in (-1,1):
        box((-32+k*17.6,188,79.7),(.8,24,6.1),'steel')
        box((-32,188+k*11.6,79.7),(35,.8,6.1),'steel')
    for i in range(3):box((-37,189,77.3+i*.72),(12,9,.75),'walnut' if i!=1 else 'ply')
    spin((-23,189,77),(0,0,1),[(0,2.4),(1.2,2.4),(1.2,0)],'steel',16)
    spin((-23,189,78.25),(0,0,1),[(0,2),(0,0)],'dial',16)
    for k in (-1,1):box((-23,189+k*5,77.4),(2.6,6,.9),'black')
    for x in (-126,126):
        for z in (83,221):
            tube((x,-56,z),(x,-55.4,z),.75,'steel')
            box((x,-55.39,z),(.75,.1,.18),'black')
for lod in range(3):
    verts,faces,colours=[],[],[]
    kit()
    name='SM_CustodyKit_L'+str(lod)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(steel)
    layer=mesh.uv_layers.new()
    for f,c in zip(mesh.polygons,colours):
        x,y,w,h=R[c]
        for j,k in enumerate(f.loop_indices):
            layer.data[k].uv=((x+2+(j in (1,2))*(w-4))/1024,1-(y+2+(j>=2)*(h-4))/1024)
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(D/(name+'.fbx')),use_selection=True,bake_anim=False,mesh_smooth_type='FACE')
    print(name,sum(len(f.vertices)-2 for f in mesh.polygons))
    ob.select_set(False)
    ob.hide_render=ob.hide_viewport=bool(lod)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Custody.blend'))


