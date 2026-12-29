from pathlib import Path
import bpy as b, math, json, random
from mathutils import Vector, Euler
from math import pi
assets=Path(__file__).resolve().parents[2]
out=assets.parent/'output/porto-G1-build'
out.mkdir(parents=True,exist_ok=True)
market=assets/'Environments/CornerMarket'
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
random.seed(9)
mats={}; batches={}; collision=[]
def mat(name,c,tex=None):
 m=b.data.materials.new(name);m.use_nodes=True;mats[name]=m
 t=m.node_tree;p=t.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*c,1)
 if name=='glass':
  p.inputs['Alpha'].default_value=.105;p.inputs['Roughness'].default_value=.15
  m.surface_render_method='DITHERED'
 if name=='light':
  p.inputs['Emission Color'].default_value=(1,.96,.87,1);p.inputs['Emission Strength'].default_value=4
 if tex:
  for channel,socket in [('basecolor','Base Color'),('normal','Normal'),('roughness','Roughness'),('metallic','Metallic')]:
   f=assets/f'Shared/Materials/Dock07/{tex}/{tex}_{channel}.png'
   if tex in ['Floor','Ceramic']:f=market/f'Architecture/maps/T_{tex}_{dict(basecolor="BaseColor",normal="Normal").get(channel,channel)}.png'
   if not f.exists():continue
   n=t.nodes.new('ShaderNodeTexImage');n.image=b.data.images.load(str(f),check_existing=True)
   if channel!='basecolor':n.image.colorspace_settings.name='Non-Color'
   if channel=='normal':
    a=t.nodes.new('ShaderNodeNormalMap');t.links.new(n.outputs[0],a.inputs['Color']);n=a
   t.links.new(n.outputs[0],p.inputs[socket])
for k in ['wall','stone','steel','lamp','rubber','Floor','Ceramic','ivory']:mat(k,(.6,)*3,k)
for k,c in dict(glass=(.32,.52,.56),green=(.025,.105,.085),clay=(.41,.108,.045),wood=(.27,.14,.065),light=(1,.98,.92),screen=(.012,.025,.025),red=(.42,.035,.01),cream=(.68,.67,.58),grout=(.2,.19,.175)).items():mat(k,c)
group='Court'
def box(k,x,y,z,w,d,h,solid=False,rot=(0,0,0)):
 v,f,u=batches.setdefault((group,k),([],[],[]));i=len(v)
 R=Euler(rot).to_matrix()
 for a in range(8):
  v.append(R@Vector(((a%2-.5)*w,((a//2)%2-.5)*d,(a//4-.5)*h))+Vector((x,y,z)))
 scale=dict(wall=3,stone=.8,Floor=2,Ceramic=1.2,ivory=1.5).get(k,1)
 for ids,axes in [((0,2,3,1),(0,1)),((4,5,7,6),(0,1)),((0,1,5,4),(0,2)),((2,6,7,3),(0,2)),((0,4,6,2),(1,2)),((1,3,7,5),(1,2))]:
  f.append([i+j for j in ids]);u.extend([(v[i+j][axes[0]]/scale,v[i+j][axes[1]]/scale) for j in ids])
 if solid:collision.append([x,-y,z,w,d,h])
def rod(k,a,c,r):
 a=Vector(a);c=Vector(c);mid=(a+c)*.5
 box(k,*mid,r,r,(c-a).length,False,(c-a).to_track_quat('Z','Y').to_euler())
# Keep the existing street at 45 m. Both doorways and the main apron finish at +2 cm.
# A 50 cm bevel around the outside meets the terrain at the exact lot boundary.
for x,y,w,d in [(0,-6.25,25,13.5),(0,12,25,2),(-10.75,5.75,3.5,10.5),(10.75,5.75,3.5,10.5),(0,1.25,18,1.5)]:
 box('stone',x,y,-.04,w,d,.12,True)
for sign in [-1,1]:
 box('stone',sign*12.75,0,-.02,.502,26,.06,False,(0,sign*.0399787,0))
 box('stone',0,sign*13.25,-.02,26,.502,.06,False,(-sign*.0399787,0,0))
# Keep the tyre path continuous through the apron lip.
box('stone',0,-6,.085,6,1.4,.17,True)
for x in [-.94,.94]:
 box('lamp',x,-6,2.33,.23,.32,4.34,True)
 box('steel',x,-6,.33,.32,.4,.32)
box('cream',0,-6,4.65,10,11,.3,True)
for i in range(41):box('ivory',i*.244-4.88,-6,4.495,.044,10.96,.018)
for s in [-1,1]:
 for z,h,k in [(4.68,.34,'steel'),(4.58,.075,'green')]:
  box(k,0,-6+s*5.49,z,10.04,.05 if k=='steel' else .06,h)
  box(k,5*s,-6,z,.05 if k=='steel' else .06,11,h)
 for x in [-3,0,3]:box('light',x,-6+2.6*s,4.47,1.3,.175,.05)
 for i in range(65):box('lamp',-9+18*(s>0),-12+i*.19,.023,.24,.055,.006)
group='Dispensers'
for x in [-2,2]:
 box('lamp',x,-6,1.1,1.06,.62,1.86,True)
 box('cream',x,-6,1.1,1.01,.67,1.78)
 box('steel',x,-6,.29,1.09,.69,.22)
 box('green',x,-6,1.92,1.065,.69,.105)
 for s in [-1,1]:
  y=-6+.346*s
  box('screen',x,y,1.46,.92,.032,.64)
  box('steel',x,y+.018*s,1.54,.63,.015,.29)
  for z in [1.48,1.59]:box('screen',x,y+.03*s,z,.54,.014,.078)
  for i in range(5):box('cream',x-.28+i*.14,y+.026*s,1.245,.085,.017,.041)
  box('lamp',x,y,.92,.36,.046,.16)
  box('green',x,y,.55,1,.022,.035)
  path=[(.49,1.82),(.69,1.74),(.79,1.44),(.86,.61),(.8,.39),(.67,.35),(.57,.48),(.6,1.12)]
  for a,c in zip(path,path[1:]):rod('rubber',(x+s*a[0],-6,a[1]),(x+s*c[0],-6,c[1]),.045)
  rod('green',(x+s*.61,-6,1.05),(x+s*.54,-6,1.37),.12)
group='Shop'
box('Floor',0,6.5,.005,18,9,.03,True)
box('ivory',0,6.5,3.11,18,9,.18,True)
for s in [-1,1]:
 box('wall',s*8.9,6.5,1.52,.2,8.6,3,True)
 box('wall',s*5.25,10.9,1.52,7.5,.2,3,True)
 for y in [2.1,10.9]:
  box('stone',s*1.63,y,1.32,.26,.23,2.6,True)
  box('Ceramic',s*1.99,y,1.32,.46,.225,2.6,True)
  box('glass',s*2.28,y+(.15 if y<5 else -.15),1.31,1.52,.024,2.55)
  box('lamp',s*1.54,y+(.15 if y<5 else -.15),1.31,.06,.05,2.56)
  box('lamp',s*3.03,y+(.15 if y<5 else -.15),1.31,.05,.05,2.56)
 box('stone',s*5.61,2.1,.29,6.78,.2,.54,True)
 box('glass',s*5.61,2.1,1.58,6.78,.026,2.04,True)
 for i in range(6):box('lamp',s*(2.23+1.34*i),2.1,1.58,.075,.15,2.06)
 for z in [.56,2.57]:box('lamp',s*5.61,2.1,z,6.78,.15,.07)
 box('wall',s*5.61,2.1,2.82,6.78,.2,.4,True)
 box('stone',s*8.84,2.1,1.52,.32,.28,3,True)
for y in [2.1,10.9]:box('stone',0,y,2.82,4.44,.24,.4,True)
for s in [-1,1]:
 for j in range(17):
  box('clay',0,6.5+s*(j+.5)*.28,4.15-(j+.5)*.055,18.48,.315,.075,False,(-s*.193,0,0))
 for j in range(88):
  rod('clay',(-9.13+j*.21,6.5,4.17),(-9.13+j*.21,6.5+s*4.76,3.235),.072)
 box('lamp',0,6.5+s*4.73,3.19,18.5,.15,.13)
 for j in range(17):
  box('wall',s*8.9,6.5,3.2+.0275+j*.055,.2,(17-j)*.54,.055)
for x in [-6,-2,2,6]:
 for y in [4,8.8]:
  box('steel',x,y,2.97,1.86,.22,.1)
  box('light',x,y,2.91,1.76,.17,.035)
group='Fixtures'
rows=[]
for i in range(4):
 b.ops.import_scene.gltf(filepath=str(market/f'Stock/SM_MarketRow{i}.glb'))
 ob=b.context.selected_objects[0];rows.append(ob);ob.hide_render=True
def stock(x,y,z,angle=0):
 ob=random.choice(rows).copy();ob.hide_render=False;sc.collection.objects.link(ob)
 ob.location=(x,y,z);ob.rotation_euler.z=angle
for x,w,y,length,levels in [(-4.4,1.2,6.1,3.2,4),(-8.45,.5,6.5,6,6)]:
 box('cream',x,y,.085,w,length,.13,True)
 box('ivory',x if w>1 else x-.2,y,.15*levels,.055,length,.30*levels,True)
 collision.append([x,-y,.15*levels,w,length,.3*levels])
 for j in range(levels):
  z=.16+j*.3
  box('cream',x,y,z,w,length,.036)
  for s in ([1,-1] if w>1 else [1]):
   box('green',x+s*w*.5,y,z,.015,length,.035)
   for a in range(int(length)):stock(x+s*(w*.5-.17),y+a-(int(length)-1)*.99/2,z+.02,0 if s==1 else pi)
for i in range(5):
 x=-7+i
 box('lamp',x,10.38,1.07,.995,.76,2.1,True)
 for j in range(6):
  z=.27+.286*j
  box('steel',x,9.986,z,.99,.3,.035)
  stock(x,9.975,z+.02,-pi/2)
 box('glass',x,9.81,1.08,.96,.02,1.74)
 box('steel',x+.45,9.77,1.09,.035,.065,1.76)
 box('light',x,9.96,2,.87,.09,.07)
box('ivory',3.8,4.26,.53,3.6,.68,1.02,True)
box('steel',3.8,4.26,1.045,3.66,.72,.066)
box('lamp',3.8,3.91,.145,3.58,.04,.16)
box('green',3.8,3.91,.91,3.58,.035,.05)
box('lamp',2.9,4.26,1.15,.48,.4,.14)
box('screen',2.9,4.25,1.36,.41,.09,.32,False,(-.23,0,0))
for x,y,w,d in [(3.5,8.65,.085,4.3),(4.8,6.5,2.6,.085),(8.65,6.5,.3,.085)]:
 box('green',x,y,.43,w,d,.82,True)
 box('glass',x,y,1.92,w,d,2.16,True)
 for z in [.84,2.61,2.99]:box('lamp',x,y,z,w+.02,d+.02,.07)
for x,y in [(3.5,6.5),(3.5,7.9),(3.5,9.3),(3.5,10.75),(4.8,6.5),(6.06,6.5),(8.54,6.5)]:
 box('lamp',x,y,1.52,.08,.105,3,True)
box('lamp',7.3,6.5,2.82,2.4,.08,.4,True)
box('wood',6.5,10.4,.96,4,.8,.095,True)
box('steel',6.5,10.755,1.76,4,.075,1.38)
for x in [5,8]:
 box('lamp',x,10.4,.47,.97,.72,.9,True)
 for i in range(5):
  box('green',x,10.03,.15+i*.16,.91,.04,.144)
  box('steel',x,9.99,.18+i*.16,.36,.055,.024)
for i in range(16):
 x=4.75+i*.23
 rod('lamp',(x,10.66,2.11),(x+.065,10.66,1.52+.08*(i%4)),.045)
 box('red' if i%3==0 else 'wood',x,10.66,2.11,.145,.07,.07)
box('red',8,10.32,1.16,.58,.32,.31)
box('lamp',8,10.32,1.32,.62,.34,.05)
for ob in rows:b.data.objects.remove(ob,do_unlink=True)
for (g,k),(v,f,u) in batches.items():
 me=b.data.meshes.new(g+'_'+k);me.from_pydata(v,[],f);me.update()
 uv=me.uv_layers.new()
 for loop,co in zip(uv.data,u):loop.uv=co
 me.materials.append(mats[k]);ob=b.data.objects.new(me.name,me);sc.collection.objects.link(ob)
 mod=ob.modifiers.new('Edges','BEVEL');mod.width=.008;mod.segments=2
(out/'collision.json').write_text(json.dumps(collision))
b.ops.object.select_all(action='SELECT')
b.ops.export_scene.fbx(filepath=str(out/'SM_G1.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',bake_anim=False)
b.ops.export_scene.gltf(filepath=str(out/'G1.glb'),export_apply=True)
def light(loc,power,size):
 b.ops.object.light_add(type='AREA',location=loc);l=b.context.object.data;l.energy=power;l.shape='DISK';l.size=size
for x in [-5,0,5]:
 for y in [4.1,8.8]:light((x,y,2.85),150,3.2)
b.ops.object.light_add(type='SUN',rotation=(.52,-.55,-.25));b.context.object.data.energy=3;b.context.object.data.angle=.08
sc.world=b.data.worlds.new('Day');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.77,.94,1)
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True
sc.render.resolution_x=1440;sc.render.resolution_y=810;sc.render.resolution_percentage=100
b.ops.object.camera_add();cam=b.context.object;sc.camera=cam
b.ops.file.pack_all()
for name,pos,aim,lens in [('Interior',(0,1.98,1.58),(0,9,1.3),12),('Exterior',(-11,-22,3.25),(0,-2,1.85),23)]:
 cam.location=pos;cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 sc.render.filepath=str(out/(name+'.png'))
 if name=='Interior':b.ops.wm.save_as_mainfile(filepath=str(out/'G1.blend'))
 b.ops.render.render(write_still=True)
