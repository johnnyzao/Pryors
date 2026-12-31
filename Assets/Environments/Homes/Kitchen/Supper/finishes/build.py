import bpy as b,math,json,sys
from mathutils import Vector,Matrix
from pathlib import Path
out=Path(__file__).resolve().parent
script=(out.parent/'context.py').read_text()
exec(script[script.index('from math import'):script.index('out=Path')])
exec(script[script.index('def begin'):script.index('def render')])
def mat(k):
 if k in mats:return mats[k]
 m=b.data.materials.new(k);m.use_nodes=True;mats[k]=m
 t=m.node_tree;bs=t.nodes.get('Principled BSDF');new=t.nodes.new;link=t.links.new
 def tex(tag,y):
  o=new('ShaderNodeTexImage');o.location=(-800,y);o.image=b.data.images.load(str(out/'maps'/f'{k}_{tag}.png'))
  if tag!='Base':o.image.colorspace_settings.name='Non-Color'
  o.image.pack();return o.outputs[0]
 link(tex('Base',460),bs.inputs['Base Color'])
 n=new('ShaderNodeNormalMap');n.location=(-390,-390);link(tex('Normal',-300),n.inputs[1]);link(n.outputs[0],bs.inputs['Normal'])
 a=new('ShaderNodeSeparateColor');a.location=(-420,100);link(tex('ORM',70),a.inputs[0]);link(a.outputs[1],bs.inputs['Roughness']);link(a.outputs[2],bs.inputs['Metallic'])
 if k in ['Glass','Tray','Screen']:
  bs.inputs['Transmission Weight'].default_value={'Glass':.36,'Tray':.44,'Screen':.09}[k]
  bs.inputs['IOR'].default_value=1.46
 return m
finish_material=mat
def extra(name):
 if name=='Meter':
  for x in [-14,14]:
   for z in [-20,20]:box(x,-4.58,z,.75,.18,.16,.085)
  for x in range(-10,11,4):box(x,-9.12,-15.8,1.9,.75,2.1,.12,edge=.24)
  for i in [-1,1]:
   box(0,-8.32,7+i*7.7,21,.45,.43,.24)
   box(i*10.35,-8.32,7,.38,.45,15.1,.24)
  for x in [-6,6]:box(x,2,24,3.8,4,2.5,.1)
 if name=='Stew':
  for i in [-1,1]:
   for j in [-1,1]:
    box(i*11.35,j*3,10,1.5,2.3,2.9,.24,edge=.5)
    b.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.43,location=(i*12.1,j*3,10));part(.24)
  turn(0,0,13.2,[(11.75,0),(12.05,.1),(12.05,.34),(11.72,.4)],.51)
def texture(o,key):
 o.name=key
 m=finish_material(key);bs=m.node_tree.nodes.get('Principled BSDF')
 if key=='Pane':bs.inputs['Transmission Weight'].default_value=.92;bs.inputs['IOR'].default_value=1.48
 o.data.materials.clear();o.data.materials.append(m)
 mesh=o.data;uv=mesh.uv_layers.active or mesh.uv_layers.new(name='Surface')
 lo=Vector([min(v.co[i] for v in mesh.vertices) for i in range(3)])
 hi=Vector([max(v.co[i] for v in mesh.vertices) for i in range(3)])
 if key in ['Kiln','Sauce'] and lo.z<0:
  for v in mesh.vertices:
   if v.co.z<-75 and v.co.z>-75.8:v.co.z-=.1
 for f in mesh.polygons:
  axis=max(range(3),key=lambda i:abs(f.normal[i]))
  a,c=((1,2),(0,2),(0,1))[axis]
  if key in ['Kiln','Sauce']:a,c=0,1
  for i in f.loop_indices:
   p=mesh.vertices[mesh.loops[i].vertex_index].co
   u,v=[(p[t]-lo[t])/max(hi[t]-lo[t],.001) for t in (a,c)]
   if key=='Kiln' and lo.z<0:
    u=(p.x-o['origin'][0])/24+.5;v=(p.y-o['origin'][1])/24+.5
   if key=='Aluminium':
    u=math.atan2(p.y,p.x)/math.tau+.5;v=p.z/13.4
   uv.data[i].uv=(u,v)
  if key in ['Lid','Aluminium','Pane','Kiln','Sauce']:f.use_smooth=len(f.vertices)==4
def light(pos,w,power):
 b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=w;o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def render(label,eye,target,width):
 global record,mats,main
 if label.endswith('Room'):return
 name=label;mats={};record=False
 if name=='Meter':
  for o in list(scene.objects):
   if o.location.y<-8.8 and o.location.z>0:b.data.objects.remove(o,do_unlink=True)
 extra(name)
 if name=='Supper':
  for a,c,x,y in [(0,2.1,79,-54),(2.1,4,73,-54),(4,6.27,77,-61)]:
   turn(x,y,-76,plate,.75,a,c)
   o=b.context.object;o['origin']=[x,y]
   import bmesh
   bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
   for edge in [0,56]:
    vs=[bm.verts[edge*len(plate)+k] for k in range(len(plate))]
    bm.faces.new(vs if edge else vs[::-1])
   bm.normal_update();bm.to_mesh(o.data);bm.free()
 main=list(scene.objects)
 count=0
 for o in main:
  tone=round(o.data.materials[0].diffuse_color[0],3)
  if name=='Stew':key={.26:'Aluminium',.51:'Lid',.24:'Steel',.12:'Rubber',.1:'Handle',.08:'Key'}[tone]
  elif name=='Meter':key={.24:'Oxide',.37:'Case',.09:'Iron',.21:'Number',.3:'Liner',.075:'Rubber',.13:'Steel',.085:'Key',.12:'Key',.1:'Rubber'}[tone]
  else:
   if tone==.76:count+=1
   key={.76:'Sauce' if count==1 else 'Kiln',.75:'Kiln',.32:'Pane',.24:'Steel',.77:'Fold',.67:'Fold'}[tone]
  texture(o,key)
  if key=='Fold':
   for v in o.data.vertices:
    if v.co.x>0 and v.co.y>0:v.co.z+=.51
  o.scale*=.01;o.location*=.01
  for mod in o.modifiers:
   if mod.type=='BEVEL':mod.harden_normals=True
  if len(o.data.polygons)==6:o.modifiers.new('Face normals','WEIGHTED_NORMAL')
 scene.render.engine='CYCLES';scene.cycles.samples=10;scene.cycles.use_denoising=True
 scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.345,.39,1)
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 light((-.87,-1.7,2.5),1.85,116);light((1.65,.48,1.75),1.4,87);light((.9,-1.2,.3),1.4,34)
 b.ops.object.camera_add();cam=scene.camera=b.context.object;cam.data.type='ORTHO';cam.data.clip_start=.001
 def frame(a,t,w):
  cam.location=Vector(a)*.01;cam.rotation_euler=(Vector(t)-Vector(a)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=w*.01
 frame(eye,target,width)
 scene.render.resolution_x=1360;scene.render.resolution_y=920
 scene.render.filepath='//'+name+'.png';b.context.preferences.filepaths.save_version=0
 if name=='Supper':
  for o in main:
   if o.name.startswith('Kiln') and min(v.co.z for v in o.data.vertices)<-50:o.name='FloorFragment'
 b.ops.object.select_all(action='DESELECT')
 for o in main:o.select_set(True)
 b.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
 b.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_apply=True,export_yup=True)
 def context(*args,key):
  o=box(*args);texture(o,key);o.scale*=.01;o.location*=.01
 if name=='Supper':
  context(0,0,-2.01,140,85,4,key='Oak')
  for x in [-63,63]:
   for y in [-35,35]:context(x,y,-40,6,6,72,key='Oak')
  context(0,0,-77,490,450,2,key='Oxide')
  frame((-15,-124,184),(0,0,2),164)
 if name=='Meter':
  context(0,6,0,180,4,160,key='Enamel')
  for x in [-6,6]:context(x,2,42,2,2,35,key='Oxide')
 if name=='Stew':
  context(0,0,-1.1,170,170,2,key='Oxide')
  frame((35,-63,38),(0,0,9),46)
 def shot(n):
  scene.render.filepath=str(out/(n+'.png'));b.ops.render.render(write_still=True)
 shot(name)
 if name=='Supper':
  frame((118,-130,52),(77,-55,-76),57);shot('Fragments')
  frame((104,-178,152),(5,-9,-33),282);shot('SupperRoom')
 if name=='Meter':
  frame((2,-85,8),(0,0,1),77);shot('MeterFront')
 if name=='Stew':
  frame((-42,-39,65),(0,0,11),51);shot('StewLid')
body=script[script.index("begin('Supper'"):]
for i,name in enumerate(['Meter','Stew','Supper']):
 if len(sys.argv)>1 and '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:continue
 segment=body[body.index("begin('"+name+"'"):]
 segment=segment[:segment.index("render('"+name+"'")]+segment[segment.index("render('"+name+"'"):].splitlines()[0]
 exec(segment)


