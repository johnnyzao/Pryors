"""Build six small fixed clotheslines using the original V3 laundry trim sheet."""
from pathlib import Path
from math import sin,cos,pi
import bpy,json
from mathutils import Vector

HERE=Path(__file__).resolve().parent
ATLAS=HERE.parent/'Models'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('M_Laundry')
mat.use_nodes=True
nodes=mat.node_tree.nodes
link=mat.node_tree.links.new
shader=nodes.get('Principled BSDF')
for key,y in [('BaseColor',370),('Normal',-490),('ORM',-40)]:
    t=nodes.new('ShaderNodeTexImage')
    t.location=(-770,y)
    t.image=bpy.data.images.load(str(ATLAS/(key+'.png')))
    if key=='BaseColor':
        link(t.outputs[0],shader.inputs['Base Color'])
    else:
        t.image.colorspace_settings.name='Non-Color'
        if key=='Normal':
            node=nodes.new('ShaderNodeNormalMap')
            link(t.outputs[0],node.inputs['Color'])
            link(node.outputs[0],shader.inputs['Normal'])
        else:
            node=nodes.new('ShaderNodeSeparateColor')
            link(t.outputs[0],node.inputs[0])
            link(node.outputs[1],shader.inputs['Roughness'])
            link(node.outputs[2],shader.inputs['Metallic'])
        node.location=(-360,y)

# Mount, unloaded sag, items from left to right and spare pegs.
styles={
    'Denim':(True,.085,[(-.95,.49,.98,1,'jeans'),(-.25,.53,1.04,1,'jeans'),(.62,.85,.67,0,'tee')],[]),
    'Bath':(True,.123,[(-.79,.88,1.12,3,'towel'),(.08,.70,.85,2,'towel'),(.74,.46,.61,5,'towel')],[1.13]),
    'Briefs':(False,.061,[(-.94,.37,.25,0,'briefs'),(-.46,.39,.27,4,'boxers'),(.095,.41,.26,1,'briefs'),(.55,.14,.30,0,'sock'),(.76,.14,.28,0,'sock')],[1.17]),
    'Sparse':(False,.047,[(.15,.78,.62,5,'tee'),(.88,.39,.47,0,'towel')],[-1.09,-1.02,-.58]),
    'Pegs':(False,.022,[],[-1.22,-1.14,-1.045,-.53,.14,.225,.84,.91,1.19]),
    'Linen':(False,.101,[(-.92,.51,.49,2,'towel'),(.32,1.65,.91,0,'sheet')],[-.58])
}
square=[(0,0),(1,0),(1,1),(0,1)]
def face(ids,k,uv=square,smooth=False):
    if k<6:x,y,w,h=k%3*672,k//3*672,672,672
    else:x,y,w,h=[6,7,8,10,11].index(k)*408,1344,408,384
    F.append(ids)
    U.append([((x+12+(w-24)*u)/2048,1-(y+12+(h-24)*v)/2048) for u,v in uv])
    S.append(smooth)

def beam(a,b,width,k,depth=None,caps=True):
    a,b=Vector(a),Vector(b)
    d=(b-a).normalized()
    x=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((0,1,0))).normalized()
    y=d.cross(x)*(depth or width)/2
    x*=width/2
    i=len(V)
    for p in (a,b):V.extend([p-x-y,p+x-y,p+x+y,p-x+y])
    r=min(1.,max(.055,width/(b-a).length))
    for j in range(4):
        l=(j+1)%4
        face([i+j,i+l,i+4+l,i+4+j],k,[(0,0),(r,0),(r,1),(0,1)])
    if caps:
        face([i+3,i+2,i+1,i],k)
        face([i+4,i+5,i+6,i+7],k)

def level(x):
    return z-sag*(1-(x/1.30)**2)

def peg(x):
    h=level(x)
    slope=.21*sin(11*x+phase)
    for s in (-1,1):
        beam((x-.017*slope,y+s*.006,h-.019),(x+.062*slope,y+s*.018,h+.063),.017,7,.011)
    beam((x-.012+.02*slope,y,h+.018),(x+.012+.02*slope,y,h+.018),.026,10,.008)

def cloth(x0,w,h,k,kind,seed):
    rows=[(0,1),(.1,1),(.55,.99),(1,1)]
    count=8
    if kind=='sheet':count=16
    if kind=='tee':
        rows=[(0,.63),(.16,.94),(.24,1),(.30,.69),(.46,.66),(1,.68)]
        count=10
    if kind in ('jeans','boxers'):
        rows=[(0,1),(.07,1),(.29,.98),(.64,.94),(1,.86 if kind=='jeans' else .98)]
        count=10
    if kind=='briefs':rows=[(0,1),(.135,1),(.43,.88),(.67,.52),(1,.34)]
    if kind=='sock':rows=[(0,.61),(.51,.56),(.78,1),(1,.94)];count=4
    first=len(V)
    for j,(v,scale) in enumerate(rows):
        for i in range(count+1):
            u=i/count
            a=(u-.5)*scale
            if kind=='sock':a+=.38*v*v
            if kind=='briefs' and j==3:vlocal=v-.10*abs(2*u-1)
            else:vlocal=v
            curve=sin(4.6*pi*u+seed+v*.78)+.24*sin(9*pi*u+seed*.56-1.6*v)
            x=x0+w*a+.022*sin(seed+v)*v
            depth=min(.043,w*.062)*min(3.1*v,1)*curve+.016*sin(3*v+seed)*v
            height=level(x0+w*(u-.5)*rows[0][1])+.006-h*vlocal+min(.032,h*.044)*v*(sin(4*u+seed)+.28*curve)
            if kind=='tee' and j==0:height-=.046*max(0,1-abs(u-.5)*5)
            if kind=='sock' and j==3:height+=.023*(2*u-1)**2
            V.append((x,y+.006+depth,height))
            if i and j:
                if kind in ('jeans','boxers') and i==count//2+1 and j>2:continue
                q=len(V)-1
                prev=rows[j-1][0]
                face([q-count-2,q-count-1,q,q-1],k,[((i-1)/count,prev),(u,prev),(u,v),((i-1)/count,v)],True)
    if kind in ('jeans','boxers','briefs'):
        # Raised waist attached to the top edge, with the fabric trim's woven stripe.
        for i in range(count):
            q=len(V)
            for l in (i,i+1,i+count+2,i+count+1):
                p=V[first+l]
                V.append((p[0],p[1]+.0035,p[2]))
            face([q,q+1,q+2,q+3],2 if kind=='jeans' else k,[(i/count,.878),((i+1)/count,.878),((i+1)/count,.917),(i/count,.917)],True)
    for fraction in ([0] if kind=='sock' else [-.46,0,.46] if kind=='sheet' else [-.415,.415]):
        peg(x0+w*rows[0][1]*fraction)

kit={};normals={}
for index,(style,(rail,sag,items,spares)) in enumerate(styles.items()):
    V=[];F=[];U=[];S=[]
    phase=.86+index*1.72
    z=1.09 if rail else .30
    y=1.155 if rail else .62
    base=.8004 if rail else 0
    for x in (-1.30,1.30):
        beam((x,base,z-(.15 if rail else .38)),(x,base,z+.035),.062,6,.061)
        beam((x,base,z),(x,y+.03,z),.029,6)
        beam((x,base,z-(.112 if rail else .32)),(x,y-.08,z),.018,6,caps=False)
        beam((x,y-.018,z),(x,y+.018,z),.037,11)
        for offset in ((-.122,.012) if rail else (-.34,-.037)):
            beam((x,base+.029,z+offset),(x,base+.038,z+offset),.021,10)
    for i in range(8):
        x=-1.3+.325*i
        beam((x,y,level(x)),(x+.325,y,level(x+.325)),.009,8,caps=False)
    for i,item in enumerate(items):cloth(*item,phase+1.79*i)
    for x in spares:peg(x)
    name='Laundry'+style
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(V,[],F)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(mat)
    layer=mesh.uv_layers.new(name='UV0')
    for f,us,s in zip(mesh.polygons,U,S):
        f.use_smooth=s
        for l,p in zip(f.loop_indices,us):layer.data[l].uv=p
    mesh.calc_loop_triangles()
    data=[];ns=[]
    for tri in mesh.loop_triangles:
        assert tri.area>1e-9
        loops=list(tri.loops)[::-1]
        data.append(([[round(v,6) for v in mesh.vertices[mesh.loops[l].vertex_index].co] for l in loops],[[round(layer.data[l].uv.x,6),round(1-layer.data[l].uv.y,6)] for l in loops]))
        ns.append([[round(v,6) for v in mesh.corner_normals[l].vector] for l in loops])
    kit[name]=data
    normals[name]=ns
    obj.location=(3.1*(1-index%3),0,1.45*(1-index//3)-(.79 if rail else 0))
    print(name,len(data))
for stem,data in [('kit',kit),('normals',normals)]:
    (HERE/(stem+'.json')).write_text(json.dumps(data,separators=(',',':')))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Variants.blend'))
