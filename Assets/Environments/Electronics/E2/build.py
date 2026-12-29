import bpy,math,json
from mathutils import Vector
from pathlib import Path
D=Path(__file__).parent
s=bpy.context.scene
for o in list(s.objects):
 if o.type=='MESH' and o.name.startswith('Street '): bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(v) for o in s.objects if o.type=='MESH' for v in o.bound_box]
print('BOUNDS',[(min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3)],flush=True)
mat=bpy.data.materials['ES_sidewalk']
def pad(name,x,y,w,d):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,-.09))
 o=bpy.context.object;o.name=name;o.dimensions=(w,d,.1)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(mat)
 for l in o.data.loops:
  v=o.data.vertices[l.vertex_index].co
  o.data.uv_layers.active.data[l.index].uv=(v.x/1.667,v.y/1.386)
pad('E2 lot',0,0,59.98,26.98)
pad('Context only',0,0,140,130)
bpy.context.object.location.z-=.01
s.render.threads_mode='FIXED';s.render.threads=5
s.cycles.samples=6
s.render.resolution_percentage=90
s.render.image_settings.file_format='PNG'
for name,pos,target,lens in [('Exterior',(-10,-39,4),(0,-10,5.9),29),('Interior',(1.35,-10.65,1.9),(-1.25,2.4,1.22),18)]:
 c=s.camera;c.location=pos;c.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler();c.data.lens=lens
 s.render.filepath=str(D/(name+'.png'))
 if name=='Exterior':
  bpy.data.objects['Context only'].hide_viewport=True
  bpy.ops.wm.save_as_mainfile(filepath=str(D/'E2.blend'))
 bpy.ops.render.render(write_still=True)
