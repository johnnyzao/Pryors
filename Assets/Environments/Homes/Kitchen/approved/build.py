import bpy as b,math,json,sys
from mathutils import Vector,Matrix
from pathlib import Path
out=Path(__file__).resolve().parent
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
def choose(t):
 x,y,z=t['center'];v=float(t['material'])
 if name=='Cooker':
  if z==13.8 and x==57:return 'Plinth'
  if z==79 and x==58.3:return 'Controls'
  if z==87:return 'Hob'
  if z>87:return 'Steel' if v==.16 else 'Iron'
  if z in (31,48):return 'Steel'
  if z==5:return 'Rubber'
  if t['group']=='leaf':return 'Glass' if v==.075 else 'Handle' if v<.2 else 'Enamel'
  if z==79:return 'Key' if v<.2 else 'Enamel'
  if v<.2:return 'Liner'
 elif name=='Extractor':
  if v==.25:return 'Fascia'
  if v==.12:return 'Grease' if y>0 else 'Mesh'
  if v==.39:return 'Steel'
  if v==.75:return 'Lamp'
  if v==.055:return 'Key' if y==17 else 'Rubber'
  if v==.09:return 'Liner'
 else:
  if t['group']=='leaf':return 'Screen' if v==.075 else 'Enamel'
  if v==.59:return 'Dials'
  if v==.28:return 'Release'
  if v==.38:return 'Tray'
  if v==.085:return 'Key'
  if v<.2:return 'Rubber'
  if v==.31:return 'Pearl'
 return 'Pearl' if v>.7 else 'Enamel'
def piece(t,k):
 x,y,z=t['center'];l,w,h=t['size'];ax=t['axis']
 if ax:b.ops.mesh.primitive_cylinder_add(vertices=48,radius=w/200,depth=(l if ax=='X' else h)/100,rotation=(0,math.pi/2 if ax=='X' else 0,0))
 else:b.ops.mesh.primitive_cube_add(size=1);b.context.object.dimensions=(l/100,w/100,h/100)
 o=b.context.object;o.name=k;b.ops.object.transform_apply(location=False,rotation=True,scale=True)
 o.location=Vector((x,y,z))/100
 mesh=o.data;mesh.materials.append(mat(k))
 uv=mesh.uv_layers.active
 if not ax:
  for f in mesh.polygons:
   axis=max(range(3),key=lambda j:abs(f.normal[j]));a,c=[(1,2),(0,2),(0,1)][axis]
   if k in ['Hob','Dials','Controls','Fascia','Screen','Glass'] and axis!=(2 if k=='Hob' else 0):
    if len(mesh.materials)==1:mesh.materials.append(mat('Liner' if k in ['Glass','Screen'] else 'Enamel'))
    f.material_index=1
   for i in f.loop_indices:
    p=mesh.vertices[mesh.loops[i].vertex_index].co
    uv.data[i].uv=(.5+p[a]/o.dimensions[a]*.998,.5+p[c]/o.dimensions[c]*.998)
 mod=o.modifiers.new('Rolled edge','BEVEL');mod.width=min(.0037,min(l,w,h)*.0022);mod.segments=3;mod.harden_normals=True
 o.modifiers.new('Normals','WEIGHTED_NORMAL')
 if t['group']=='leaf':
  o.parent=hinge;o.location-=hinge.location
 o.modifiers.new('Triangles','TRIANGULATE').keep_custom_normals=True
 obs.append(o)
def extra(k,x,y,z,l,w,h,axis='',g='body'):
 piece(dict(center=[x,y,z],size=[l,w,h],axis=axis,group=g),k)
def light(loc,power,size):
 b.ops.object.light_add(type='AREA',location=loc);o=b.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,.35))-o.location).to_track_quat('-Z','Y').to_euler()
def view(az,el):
 a,e=map(math.radians,(az,el));return Vector((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e))).to_track_quat('Z','Y').to_matrix().to_4x4()
def bounds(group,cam):
 b.context.view_layer.update()
 pts=[cam.inverted()@o.matrix_world@Vector(v) for o in group for v in o.bound_box]
 lo,hi=[Vector([op(p[i] for p in pts) for i in range(3)]) for op in (min,max)]
 return (lo+hi)/2,hi-lo
for name in sys.argv[sys.argv.index('--')+1:]:
 b.ops.wm.read_factory_settings(use_empty=True);s=b.context.scene;obs=[];mats={}
 d=json.loads((out/'reference'/(name+'.json')).read_text());motion=d['motions'].get('leaf')
 if motion:
  b.ops.object.empty_add(location=Vector(motion['pivot'])/100);hinge=b.context.object;hinge.name='DoorPivot'
 for t in d['boxes']:
  if name=='Extractor' and t['material']=='0.39':t['center'][2]=.04;t['size'][2]=.16
  if name=='Extractor' and t['material']=='0.25':t['center'][0]=45.76
  if name=='Microwave' and t['material']=='0.38':t['center'][2]=5.16
  if name=='Microwave' and t['center']==[17,18,15]:t['center'][0]=16.4;t['size'][0]=32.8
  piece(t,choose(t))
 if name=='Cooker':
  for y in [-25.35,25.35]:
   for z in [24,30.5,39,47.5,56]:extra('Steel',29,y,z,49,.95,.6)
  for y in [-23,23]:extra('Steel',57,y,19,3,3,1.3)
  for y in [-24,-15,-6,6,15,24]:extra('Steel',58.94,y,79,.35,5.9,5.9,'X')
  for y in range(-20,21,2):extra('Liner',58.08,y,72.1,.2,1.3,.32)
 if name=='Extractor':
  for y in [-14,14]:
   for i in [-1,1]:extra('Steel',19,y+i*13.15,.05,34,.6,.25)
   extra('Key',34,y,-.04,2.1,4,.32)
  for y in [-26,26]:extra('Steel',46.1,y,4,.14,.62,.62,'X')
 if name=='Microwave':
  for z in [12,22]:extra('Steel',34.03,18,z,.14,7,7,'X')
  extra('Rubber',17,-5,4.63,19,19,.25,'Z')
  for z in [8,22]:extra('Liner',31.6,9,z,2,.55,1.4,'','leaf')
  for x in range(7,25,2):
   for z in range(16,23,2):extra('Liner',x,-21.96,z,.45,.12,.45)
 b.context.view_layer.update()
 print('SIZE',name,bounds(obs,Matrix.Identity(4))[1],flush=True)
 b.ops.object.select_all(action='SELECT')
 b.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',export_apply=True,export_tangents=True,export_animations=False,export_cameras=False,export_lights=False)
 s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=4
 s.render.threads_mode='FIXED';s.render.threads=4
 prefs=b.context.preferences.addons['cycles'].preferences
 try:
  prefs.compute_device_type='OPTIX';prefs.get_devices()
  for dev in prefs.devices:dev.use=dev.type=='OPTIX'
  if any(dev.use for dev in prefs.devices):s.cycles.device='GPU'
 except:pass
 s.world=b.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.42,.43,.45,1)
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 light((2,-1.7,3),170,2);light((-.8,1.8,2.3),110,1.6);light((2.3,1.7,.65),42,1.4)
 if name=='Extractor':light((1,0,-1.5),25,1.1)
 angles={'Cooker':[(29,21)]*2,'Extractor':[(31,15),(-28,-28)],'Microwave':[(26,16)]*2}[name]
 cam=view(*angles[0]);b.ops.object.camera_add();camera=s.camera=b.context.object;camera.data.type='ORTHO'
 c,r=bounds(obs,cam);camera.matrix_world=cam@Matrix.Translation(c+Vector((0,0,4)));camera.data.ortho_scale=max(r.x,r.y)*1.16
 s.render.resolution_x=s.render.resolution_y=1100;s.render.filepath='//'+name+'-single.png'
 b.ops.object.select_all(action='DESELECT')
 if motion:hinge.select_set(True);b.context.view_layer.objects.active=hinge
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
 # Display copies only, keeping one clean asset in each portable file.
 second=[]
 if motion:hinge.rotation_euler['XYZ'.index(motion['axis'])]=math.radians(motion['angle'])
 b.context.view_layer.update()
 for o in obs:
  q=o.copy();q.parent=None;s.collection.objects.link(q);q.matrix_world=cam@view(*angles[1]).inverted()@o.matrix_world;second.append(q)
 if motion:hinge.rotation_euler=(0,0,0)
 b.context.view_layer.update()
 pairs=[(group,*bounds(group,cam)) for group in [obs,second]];span=max(max(r.x,r.y) for _,_,r in pairs)*1.13
 for j,(group,c,r) in enumerate(pairs):
  delta=cam.to_3x3()@Vector(((j-.5)*span-c.x,-c.y if name=='Extractor' else 0,0))
  for o in group:
   if not o.parent:o.location+=delta
  if not j and motion:hinge.location+=delta
 c,r=bounds(obs+second,cam);camera.matrix_world=cam@Matrix.Translation(c+Vector((0,0,4)));camera.data.ortho_scale=2*span
 if name!='Extractor':
  b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0002));m=b.data.materials.new('Ground');m.diffuse_color=(.29,.29,.28,1);b.context.object.data.materials.append(m)
 s.render.resolution_x=1920;s.render.resolution_y=960;s.render.filepath=str(out/(name+'.png'));b.ops.render.render(write_still=True)
