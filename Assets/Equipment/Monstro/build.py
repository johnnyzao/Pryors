import bpy as b, os
from math import *
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
def material(name):
 m=b.data.materials.new(name);m.use_nodes=True
 nodes=m.node_tree.nodes; link=m.node_tree.links.new
 p=nodes.get('Principled BSDF')
 for i,k in enumerate(['Base','Normal','ORM']):
  t=nodes.new('ShaderNodeTexImage'); t.location=(-800,350-i*330)
  t.image=b.data.images.load(os.path.abspath(name+k+'.png'))
  if i:t.image.colorspace_settings.name='Non-Color'
  if not i:link(t.outputs[0],p.inputs['Base Color'])
  else:
   f=nodes.new('ShaderNodeNormalMap' if i==1 else 'ShaderNodeSeparateColor');f.location=(-420,360-i*330)
   link(t.outputs[0],f.inputs['Color'])
   if i==1:link(f.outputs[0],p.inputs['Normal'])
   else:
    for j,key in enumerate(['Roughness','Metallic']):link(f.outputs[j+1],p.inputs[key])
 return m
metal=material('Alloy');paint=material('Print')
def turn(name,profile,N=64,cy=0,scale=1,closed=False):
 verts=[];faces=[];uv=[];ids=[]
 for r,z in profile:
  for i in range(N):
   a=2*pi*i/N-pi/2
   verts.append((.001*r*sin(a),.001*(cy-r*cos(a)*scale),.001*z))
 for j in range(len(profile)-1+int(closed)):
  k=(j+1)%len(profile)
  label=name=='Can' and 10<=j<18
  for i in range(N):
   q=(i+1)%N
   faces.append((j*N+i,j*N+q,k*N+q,k*N+i));ids.append(int(label))
   U=(i%(N//2))*2/N if label else i/N
   V,W=[(profile[h][1]-5)/160 if label else h/len(profile) for h in (j,j+1)]
   if k==0:W=1
   D=U+(2 if label else 1)/N
   uv.extend([(U,V),(D,V),(D,W),(U,W)])
 if not closed:
  for j,sign in [(0,-1),(len(profile)-1,1)]:
   idx=list(range(N))[::sign];faces.append(tuple(j*N+i for i in idx));ids.append(0)
   uv.extend([(.5+.48*cos(i*2*pi/N),.5+.48*sin(i*2*pi/N)) for i in idx])
 mesh=b.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 obj=b.data.objects.new(name,mesh);S.collection.objects.link(obj)
 mesh.materials.append(metal)
 if name=='Can':mesh.materials.append(paint)
 layer=mesh.uv_layers.new()
 for loop,co in zip(layer.data,uv):loop.uv=co
 for p,idx in zip(mesh.polygons,ids):p.material_index=idx;p.use_smooth=len(p.vertices)==4
 import bmesh
 bm=bmesh.new();bm.from_mesh(mesh)
 bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
 bm.to_mesh(mesh);bm.free();mesh.update()
 return obj
body=turn('Can',[(6,8),(15,6.8),(22,4),(24,1),(24.8,.15),(25.5,0),(26.6,.1),(27,.6),(28,2.4),(30,4),(31.5,5),(32.5,6),(33,8),(33,149),(32.8,151),(32,153),(29,158),(27.1,162),(27,165),(27.9,165.2),(28.2,165.7),(28.2,167.3),(27.8,167.9),(27,168),(26.5,167.8),(26.1,167.1),(25.7,164),(25,162.6),(24,162.4),(23,163.7),(22.5,164),(21.5,164),(21,163.65),(19,163.6),(5,163.6)])
turn('Score',[(9,163.59),(9.2,163.81),(9.45,163.84),(9.7,163.59)],36,-10,1.08,True)
turn('Rivet',[(2,163.58),(2.3,165.2),(2.1,165.55),(1.6,165.7)],24)
tab=turn('PullTab',[(7.6,164),(8,164.22),(8,164.82),(7.7,165.12),(5.5,165.12),(5.1,164.86),(5.1,164.18),(5.5,164)],32,8,1.32,True)
turn('Tongue',[(6,163.96),(6.4,164.2),(6.4,164.85),(6,165.04)],28,-.85,1.22)
for o in list(S.objects):
 if o!=body:o.parent=body
b.context.scene.cursor.location=(0,0,.164)
for o in [tab,b.data.objects['Tongue']]:
 b.context.view_layer.objects.active=o;o.select_set(True);b.ops.object.origin_set(type='ORIGIN_CURSOR');o.select_set(False)
b.data.objects['Tongue'].parent=tab;b.data.objects['Tongue'].matrix_parent_inverse=tab.matrix_world.inverted()
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Monstro.blend'))
b.ops.export_scene.gltf(filepath=os.path.abspath('Monstro.glb'),export_tangents=True,export_yup=True)
