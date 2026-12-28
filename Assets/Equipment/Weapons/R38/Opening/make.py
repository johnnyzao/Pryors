"""blender -b --factory-startup -P make.py : editable file, FBX of every changed or new mesh, and the pictures. Same units and export axes as the approved base."""
import bpy,sys,math,numpy as np
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent;(D/'export').mkdir(exist_ok=True);(D/'qa').mkdir(exist_ok=True);SRC=D.parent/'Base'
z=np.load(SRC/'levels.npz',allow_pickle=False);d=np.load(D/'parts.npz');F=np.array([1,-1,1.])
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
def material(name,folder):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF']
    def tex(k,cs):
        t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(folder/f'T_R38_{k}.png'));t.image.colorspace_settings.name=cs;return t
    n.links.new(tex('BaseColor','sRGB').outputs[0],b.inputs['Base Color']);r=n.nodes.new('ShaderNodeSeparateColor');n.links.new(tex('ORM','Non-Color').outputs[0],r.inputs[0]);n.links.new(r.outputs[1],b.inputs['Roughness']);n.links.new(r.outputs[2],b.inputs['Metallic'])
    k=n.nodes.new('ShaderNodeNormalMap');n.links.new(tex('Normal','Non-Color').outputs[0],k.inputs[1]);n.links.new(k.outputs[0],b.inputs['Normal']);return m
new,old=material('M_R38',D/'textures'),material('M_R38_approved',SRC/'textures')
def obj(name,p,n,uv,mat):
    """Corner arrays in Blender axes, centimetres."""
    v=p.reshape(-1,3)*.01;u,k=np.unique(v.round(7),axis=0,return_inverse=True);f=k.reshape(-1,3)
    m=bpy.data.meshes.new(name);m.from_pydata(u.tolist(),[],f.tolist());assert len(m.polygons)==len(f)
    l=m.uv_layers.new(name='UVMap');l.data.foreach_set('uv',uv.reshape(-1).astype('f4'));m.polygons.foreach_set('use_smooth',[True]*len(f));m.normals_split_custom_set(n.reshape(-1,3).tolist());m.materials.append(mat);o=bpy.data.objects.new(name,m);s.collection.objects.link(o);return o
def frozen(name,L,part,mat): m=z[f'obj{L}']==part;return obj(name,z[f'p{L}'][m],z[f'n{L}'][m],z[f'uv{L}'][m],mat)
def part(name,k): return obj(name,(d[k+'_p']*F)[:,::-1],(d[k+'_n']*F)[:,::-1],d[k+'_uv'][:,::-1],new)
O={}
for L in range(4):
    O['body',L]=frozen(f'R38_body_L{L}',L,'body',new);O['Piece',L]=part(f'R38_cylinder_L{L}',f'Piece{L}') if L<2 else frozen(f'R38_cylinder_L{L}',L,'cylinder',new)
    if L<2:
        for k in('Rounds','Case'): O[k,L]=part(f'R38_{k}_L{L}',f'{k}{L}')
def export(name,obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.export_scene.fbx(filepath=str(D/f'export/{name}.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,path_mode='STRIP')
for L in range(4): export(f'SM_R38_LOD{L}',[O['body',L],O['Piece',L]]);export(f'SM_R38_Piece_LOD{L}',[O['Piece',L]])
for L in range(2):
    for k in('Rounds','Case'): export(f'SM_R38_{k}_LOD{L}',[O[k,L]])
oldb,oldc=frozen('approved_body',0,'body',old),frozen('approved_cylinder',0,'cylinder',old)
for (k,L),o in O.items(): o.hide_viewport=o.hide_render=L!=0 or k in('Rounds','Case')
for o in(oldb,oldc): o.hide_viewport=o.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=str(D/'parts.blend'));bpy.ops.file.make_paths_relative();bpy.ops.wm.save_mainfile()
if '--no-pictures' in sys.argv: sys.exit()
s.render.engine='CYCLES';s.cycles.device='GPU';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
for g in pr.devices:g.use=g.type=='OPTIX'
s.cycles.use_denoising=True;s.cycles.samples=24;s.cycles.max_bounces=4;s.render.film_transparent=False;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.05
w=s.world=bpy.data.worlds.new('Studio');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.235,.23,.245,1)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));s.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.001;cam.data.clip_end=30
def lamp(e,size,power,rgb):
    l=bpy.data.lights.new('Softbox','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=rgb;o=bpy.data.objects.new('Light',l);s.collection.objects.link(o);o.location=Vector((.075,0,.03))+Vector(e);o.rotation_euler=(-Vector(e)).to_track_quat('-Z','Y').to_euler();return o
from mathutils import Matrix
def swing(deg,extra=Matrix()):
    # Game: hinge at Y -0.45, Z 2.35, top goes to Y negative. Blender's Y is the opposite, so is the turn.
    h=Vector((0,.0045,.0235));return Matrix.Translation(h)@Matrix.Rotation(math.radians(-deg),4,'X')@Matrix.Translation(-h)@extra
AX=Matrix.Translation(Vector((.0483823529,0,.05603)))
def cell(i,x=0): a=math.radians(30+60*i);return AX@Matrix.Translation(Vector((x,-.015*math.cos(a),.015*math.sin(a))))
cases=[]
for i in range(6): o=bpy.data.objects.new(f'case{i}',O['Case',0].data);s.collection.objects.link(o);cases.append(o)
def shot(name,c,dd,width,rx,ry,deg=0,approved=False,rounds=None,empties=None):
    for o in bpy.data.objects:
        if o.type=='MESH': o.hide_render=True
    if approved: oldb.hide_render=oldc.hide_render=False
    else: O['body',0].hide_render=O['Piece',0].hide_render=False;O['Piece',0].matrix_world=swing(deg)
    if rounds is not None: q=O['Rounds',0];q.hide_render=False;q.matrix_world=swing(deg,AX@Matrix.Translation(Vector((rounds,0,0))))
    if empties is not None:
        for i,o in enumerate(cases): o.hide_render=False;o.matrix_world=swing(deg,cell(i,empties*(1+.35*(i%3))))
    e=Vector(dd).normalized();cam.location=Vector(c)*.01+e*.99;cam.rotation_euler=e.to_track_quat('Z','Y').to_euler();cam.data.ortho_scale=width/100;q=-1 if e.y<0 else 1
    L=[lamp((-.18,q*.76,.69),(1.68,.47),10.7,(.965,.977,1)),lamp((.93,q*.34,.13),(.23,1.08),6.1,(.82,.886,1)),lamp((-.79,q*.42,.044),(.29,.83),4.3,(1,.86,.72)),lamp((-.27,-q*.4,.66),(1.34,.16),8.9,(1,.96,.93)),lamp((.14,q*.2,-.68),(.78,.32),.58,(1,.87,.72))]
    s.render.resolution_x,s.render.resolution_y=rx,ry;s.render.filepath=str(D/f'qa/{name}.png');bpy.ops.render.render(write_still=True)
    for l in L:bpy.data.objects.remove(l,do_unlink=True)
full=([8.68,0,1.49],[.2,1,.2],29,1000,600)
want=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None;real=shot
def shot(n,*a,**k):
    if not want or n in want: real(n,*a,**k)
shot('closed_approved',*full,approved=True);shot('closed_new',*full);shot('open',*full,deg=85)
near=([4.6,2.2,4.2],[-1,.62,.42],13,1000,760)
shot('rear_open',*near,deg=85);shot('rear_empties',*near,deg=85,empties=-.012);shot('rear_rounds',*near,deg=85,rounds=-.018)
shot('front_open',[10,2.2,4.4],[1,.8,.35],13,1000,760,deg=85)
print('DONE')
