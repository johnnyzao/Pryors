"""Build the three static meshes in Blender. Dimensions in metres, origin at water."""
import bpy, math, json, random
from mathutils import Vector as V
from pathlib import Path
from math import sin,cos,pi
P=Path(__file__).resolve().parent
W=P.parents[3]/'output/porto06-model'
bpy.ops.wm.read_factory_settings(use_empty=True)
mat=bpy.data.materials.new('M_Rabelo')
mat.use_nodes=True
tree=mat.node_tree
nodes=tree.nodes
link=tree.links.new
shader=nodes.get('Principled BSDF')
def node(name,x,y):
    n=nodes.new('ShaderNode'+name);n.location=(x,y);return n
for i,k in enumerate(['BC','ORM','N']):
    t=node('TexImage',-1050,390-i*395)
    t.image=bpy.data.images.load(str(P/f'T_Rabelo_{k}.png'))
    if i:t.image.colorspace_settings.name='Non-Color'
    t.image.pack()
    if not i:link(t.outputs[0],shader.inputs['Base Color'])
    elif i==1:
        s=node('SeparateColor',-650,0);link(t.outputs[0],s.inputs[0])
        link(s.outputs[1],shader.inputs['Roughness']);link(s.outputs[2],shader.inputs['Metallic'])
    else:
        s=node('RGBCurve',-650,-320);s.mapping.curves[1].points[0].location=(0,1);s.mapping.curves[1].points[1].location=(1,0);s.mapping.update()
        link(t.outputs[0],s.inputs['Color']);n=node('NormalMap',-260,-310);link(s.outputs[0],n.inputs[1]);link(n.outputs[0],shader.inputs['Normal'])
def face(points,k,u=0,v=0,w=None,h=None,reverse=False,uv=None):
    points=list(map(V,points))
    if w is None:w=(points[1]-points[0]).length/6
    if h is None:h=min(1,(points[-1]-points[0]).length/.65)
    if uv is None:uv=[(u,v),(u+w,v),(u+w,v+h),(u,v+h)][:len(points)]
    if reverse:points.reverse();uv=uv[::-1]
    faces.append(tuple(range(len(verts),len(verts)+len(points))))
    verts.extend(points);coords.extend([(a,1-(k+.043+.914*b)/8) for a,b in uv])
def sweep(rings,materials,caps=True):
    n=len(rings[0])
    offset=random.uniform(.057,.25) if materials==4 else random.random()
    for a,b in zip(rings,rings[1:]):
        step=(a[0]-b[0]).length/6
        for i in range(n):
            j=(i+1)%n
            v0,v1=i/n,(i+1)/n
            if materials==4:
                v0,v1=(i%4)/4,(i%4+1)/4
            face([a[i],a[j],b[j],b[i]],materials if isinstance(materials,int) else materials[i],uv=[(offset,v0),(offset,v1),(offset+step,v1),(offset+step,v0)])
        offset+=step
    if caps:
        for index in (0,-1):
            face(rings[index],materials if isinstance(materials,int) else materials[0],reverse=index==0,uv=[(.3+.055*cos(2*pi*i/n),.5+.45*sin(2*pi*i/n)) for i in range(n)])
def shaft(a,b,r,k=3,n=4,r2=None,depth=None,caps=True):
    a,b=V(a),V(b);d=(b-a).normalized()
    p=d.cross(V((0,0,1)) if abs(d.z)<.98 else V((0,1,0))).normalized()
    q=d.cross(p)
    if n==4:unit=[(-1,-1),(1,-1),(1,1),(-1,1)]
    else:unit=[(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]
    sweep([[o+p*rr*x+q*(depth or rr)*y for x,y in unit] for o,rr in [(a,r),(b,r2 or r)]],k,caps)
def width(x):return .093+1.79*(1-(abs(x)/8)**2.42)**.86
def rim(x):return .87+(.8 if x<0 else 1.18)*(x/8)**4
def hull():
    count=[32,20,12][lod]
    xs=[-8+16*i/count for i in range(count+1)]
    for s in (-1,1):
        for x,t in zip(xs,xs[1:]):
            def cross(z):
                y=s*width(z);h=rim(z);b=-.53+.88*(z/8)**4
                return [(z,0,b),(z,.72*y,b),(z,.92*y,.03+.72*(z/8)**4),(z,y,h-.265),(z,y,h-.045),(z,y,h),(z,y-s*.08,h),(z,y-s*.12,h-.18),(z,.86*y,.36+.7*(z/8)**4),(z,0,.36+.7*(z/8)**4)]
            a,b=cross(x),cross(t)
            for i,k in enumerate([0,0,0,1,0,2,3,3,2]):
                if i==8:
                    pts=[a[i],b[i],b[i+1],a[i+1]]
                    face(pts,k,reverse=s>0,uv=[(xx/6,abs(yy)/1.7) for xx,yy,zz in pts])
                else:face([a[i],b[i],b[i+1],a[i+1]],0 if i==3 and abs((x+t)*.5)>5.75 else k,u=x/6,w=(t-x)/6,reverse=s>0)
            if lod<2:
                for dz,r,k in [(-.269,.027,3),(-.012,.045,0)]:
                    shaft((x,s*width(x),rim(x)+dz),(t,s*width(t),rim(t)+dz),r,k,caps=False)
        if lod==0:
            for x in range(-6,7):
                shaft((x,s*.845*width(x),.33+.7*(x/8)**4),(x,s*(width(x)-.10),rim(x)-.03),.045,3)
    for s in (-1,1):
        shaft((s*7.89,0,.31),(s*8.09,0,rim(s*8)+.24),.135,0,r2=.11)
    for x in (-5.85,3.8,5.35,6.45):
        y=width(x)-.07
        shaft((x,-y,rim(x)-.09),(x,y,rim(x)-.09),.12,2,depth=.05)
def cask(x,y):
    n=[16,10,7][lod]
    z=.785+.70*(x/8)**4
    def ring(a,r):
        return [V((x+a,y+cos(i*2*pi/n)*r,z+sin(i*2*pi/n)*r)) for i in range(n)]
    sweep([ring(a,.414-.30*a*a) for a in ([-.53,-.34,0,.34,.53] if lod<2 else [-.53,0,.53])],4)
    for a in ([-.475,-.30,.30,.475] if lod==0 else [-.41,.41]):
        hoop=[ring(b,.423-.30*b*b) for b in [a-.024,a+.024]]
        if lod==0:hoop=[ring(a-.024,.393-.30*(a-.024)**2)]+hoop+[ring(a+.024,.393-.30*(a+.024)**2)]
        sweep(hoop,5,False)
    if lod==0:
        for s in (-1,1):
            sweep([ring(s*.528,.337),ring(s*.552,.337),ring(s*.552,.306),ring(s*.528,.306)],3,False)
        shaft((x,y,z+.402),(x,y,z+.428),.04,3,8)
def rig():
    shaft((1.85,0,.33),(1.60,0,9.5),.136,2,[12,8,6][lod],.073)
    shaft((1.77,-.13,7.56),(1.77,.13,7.56),.083,5,8)
    shaft((-2.5,-.145,7.23),(5.8,-.145,7.92),.072,2,8,.058)
    for s in (-1,1):
        for x in ([-2.8,-1.7,3.55] if lod<2 else [-2.8,3.55]):
            shaft((x,s*(width(x)-.035),rim(x)-.08),(1.63,0,8.64),.017 if lod<2 else .025,0,5,caps=False)
        shaft((s*7.9,0,rim(s*8)),(1.61,0,9.21),.021,6,5,caps=False)
        shaft((1.62,0,9.09),(1.65+4.08*s,-.145,7.575+.34*s),.016,6,5,caps=False)
        shaft((1.65+4.08*s,-.145,7.575+.34*s),(s*6.02,-width(6.02),rim(s*6.02)),.014,0,5,caps=False)
    if lod==0:
        for i in range(9):
            x=-2.2+i*.965
            shaft((x,-.145,7.255+i*.080),(x+.065,-.145,7.26+i*.080),.083,6,8)
        for z in [1.32,1.41,7.46,7.55,7.64,8.64,9.22]:
            x=1.85-.25*(z-.33)/9.17
            shaft((x,0,z),(x,0,z+.065),.153-z*.006,6,9)
        for s in (-1,1):
            for j in range(1,12):
                t=j*.053
                shaft((-2.8+4.43*t,s*width(-2.8)*(1-t),.8+7.84*t),(-1.7+3.33*t,s*width(-1.7)*(1-t),.8+7.84*t),.013,6,5,caps=False)
def helm():
    for s in (-1,1):
        y=s*.89
        for x in (-5.72,-4.23):
            shaft((x,y,.46),(x,y,2.63),.069)
            shaft((x,-.99,2.56),(x,.99,2.56),.072)
        shaft((-5.72,y,1.05),(-4.23,y,2.57),.052,2)
        shaft((-4.23,y+s*.09,1.05),(-5.72,y+s*.09,2.57),.052,2)
        shaft((-5.72,y,2.62),(-4.23,y,2.62),.068)
        if lod<2:
            for x in (-5.72,-4.23):shaft((x,y,2.62),(x,y,3.31),.039,2)
            shaft((-5.75,y,3.31),(-4.20,y,3.31),.043,3)
    for j in range(7):
        y=-.87+.29*j
        shaft((-6,y,2.72),(-3.99,y,2.72),.141,2,depth=.036)
    if lod<2:
        for y in (.31,.79):
            shaft((-3.05,y,.35),(-4.09,y,2.75),.041)
        for j in range(8):
            x=-3.14-.125*j;z=.56+.29*j
            shaft((x,.26,z),(x,.84,z),.045,2)
    shaft((-6.18,0,1.23),(-6.18,0,2.72),.083,3)
    shaft((-6.18,-.34,2.72),(-6.18,.34,2.72),.089,3)
    shaft((-3.42,0,4.52),(-9.55,0,.69),.078,2,9,.122)
    shaft((-9.48,0,.73),(-11,0,-.22),.082,3,4,.09,depth=.145)
    if lod<2:
        for i in range(4):
            x=-6.33+i*.077
            shaft((x,0,4.52+(x+3.42)*.625),(x+.062,0,4.56+(x+3.42)*.625),.132,6,8)
def export(lod):
    global verts,faces,coords
    verts=[];faces=[];coords=[];random.seed(31)
    hull();helm();rig()
    for x in [-2.91,-1.73,-.55,.63,2.68]:
        for y in (-.91,0,.91):
            if x!=-2.91 or y!=.91:cask(x,y)
    for y in (-1.18,-.64,-.27,.27,.64,1.18):
        shaft((-3.51,y,.43),(3.36,y,.43),.055,3)
    name='SM_Rabelo'+('' if not lod else '_LOD'+str(lod))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for loop,pair in zip(uv.data,coords):loop.uv=pair
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=.00005);bpy.ops.mesh.quads_convert_to_tris(quad_method='BEAUTY',ngon_method='BEAUTY');bpy.ops.object.mode_set(mode='OBJECT')
    assert all(f.area>1e-8 for f in mesh.polygons)
    print(name,len(mesh.polygons),obj.dimensions[:],flush=True)
    bpy.ops.export_scene.fbx(filepath=str(P/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,add_leaf_bones=False,mesh_smooth_type='FACE',path_mode='STRIP')
    obj.hide_render=bool(lod);obj.hide_set(bool(lod))
for lod in range(3):export(lod)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Rabelo.blend'))
