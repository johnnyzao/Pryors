import bpy,json,math
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
P=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
m=bpy.data.materials.new("M_Laundry")
m.use_nodes=True
nodes=m.node_tree.nodes
link=m.node_tree.links.new
shader=nodes.get("Principled BSDF")
for f in ["BaseColor","Normal","ORM"]:
 t=nodes.new("ShaderNodeTexImage");t.image=bpy.data.images.load(str(P/(f+".png")));t.location=(-780,{"BaseColor":390,"Normal":-490,"ORM":-30}[f])
 if f!="BaseColor":t.image.colorspace_settings.name="Non-Color"
 if f=="BaseColor":link(t.outputs[0],shader.inputs["Base Color"])
 if f=="Normal":
  n=nodes.new("ShaderNodeNormalMap");n.location=(-330,-440);link(t.outputs[0],n.inputs[1]);link(n.outputs[0],shader.inputs["Normal"])
 if f=="ORM":
  n=nodes.new("ShaderNodeSeparateColor");n.location=(-330,-70);link(t.outputs[0],n.inputs[0]);link(n.outputs[1],shader.inputs["Roughness"]);link(n.outputs[2],shader.inputs["Metallic"])
def face(ids,k,uv=((0,0),(1,0),(1,1),(0,1)),smooth=False):
 if k<6:x0,y0,dx,dy=k%3*672,k//3*672,672,672
 elif k==9:x0,y0,dx,dy=0,1728,2048,320
 else:x0,y0,dx,dy=[6,7,8,10,11].index(k)*408,1344,408,384
 F.append(ids);U.append([((x0+12+(dx-24)*u)/2048,1-(y0+12+(dy-24)*v)/2048) for u,v in uv]);S.append(smooth)
def beam(a,b,w,k=6,depth=None):
 a,b=Vector(a),Vector(b);d=(b-a).normalized()
 x=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((0,1,0))).normalized()
 y=d.cross(x)*(depth or w)/2;x*=w/2
 i=len(V)
 for p in (a,b):V.extend([p-x-y,p+x-y,p+x+y,p-x+y])
 for q in range(4):
  extent=(w if q%2==0 else (depth or w))/(b-a).length
  trim=((0,0),(1,0),(1,1),(0,1))
  if k==9:
   trim=((.12,.04),(.12,.96),(.39,.96),(.39,.04))
  elif k in (6,8) and extent<.7:
   span=max(.045,extent)
   t0=.018 if q%2 else .942-span
   trim=((t0,0),(t0+span,0),(t0+span,1),(t0,1))
  face([i+q,i+(q+1)%4,i+4+(q+1)%4,i+4+q],k,trim)
 for q in ((3,2,1,0),(4,5,6,7)):face([i+l for l in q],k)
def collar(x,y,z,r,length,metal=10,sides=6):
 # Forward-facing rivets with a chamfer around the head.
 start=len(V)
 for dy,rad in ((0,r),(length,r*.78)):
  for l in range(sides):
   angle=2*pi*l/sides
   V.append((x+rad*cos(angle),y+dy,z+rad*sin(angle)))
 for l in range(sides):
  j=(l+1)%sides
  face([start+l,start+sides+l,start+sides+j,start+j],metal)
 face([start+sides+l for l in reversed(range(sides))],metal,[(.5+.45*cos(l*2*pi/sides),.5+.45*sin(l*2*pi/sides)) for l in reversed(range(sides))])
def peg(x,y,z,lean):
 # Two shaped wooden jaws with a groove at the line and a wider thumb end.
 def point(a,b,c):return (x+a+c*lean,y+b,z+c)
 for sign in (-1,1):
  start=len(V)
  for zz,inner,outer,width in [(-.022,.003,.010,.007),(-.012,.002,.013,.009),(.001,.006,.014,.009),(.009,.002,.014,.009),(.020,.007,.013,.009),(.028,.004,.014,.009),(.061,.012,.021,.008),(.066,.015,.020,.006)]:
   lo,hi=sorted([sign*inner,sign*outer])
   j=len(V)
   V.extend([point(-width,lo,zz),point(width,lo,zz),point(width,hi,zz),point(-width,hi,zz)])
   if j>start:
    for l in range(4):
     m=(l+1)%4
     face([j-4+l,j-4+m,j+m,j+l],7,[(0,t0),(1,t0),(1,(zz+.022)/.088),(0,(zz+.022)/.088)])
   t0=(zz+.022)/.088
  face([start+q for q in (3,2,1,0)],7);face([j+q for q in range(4)],7)
 # Two turns around the hinge; paired arms press on the outside faces.
 start=len(V)
 for i in range(17):
  a=i*pi/4
  for j in range(3):
   angle=j*2*pi/3
   rad=.0075+.00165*cos(angle)
   V.append(point(-.010+i*.00125+.00165*sin(angle),rad*cos(a),.019+rad*sin(a)))
  if i:
   for j in range(3):
    q=(j+1)%3;b=start+i*3
    face([b-3+j,b+j,b+q,b-3+q],10)
 for sign in (-1,1):
  a=point(sign*.010,sign*.007,.019);b=point(sign*.010,sign*.016,.035)
  beam(a,b,.0026,10);beam(b,point(-sign*.006,sign*.016,.035),.0026,10)
def balcony():
 # The original V3 slab remains in place. Wrap the visible edges in a drip profile.
 rings=[(-.024,.144),(.821,.144),(.831,.137),(.831,.017),(.826,.006),(.821,-.004),(.796,-.004),(.792,-.001),(.788,-.004),(-.024,-.004)]
 start=len(V)
 for x in (-1.564,1.564):
  for y,z0 in rings:V.append((x,y,z0))
 count=len(rings)
 for i in range(count-1):
  if i in (0,8):
   for j in range(5):
    q=len(V)
    for u,v in ((0,0),(1,0),(1,1),(0,1)):
     yf=rings[i][0]+(rings[i+1][0]-rings[i][0])*(j+v)/5
     V.append((-1.564+u*3.128,yf,rings[i][1]))
    face([q,q+1,q+2,q+3],9,[(0,.15),(1,.15),(1,.955),(0,.955)])
   continue
  if i==2:v0,v1=0,1
  else:v0,v1=.14,.84 if i in (0,8) else .25
  face([start+i,start+i+count,start+i+1+count,start+i+1],9,[(0,v0),(1,v0),(1,v1),(0,v1)])
 for side in (-1,1):
  x=side*1.565
  beam((x,-.024,.07),(x,.825,.07),.014,9,.149)
  for z0 in (.235,1.055):
   beam((side*1.476,-.014,z0),(side*1.476,.819,z0),.048,6,.056)
   if side==1:
    for n in range(-9,9):
     lo=-1.524 if n==-9 else n*.164
     hi=1.524 if n==8 else (n+1)*.164
     beam((lo,.8004,z0),(hi,.8004,z0),.055,6,.058)
  for zz in (.235,1.055):
   beam((side*1.476,.004,zz-.057),(side*1.476,.004,zz+.057),.088,11,.03)
   for off in (-.041,.041):collar(side*1.476,.019,zz+off,.009,.006)
 for i in range(-9,10):
  x=i*.164
  beam((x,.8004,.14),(x,.8004,1.081),.036,6,.045)
  beam((x,.8004,.144),(x,.8004,.177),.056,11,.059)
  for z0 in (.235,1.055):
   beam((x,.8004,z0-.033),(x,.8004,z0+.033),.052,11,.067)
   collar(x,.833,z0,.012,.008,10,6)
def line(x):return z-.087*(1-(x/1.3)**2)
def cloth(x0,w,h,k,kind,seed):
 N=24 if w>1 else 14
 shape=[(0,1),(.055,1),(.3,1),(.63,1),(1,1)]
 if kind=="tee":shape=[(0,.64),(.13,.87),(.21,1),(.28,.78),(.31,.66),(.5,.65),(1,.68)]
 if kind=="trousers":shape=[(0,1),(.085,1),(.30,.97),(.63,.94),(1,.92)]
 # A raised turned hem catches the light along the lower edge.
 shape.insert(-1,(.972,shape[-1][1]))
 i0=len(V)
 for j,(v,scale) in enumerate(shape):
  for i in range(N+1):
   u=i/N
   a=(u-.5)*scale
   if kind=="trousers" and j>=2:
    a+=(1 if u>.5 else -1)*.025*v
   x=x0+w*a+.025*sin(seed)*v
   curve=sin(u*5*pi+seed+v*.85)+.32*sin(u*9*pi+v*1.6)
   y=Y+(.046*curve+.027*sin(v*4+seed))*min(v*3.5,1)+.007
   if v==.972:y+=.005
   zz=line(x0+w*(u-.5)*shape[0][1])+.007-h*v+.048*v*(sin(4*u+seed)+.32*curve)
   if kind=="tee" and j==0:zz-=.052*max(0,1-abs(u-.5)*5)
   V.append((x,y,zz))
   if i and j:
    if kind=="trousers" and i==N//2+1 and j>2:continue
    q=len(V)-1;prev=shape[j-1][0]
    face([q-N-2,q-N-1,q,q-1],k,[((i-1)/N,prev),(u,prev),(u,v),((i-1)/N,v)],True)
 for pos in ([-.46,0,.46] if w>1.0 else [-.42,.42]):
  xx=x0+pos*w*shape[0][1];zz=line(xx)
  peg(xx,Y+.003,zz,.13*sin(seed+xx*5))
def rope(y,items):
 global Y
 Y=y
 for i in range(10):
  x=-1.3+.26*i
  beam((x,y,line(x)),(x+.26,y,line(x+.26)),.009,8)
 for i,t in enumerate(items):cloth(*t,i*1.67+y*4)
kit={};normals={}
for name in ("Estiva","Mouzinho","Miragaia"):
 V=[];F=[];U=[];S=[]
 rail=name=="Estiva";z=1.09 if rail else .30
 end=1.155 if rail else .82 if name=="Miragaia" else .62
 if rail:balcony()
 for x in (-1.30,1.30):
  base=.8004 if rail else 0
  beam((x,base,z-.15 if rail else z-.38),(x,base,z+.035),.062,6,.061)
  for dz in ((-.123,.013) if rail else (-.345,-.035)):
   collar(x,base+.029,z+dz,.014,.008)
  beam((x,base,z),(x,end+.03,z),.029)
  beam((x,end-.018,z),(x,end+.018,z),.037,11)
  collar(x,end+.018,z,.012,.006)
  beam((x,end-.08,z-.027),(x,end-.08,z+.018),.036,11,.04)
  beam((x,base,z-(.112 if rail else .32)),(x,end-.08,z),.018)
 if rail:rope(end,[(-.44,1.54,1.40,0,"sheet"),(.665,.48,.75,2,"towel"),(1.072,.246,.38,3,"towel")])
 elif name=="Mouzinho":rope(end,[(-.74,.47,.94,1,"trousers"),(-.01,.78,.70,4,"tee"),(.77,.49,.59,1,"towel")])
 else:
  rope(.60,[(-.695,.86,.90,3,"towel"),(.255,.74,.72,1,"tee"),(.937,.39,.61,2,"towel")])
  rope(end,[(-.925,.46,.54,5,"towel"),(-.34,.42,.46,0,"towel"),(.79,.71,.64,2,"tee")])
 name="Laundry"+name
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(V,[],F);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
 mesh.materials.append(m);uv=mesh.uv_layers.new(name="UV0")
 for f,us,s in zip(mesh.polygons,U,S):
  f.use_smooth=s
  for l,p in zip(f.loop_indices,us):uv.data[l].uv=p
 mesh.calc_loop_triangles()
 data=[];ns=[]
 for tri in mesh.loop_triangles:
  assert tri.area>1e-9,(name,tri.index)
  ls=list(tri.loops)[::-1]
  data.append(([[round(v,6) for v in mesh.vertices[mesh.loops[l].vertex_index].co] for l in ls],[[round(uv.data[l].uv.x,6),round(1-uv.data[l].uv.y,6)] for l in ls]))
  ns.append([[round(v,6) for v in mesh.corner_normals[l].vector] for l in ls])
 kit[name]=data;normals[name]=ns
 bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
 bpy.ops.export_scene.fbx(filepath=str(P/(name+".fbx")),use_selection=True,axis_forward="-Y",axis_up="Z",bake_anim=False,mesh_smooth_type="FACE")
 print(name,len(data))
 obj.location.x=len(kit)*3-6
for f,data in [("kit",kit),("normals",normals)]:(P/(f+".json")).write_text(json.dumps(data,separators=(",",":")))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(P/"Laundry.blend"))


