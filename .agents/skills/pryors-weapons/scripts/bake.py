"""Passes the HD to the clean mesh. blender -b --factory-startup -P bake.py -- <weapon folder> <hd.blend> <size>
Writes <weapon>/bake/*.npy (float): normal (tangent, OpenGL), ao, data (roughness, metal, pointiness) and hit (which reach found the HD).
Rays start 'reach' cm outside the clean face and go twice as far; a near pass wins over a far one, so small parts do not print on their neighbours."""
import bpy,sys,os,json,time,math,numpy as np
from mathutils import Matrix
W,HD,S=sys.argv[sys.argv.index('--')+1:][:3];S=int(S);W=os.path.abspath(W);t0=time.time();os.makedirs(W+'/bake',exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
with bpy.data.libraries.load(os.path.abspath(HD)) as (a,b):b.objects=[o for o in a.objects]
hd=[o for o in b.objects if o and o.type=='MESH' and len(o.data.polygons)>1000]
for o in hd:sc.collection.objects.link(o);o.parent=None;o.matrix_world=Matrix.Rotation(math.pi,4,'Z')@o.matrix_world
print('HD',[(o.name,len(o.data.polygons)) for o in hd])
# clean mesh, each chart once
d=np.load(W+'/levels.npz');j=json.load(open(W+'/uv.json'));ch=j['chart0'];first={};keep=np.zeros(len(ch),bool)
for i,(c,p) in enumerate(zip(ch,d['part0'])):keep[i]=first.setdefault(c,p)==p
P,U,N,pt=d['p0'][keep],d['uv0'][keep],d['n0'][keep],d['part0'][keep]
key=np.concatenate([np.round(P.reshape(-1,3)*500).astype(np.int64),np.repeat(pt,3)[:,None]],1);_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1,3);ok=(inv[:,0]!=inv[:,1])&(inv[:,1]!=inv[:,2])&(inv[:,0]!=inv[:,2])
m=bpy.data.meshes.new('low');m.from_pydata((P.reshape(-1,3)[ix]/100).tolist(),[],inv[ok].tolist());m.uv_layers.new(name='UVMap').data.foreach_set('uv',U[ok].reshape(-1).astype('f4'))
m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));m.update();m.normals_split_custom_set(N[ok].reshape(-1,3).tolist());low=bpy.data.objects.new('low',m);sc.collection.objects.link(low)
mat=bpy.data.materials.new('bake');mat.use_nodes=True;m.materials.append(mat);nd=mat.node_tree.nodes.new('ShaderNodeTexImage');mat.node_tree.nodes.active=nd
# the HD materials give colour and data as light
sw=[]
for mt in {s.material for o in hd for s in o.material_slots if s.material}:
    nt=mt.node_tree;bs=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0];out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
    e1=nt.nodes.new('ShaderNodeEmission');e2=nt.nodes.new('ShaderNodeEmission');cb=nt.nodes.new('ShaderNodeCombineColor');g=nt.nodes.new('ShaderNodeNewGeometry')
    def src(sock,to):
        i=bs.inputs[sock]
        if i.is_linked:nt.links.new(i.links[0].from_socket,to)
        elif hasattr(i.default_value,'__len__'):to.default_value=i.default_value
        else:to.default_value=i.default_value if to.type=='VALUE' else (i.default_value,)*4
    src('Base Color',e1.inputs[0]);src('Roughness',cb.inputs[0]);src('Metallic',cb.inputs[1]);nt.links.new(g.outputs['Pointiness'],cb.inputs[2]);nt.links.new(cb.outputs[0],e2.inputs[0]);sw.append((nt,out,bs,e1,e2))
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='GPU';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='OPTIX';pr.get_devices()
for q in pr.devices:q.use=q.type=='OPTIX'
sc.render.use_persistent_data=True;cy.use_denoising=False;sc.world=bpy.data.worlds.new('w');sc.world.light_settings.distance=.03
b=sc.render.bake;b.use_selected_to_active=True;b.margin=0;b.use_clear=True;b.normal_space='TANGENT'
for o in hd:o.select_set(True)
low.select_set(True);bpy.context.view_layer.objects.active=low
def run(kind,ty,smp,reach,mode=2):
    for nt,out,bs,e1,e2 in sw:nt.links.new((bs,e1,e2)[0 if ty!='EMIT' else mode].outputs[0],out.inputs[0])
    im=bpy.data.images.new(kind,S,S,alpha=True,float_buffer=True,is_data=True);im.generated_color=(0,0,0,0);nd.image=im;cy.samples=smp
    b.cage_extrusion=reach/100;b.max_ray_distance=2*reach/100;bpy.ops.object.bake(type=ty);a=np.empty(S*S*4,'f4');im.pixels.foreach_get(a);bpy.data.images.remove(im);return a.reshape(S,S,4)
A={}   # the data pass says which reach found the HD: a missed normal comes back flat, not empty
for n,reach in enumerate((.08,.35),1):
    a=run('data','EMIT',2,reach,2);H=A.setdefault('hit',np.zeros((S,S),'u1'));q=(H==0)&(a[...,:3].sum(-1)>1e-4);H[q]=n
    A.setdefault('data',np.zeros((S,S,3),'f4'))[q]=a[...,:3][q]
    for kind,ty,smp,mode in(('normal','NORMAL',4,0),('ao','AO',32,0)):
        a=run(kind,ty,smp,reach,mode);A.setdefault(kind,np.zeros((S,S,3),'f4'))[q]=a[...,:3][q]
    print('reach',reach,'found',round(float(q.mean()),3),round(time.time()-t0),'s',flush=True)
for k,v in A.items():np.save(f'{W}/bake/{k}.npy',v if k=='hit' else v.astype('f2'))
print('BAKED',round(time.time()-t0))
