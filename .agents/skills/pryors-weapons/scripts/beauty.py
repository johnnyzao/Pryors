"""Pictures of the finished weapon in Blender, same light and cameras for every version.
blender -b --factory-startup -P beauty.py -- outdir <what> shot,shot   what = new:L[:skin] | old | wire:L | pair
Camera and light are in weapon space (muzzle +X). Cycles, no shadow painted anywhere."""
import bpy,sys,os,math,json,numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out,W,what,shots=a[0],os.path.abspath(a[1]),a[2].split(':'),a[3].split(',');T=W+'/textures/T_'+os.path.basename(W)+'_'
SHOTS=dict(full=((16.7,0,8),(-.32,-1,.16),92,1920,1000),back=((16.7,0,8),(.32,1,.2),92,1920,1000),body=((11,0,7),(-.25,-1,.10),30,1600,1200),bodyR=((11,0,8),(.25,1,.14),30,1600,1200),front=((42,0,14),(.42,-1,.34),36,1600,1200),top=((14,0,16),(-.75,-1,.75),30,1600,1200),fp=((16,0,12),(-1,-.42,.42),40,1600,1200),far=((16.7,0,8),(-.32,-1,.16),92,1920,1000))
# the cameras were set on the MK4-A; the same framing follows the box of each weapon
_l=np.load(W+'/levels.npz')['p0'].reshape(-1,3);_a,_b=_l.min(0),_l.max(0);_s=float(_b[0]-_a[0])/83.91;_A,_B=np.array((-25.25,-4.8,-10.16)),np.array((58.66,4.8,22.25))
fit=lambda c:tuple(float(_a[i]+(c[i]-_A[i])/(_B[i]-_A[i])*(_b[i]-_a[i])) for i in range(3))
SHOTS={k:(fit(v[0]),v[1],v[2]*_s*float(os.environ.get('WIDE',1)),v[3],v[4]) for k,v in SHOTS.items()}
if os.path.exists(W+'/shots.json'):SHOTS.update({k:tuple(v) for k,v in json.load(open(W+'/shots.json')).items()})   # own cameras in weapon cm: centre, direction, width, picture size
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def img(p,cs):i=bpy.data.images.load(p,check_existing=True);i.colorspace_settings.name=cs;return i
def material(col,nor,orm,flip=False,ao=True):
    m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree;L=n.links;b=n.nodes['Principled BSDF']
    def tex(p,cs):t=n.nodes.new('ShaderNodeTexImage');t.image=img(p,cs);t.interpolation='Linear';return t
    c=tex(col,'sRGB');L.new(c.outputs[0],b.inputs['Base Color']);r=tex(orm,'Non-Color');s=n.nodes.new('ShaderNodeSeparateColor');L.new(r.outputs[0],s.inputs[0]);L.new(s.outputs[1],b.inputs['Roughness']);L.new(s.outputs[2],b.inputs['Metallic'])
    k=n.nodes.new('ShaderNodeNormalMap');L.new(tex(nor,'Non-Color').outputs[0],k.inputs[1]);L.new(k.outputs[0],b.inputs['Normal']);return m
def mesh(name,p,uv,nr,mat,obj=None):
    m=bpy.data.meshes.new(name);k=np.round(p.reshape(-1,3)*500).astype(int);_,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1,3);ok=(inv[:,0]!=inv[:,1])&(inv[:,1]!=inv[:,2])&(inv[:,0]!=inv[:,2])
    m.from_pydata(p.reshape(-1,3)[ix].tolist(),[],inv[ok].tolist());m.uv_layers.new(name='UVMap').data.foreach_set('uv',uv[ok].reshape(-1).astype('f4'));m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));m.update()
    if len(m.polygons)==ok.sum():m.normals_split_custom_set(nr[ok].reshape(-1,3).tolist())
    m.materials.append(mat);o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);return o
if what[0] in('new','wire'):
    L=what[1];d=np.load(W+'/levels.npz');o=mesh('new',d['p'+L],d['uv'+L],d['n'+L],material(T+('TestSkin' if len(what)>2 else 'BaseColor')+'.png',T+'Normal.png',T+('TestSkinORM' if len(what)>2 else 'ORM')+'.png'))
else:   # what the game draws today: the fallback of the Nanite mesh with its own 4K sheets
    U=os.environ['OLD_TEX'];mt=material(U+'BaseColor.png',U+'Normal.png',U+'RM.png')
    for f in os.environ['OLD_JSON'].split(','):
        for s in json.load(open(f)):
            if s['lod']:continue
            t=np.array(s['t']).reshape(-1,3);v=np.array(s['v'])*(1,-1,1);n=np.array(s['n'])*(1,-1,1);uv=np.array(s['uv'])*(1,-1)+(0,1);o=mesh('old',v[t],uv[t],n[t],mt)
if what[0]=='wire' or os.environ.get('WIRE'):
    for o in [o for o in sc.objects if o.type=='MESH']:
        g=bpy.data.materials.new('g');g.use_nodes=True;b=g.node_tree.nodes['Principled BSDF'];b.inputs[0].default_value=(.35,.36,.38,1);b.inputs['Roughness'].default_value=.6
        n=g.node_tree;w=n.nodes.new('ShaderNodeWireframe');w.use_pixel_size=True;w.inputs[0].default_value=1.1;x=n.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=(.35,.36,.38,1);x.inputs[7].default_value=(0,.02,.05,1);n.links.new(w.outputs[0],x.inputs[0]);n.links.new(x.outputs[2],b.inputs[0]);o.data.materials[0]=g
sc.render.engine='CYCLES';sc.cycles.device='GPU';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
for q in pr.devices:q.use=q.type=='OPTIX'
sc.cycles.samples=int(os.environ.get('SAMPLES',64));sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=float(os.environ.get('EXPOSURE',.3))
w=sc.world=bpy.data.worlds.new('w');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.105,.115,1)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.clip_end=5000;cam.data.lens=70
def light(d,size,power,col,c):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=col;o=bpy.data.objects.new('l',l);sc.collection.objects.link(o);o.location=Vector(c)+Vector(d);o.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler();return o
for sh in shots:
    c,d,width,rx,ry=SHOTS[sh];d=Vector(d).normalized();cam.location=Vector(c)+d*width*70/36;cam.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    q=-1 if d.y<0 else 1;ls=[light((-30,q*70,95),(120,30),180000,(1,.97,.93),c),light((90,q*60,20),(20,90),70000,(.85,.92,1),c),light((-100,q*30,30),(20,100),70000,(1,.9,.8),c),light((0,-q*80,60),(140,20),90000,(.8,.9,1),c)]
    sc.render.resolution_x,sc.render.resolution_y=rx,ry;sc.render.filepath=os.path.join(out,'_'.join([('wire' if os.environ.get('WIRE') else '')+what[0]+(what[1] if len(what)>1 else ''),'skin' if len(what)>2 else '',sh]).replace('__','_')+'.png');bpy.ops.render.render(write_still=True)
    for l in ls:bpy.data.objects.remove(l)
