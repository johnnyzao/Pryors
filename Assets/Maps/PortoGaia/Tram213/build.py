"""Blender 4.5. Seven windows, shared trims, handcrafted reduction levels. Dimensions in cm."""
import bpy as b
from math import sin,cos,pi
from pathlib import Path
here=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
mat=b.data.materials.new('Tram213')
mat.use_nodes=True
nodes=mat.node_tree.nodes
bs=nodes.get('Principled BSDF')
def link(a,k,c,i):
    mat.node_tree.links.new(a.outputs[k],c.inputs[i])
for j,key in enumerate(('Color','Normal','ORM')):
    t=nodes.new('ShaderNodeTexImage'); t.location=(-800,-j*300)
    t.image=b.data.images.load(str(here/f'T_Tram213_{key}.png'))
    if j:t.image.colorspace_settings.name='Non-Color'
    if j==0:link(t,0,bs,'Base Color')
    if j==1:
        n=nodes.new('ShaderNodeNormalMap');n.location=(-380,-280)
        link(t,0,n,'Color');link(n,0,bs,'Normal')
    if j==2:
        n=nodes.new('ShaderNodeSeparateColor');n.location=(-380,-600)
        link(t,0,n,0);link(n,1,bs,'Roughness');link(n,2,bs,'Metallic')
def face(k,pts,uv=None):
    if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
    f.append(tuple(range(len(v),len(v)+len(pts))))
    v.extend(tuple(x*.01 for x in p) for p in pts)
    slots.append(int(k==16))
    k%=16
    u.extend([((k%4+.022+.956*s)/4,1-(k//4+.978-.956*t)/4) for s,t in uv])

from mathutils import Vector
glass=b.data.materials.new('ShopGlass')
glass.diffuse_color=(.17,.23,.26,.18)
def solid(k,a,g):
    for i in range(len(a)):
        face(k,[a[i-1],a[i],g[i],g[i-1]])
    for p in (a[::-1],g):
        face(k,p,[(.5+.5*cos(i*2*pi/len(p)),.5+.5*sin(i*2*pi/len(p))) for i in range(len(p))])

def box(k,x,y,z,w,d,h,angle=0):
    def layer(t):
        return [(x+i*cos(angle)-j*sin(angle),y+i*sin(angle)+j*cos(angle),t)
                for i,j in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
    solid(k,layer(z-h/2),layer(z+h/2))

def rod(k,a,g,r,n=8):
    a,g=Vector(a),Vector(g)
    axis=(g-a).normalized()
    right=axis.orthogonal().normalized()*r
    up=axis.cross(right)
    def ring(p):
        return [p+right*cos(i*2*pi/n)+up*sin(i*2*pi/n) for i in range(n)]
    solid(k,ring(a),ring(g))

def deck(k,z,h,x,y,corner):
    p=[(-x+corner,-y),(x-corner,-y),(x,-y+corner),(x,y-corner),
       (x-corner,y),(-x+corner,y),(-x,y-corner),(-x,-y+corner)]
    solid(k,[(i,j,z) for i,j in p],[(i,j,z+h) for i,j in p])

def panel(k,s,x,y,z,w,h):
    face(k,[(x*s,(y+i)*s,z+j) for i,j in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]])

for lod in range(3):
    f,v,u,slots=[],[],[],[]
    near=lod==0
    detail=lod<2
    deck(10,77,9,490,119,38)
    deck(0,86,79,490,119,38)
    deck(1,163,5,491,120,38)
    deck(1,277,9,493,122,40)
    for i in range(5 if detail else 2):
        t=i/(5 if detail else 2)
        deck(6,286+20*t,20/(5 if detail else 2),496-40*t*t,124-58*t*t,41)
    box(2,0,0,318,753,131,25)
    box(6,0,0,335,775,145,10)
    box(4,0,0,341,762,137,2)
    box(6,54,0,354,72,48,24)
    box(3,0,0,350,48,29,16)
    rod(3,(0,0,357),(-390,0,551),3.7)
    rod(4,(-390,-7,555),(-390,7,555),5)
    box(3,0,0,56,406,158,29)
    for s in (-1,1):
        # Flush rail heads and a short suspended contact wire on two return poles.
        box(3,0,s*74,0,1740,10,2.4)
        box(4,0,s*75.05,1.4,1740,6.6,.8)
        rod(6,(s*846,139,-2),(s*846,139,583),6.5)
        rod(3,(s*846,139,563),(s*846,-18,563),3)
        rod(3,(s*846,135,495),(s*846,48,563),2)
        rod(10,(s*846,0,559),(s*846,0,567),5)
        rod(3,(s*846,139,0),(s*846,139,49),11)
        # Motor truck, bearings, leaf springs and external brake linkage.
        for axle in (-112.5,112.5):
            n=(32,18,10)[lod]
            rod(4,(axle,71*s,43.7),(axle,81*s,43.7),41.9,n)
            rod(3,(axle,81*s,43.7),(axle,83*s,43.7),36,n)
            box(3,axle,s*94,44,35,22,32)
            rod(6,(axle,s*104,44),(axle,s*112,44),11,12)
            if near:
                for i in (-1,1):
                    for j in range(5):
                        rod(6,(axle+i*22,94*s,51+4*j),(axle+i*22,94*s,54+4*j),7)
                rod(4,(axle,s*112,44),(axle,s*114,44),5)
        box(6,0,s*92,46,305,11,12)
        if detail:
            rod(6,(-177,100*s,19),(177,100*s,19),2)
            for e in (-1,1):
                for i in range(3):
                    rod(6,(e*130,s*98,31+i*5),(e*220,s*98,68+i*4),2)
                rod(6,(e*170,s*99,18),(e*233,s*99,75),3)
        # Seven arched window bays, varnished sash and roof vents.
        for j in range(-3,4):
            x=84*j
            box(16 if detail else 11,x,s*114,222,84,1,109)
            box(2,x,s*117,239,84,5,5)
            box(2,x,s*117,171,84,6,6)
            if detail:
                for i in (-1,1):
                    rod(2,(x,s*117,274),(x+i*41,s*117,267),4.6,6)
                    box(2,x+i*37,s*117,220,4,5,98)
                box(1,x,s*117,275,84,7,6)
            if near:
                for i in (-1,1):
                    rod(9,(x+i*32,s*120,239),(x+i*32,s*122,239),1.6)
            box(11,x,s*66,318,72,2,14)
            if detail:
                box(5,x,s*70,124,43,82,12)
                box(5,x-21,s*70,147,8,82,49)
                box(6,x,s*70,103,10,18,34)
                if near:
                    rod(4,(x-21,s*34,173),(x-21,s*48,173),2)
                    box(2,x,s*28,119,44,3,11)
        for j in range(8):
            box(1,(j-3.5)*84,s*116,222,7,8,110)
        box(2,0,119*s,84,590,4,5)
        box(9,0,120*s,161,590,2,2)
        if detail:
            for j in (-1,1):box(2,j*92,119*s,123,1,1,73)
            for z in (108,113):box(9,0,s*120,z,32,1,1)
        for e in (-1,1):
            box(1,309*e,116*s,222,28,8,110)
            box(1,418*e,116*s,222,21,8,110)
            box(16 if detail else 11,441*e,115*s,222,27,2,107)
            box(1,451*e,116*s,222,6,8,110)
            box(1,470*e,99*s,222,55,7,110,-e*s*pi/4)
            box(2,365*e,s*120,123,84,4,83)
            for i in (-1,1):
                x=e*(365+i*21)
                box(16 if detail else 11,x,s*115,222,41,2,110)
                box(2,x,s*119,170,41,6,8)
                if detail:
                    box(15,x,s*122.3,124,31,1,57)
                    box(2,x,s*123,124,27,1,52)
                    rod(9,(x,s*125,173),(x,s*125,185),1.8)
            for x in (324,365,406):
                box(2,x*e,s*119,222,5,7,110)
            box(6,365*e,s*108,54,91,36,5)
            if detail:
                for i in (-1,1):
                    box(6,(365+i*44)*e,s*108,68,4,35,27)
                    rod(9,((365+i*48)*e,s*125,124),((365+i*48)*e,s*125,215),1.6)
                for i in range(5):box(4,365*e,s*(96+6*i),57,84,2,1)
        # Faceted end, central headlight, marker pair and number plates.
        box(16 if detail else 11,485*s,0,222,164,1,109,pi/2)
        for j in (-81,-29,29,81):box(2,s*487,j,222,7,6,110)
        box(4,491*s,0,87,3,164,10)
        box(3,491*s,0,263,7,68,23)
        panel(12,s,495,0,263,65,21)
        box(3,491*s,-67*s,263,7,24,26)
        panel(13,s,495,-67,263,23,24)
        panel(14,s,490.6,-55,145,29,14)
        rod(9,(s*489,0,122),(s*501,0,122),16,20)
        rod(7,(s*501,0,122),(s*503,0,122),12,16)
        for i in (-1,1):
            rod(8,(s*490,65*i,122),(s*494,65*i,122),5)
            box(3,474*s,i*61,51,7,6,50)
            if near:
                rod(6,(483*s,86*i,236),(483*s,139*i,236),1.5)
                box(3,483*s,139*i,226,4,12,23)
                box(4,480*s,139*i,226,3,10,20)
        for z in (23,34):box(3,s*475,0,z,9,151,6)
        if detail:
            box(3,s*454,30,125,34,41,78)
            rod(4,(s*454,30,163),(s*454,30,182),3)
            box(9,s*454,30,182,24,4,4)
            if near:
                for j in range(12):
                    def rim(i):return (s*455,-32+20*cos(i*pi/6),147+20*sin(i*pi/6))
                    rod(4,rim(j),rim(j+1),1.6,6)
                for j in (0,4,8):rod(4,(s*455,-32,147),rim(j),1.6,6)
    if near:
        for x in (-240,0,240):
            rod(9,(x,0,272),(x,0,278),14)
            for i in range(3):
                dx,dy=11*cos(i*2*pi/3),11*sin(i*2*pi/3)
                rod(7,(x+dx,dy,264),(x+dx,dy,273),4)
    rod(3,(-846,0,560),(846,0,560),.95,6)
    name='SM_Tram213'+(f'_LOD{lod}' if lod else '')
    mesh=b.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.update()
    assert not mesh.validate() and len(mesh.loops)==len(u)
    uv=mesh.uv_layers.new(name='Trim')
    for loop,coord in zip(uv.data,u):loop.uv=coord
    obj=b.data.objects.new(name,mesh)
    b.context.collection.objects.link(obj)
    mesh.materials.append(mat)
    if detail:mesh.materials.append(glass)
    for poly,slot in zip(mesh.polygons,slots):
        poly.material_index=slot
        assert poly.area>1e-10
    b.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    b.context.view_layer.objects.active=obj
    print(name,len(mesh.loop_triangles),obj.dimensions[:])
    b.ops.export_scene.fbx(filepath=str(here/(name+'.fbx')),use_selection=True,bake_anim=False,axis_forward='-Y',axis_up='Z',path_mode='RELATIVE')
    obj.hide_render=bool(lod)
    obj.hide_set(bool(lod))
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(here/'Tram213.blend'),relative_remap=True)

