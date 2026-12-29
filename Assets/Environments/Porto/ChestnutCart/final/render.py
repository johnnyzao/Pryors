import bpy, math, sys, os
from mathutils import Vector
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True;s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.51,.56,.63,1)
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((-3,-4,5),430,3),((2,2,4),340,2),((-4,1,2),130,2)]:
 bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,1))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
o=bpy.context.object;m=bpy.data.materials.new('Floor');m.diffuse_color=(.29,.29,.28,1);o.data.materials.append(m)
bpy.ops.object.camera_add();c=s.camera=bpy.context.object;c.data.lens=52
def render(tag,loc,t,w,h,level=0):
 for ob in s.objects:
  if '_LOD' in ob.name:ob.hide_render=not ob.name.endswith(str(level))
 c.location=loc;aim(c,t);s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=os.path.abspath(tag+'.png');bpy.ops.render.render(write_still=True)
render('Cart',(-5,-2.05,2.1),(0,0,1.26),1152,1000)
render('Counter',(-1.72,-.66,1.58),(-.1,-.28,1.18),1200,690)
render('Back',(4,1.8,1.85),(0,0,1.26),700,700)
render('Side',(-.02,-4.7,1.65),(0,0,1.26),640,640)
for i in range(3):render('Distance'+str(i),(-7,2,1.65),(0,0,1.26),600,460,i)
