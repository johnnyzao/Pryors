import bpy as b, math, json,random
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
out=Path(__file__).parent
def begin(name,dimensions):
 global scene,mat,layout,record
 b.ops.wm.read_factory_settings(use_empty=True)
 scene=b.context.scene;scene.render.engine='BLENDER_WORKBENCH'
 sh=scene.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_shadows=True
 scene.display.render_aa='16';scene.world=b.data.worlds.new('grey');scene.world.color=(.73,)*3;sh.background_type='WORLD';scene.view_settings.view_transform='Standard'
 mat={};record=True;layout=dict(id=name,size=dimensions,boxes=[],motions={})
def part(tone,kind='body',bevel=0):
 o=b.context.object
 if tone not in mat:
  m=b.data.materials.new(str(tone));m.diffuse_color=(tone,tone,tone,1);mat[tone]=m
 o.data.materials.append(mat[tone])
 if bevel:
  mod=o.modifiers.new('Worn edge','BEVEL');mod.width=bevel;mod.segments=3
 if record:
  xyz=[o.matrix_world@Vector(p) for p in o.bound_box]
  layout['boxes'].append(dict(center=[round((min(q[i] for q in xyz)+max(q[i] for q in xyz))/2,3) for i in range(3)],size=[round(max(q[i] for q in xyz)-min(q[i] for q in xyz),3) for i in range(3)],group=kind,material=str(tone)))
 return o
def box(x,y,z,w,d,h,t=.42,ang=0,edge=.12):
 b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=b.context.object;o.dimensions=(w,d,h);b.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler.z=ang;b.context.view_layer.update();return part(t,bevel=edge)
def turn(x,y,z,profile,t=.62,a=0,c=2*pi):
 n=56
 points=[(x+r*cos(a+(c-a)*i/n),y+r*sin(a+(c-a)*i/n),z+h) for i in range(n+1) for r,h in profile]
 k=len(profile)
 fs=[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(n) for j in range(k-1)]
 mesh=b.data.meshes.new('Profile');mesh.from_pydata(points,[],fs);mesh.update()
 o=b.data.objects.new('Turned',mesh);scene.collection.objects.link(o);b.context.view_layer.objects.active=o;b.context.view_layer.update();part(t)
def render(label,eye,target,width):
 global record
 if record:
  f=out/layout['id'];f.mkdir(exist_ok=True);(f/'boxes.json').write_text(json.dumps(layout,indent=1));record=False
 b.ops.object.camera_add(location=eye);cam=b.context.object;cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=2000;scene.camera=cam
 scene.render.resolution_x=1280;scene.render.resolution_y=832;scene.render.filepath=str(out/(label+'.png'));b.ops.render.render(write_still=True)
begin('Supper',[140,85,12])
plate=[(0,.35),(6,.35),(6,0),(6.7,0),(7,.5),(11.8,2.1),(12,2.55),(11.5,2.6),(8,1.05),(6,.84),(0,.84)]
for x,y in [(-42,-15),(-12,23),(42,5)]:turn(x,y,0,plate,.76)
for x,y in [(-50,14),(12,-23),(51,25)]:turn(x,y,0,[(0,0),(3.1,0),(3.7,10),(3.4,10),(2.8,1),(0,1)],.32)
for j,(x,y,a) in enumerate([(-23,-16,-.5),(-15,-16,-.24),(9,17,.14),(20,-23,-.83),(58,1,.28),(23,19,-1.1)]):
 def tool(u,v,w,d):box(x+cos(a)*u-sin(a)*v,y+cos(a)*v+sin(a)*u,.21,w,d,.38,.24,a,.12)
 tool(0,-2,1.25,13)
 if j%2:
  tool(.52,8,2.22,8)
 else:
  tool(0,5,2.3,1.6)
  for u in [-.93,-.31,.31,.93]:tool(u,7.6,.32,4)
for x,y,a in [(-29,13,-.34),(37,-21,.6),(61,-25,.27),(-56,-32,.12)]:
 box(x,y,.10,13,9,.2,.77,a,.06);box(x+.5,y+.2,.27,12,8,.14,.67,a+.067,.06)
render('Supper',(-30,-125,172),(0,0,3),162)
box(0,0,-2,140,85,4,.21,edge=.45)
for x in [-63,63]:
 for y in [-35,35]:box(x,y,-40,6,6,72,.19)
box(0,0,-77,520,460,2,.34)
for a,c,x,y in [(0,2.1,79,-54),(2.1,4,73,-54),(4,6.27,77,-61)]:turn(x,y,-76,plate,.75,a,c)
render('SupperRoom',(115,-192,145),(5,-9,-33),305)
begin('Meter',[32,14,46])
box(0,0,0,32,8,46,.24,edge=1)
box(0,-5,4,26,6,31,.37,edge=1.6)
box(0,-8,7,21,1,16,.09,edge=.6)
box(0,-8.7,8,18,.5,10,.21)
for x in range(-6,7,2):box(x,-9,10,1.5,.4,3,.055)
box(0,-9,5,12,.3,.8,.68)
box(0,-5,-16,26,6,9,.3,edge=.7)
for x in range(-10,11,4):box(x,-8.4,-16,2.8,1,5,.075)
for x in [-14,14]:
 for z in [-20,20]:box(x,-4.25,z,.9,.6,1,.13)
render('Meter',(33,-75,18),(0,0,0),83)
box(0,10,-53,93,12,250,.49)
for x in [-6,6]:box(x,2,60,2,2,74,.32)
for x in [-71,71]:box(x,9,92,50,12,16,.5);box(x,36,-32,50,2,230,.12)
box(0,0,-143,230,200,4,.27)
render('MeterRoom',(-50,-170,23),(0,0,-16),187)
begin('Stew',[34,24,18])
turn(0,0,0,[(0,0),(10,0),(11,1),(11.8,13),(12,13.4),(11.3,13.4),(10.7,1),(0,1)],.26)
turn(0,0,13.4,[(0,0),(12,0),(12,.6),(10,1.1),(7,1.8),(0,2.2)],.51)
for i in [-1,1]:
 for j in [-1,1]:box(i*13.8,j*3,10,5,1.2,1.7,.12)
 box(i*16.4,0,10,1.5,7,1.8,.1,edge=.53)
turn(0,0,15.55,[(0,0),(1.6,0),(2.5,1.8),(2.5,2.5),(0,2.5)],.08)
render('Stew',(31,-66,41),(0,0,9),52)
box(14,14,-3,60,60,4,.66)
for x in [0,28]:
 for y in [0,28]:
  turn(x,y,-1,[(0,0),(8,0),(7,.8),(0,.8)],.095)
  for s in [-1,1]:box(x+s*9,y,-.55,2,24,1.1,.08)
render('StewRoom',(44,-66,64),(9,10,3),93)

