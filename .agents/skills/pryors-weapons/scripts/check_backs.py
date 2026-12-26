"""blender -b --factory-startup -P check_backs.py -- <weapon folder> : looks from 14 sides at each level, whole, and each piece alone; the back of a face shows red.
Red seen from outside means a hole or a piece inside out."""
import bpy,sys,os,math,json,numpy as np
from mathutils import Vector
W=os.path.abspath(sys.argv[sys.argv.index('--')+1]);d=np.load(W+'/levels.npz');bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;out=W+'/img/backs';os.makedirs(out,exist_ok=True)
m=bpy.data.materials.new('m');m.use_nodes=True;n=m.node_tree;n.nodes.clear();g=n.nodes.new('ShaderNodeNewGeometry');x=n.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=(0,1,0,1);x.inputs[7].default_value=(1,0,0,1);e=n.nodes.new('ShaderNodeEmission');o=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(g.outputs['Backfacing'],x.inputs[0]);n.links.new(x.outputs[2],e.inputs[0]);n.links.new(e.outputs[0],o.inputs[0])
sc.render.engine='BLENDER_EEVEE_NEXT';sc.eevee.taa_render_samples=1;sc.view_settings.view_transform='Raw';sc.render.film_transparent=True;sc.render.resolution_x,sc.render.resolution_y=1000,520;sc.world=bpy.data.worlds.new('w');sc.render.filter_size=.01
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=1000
for L in range(4):
    for what in ['all']+sorted(set(d['obj0'].tolist())):
        if what!='all' and L:continue
        q=np.ones(len(d[f'p{L}']),bool) if what=='all' else d[f'obj{L}']==what;p=d[f'p{L}'][q];me=bpy.data.meshes.new('x');me.from_pydata(p.reshape(-1,3).tolist(),[],np.arange(len(p)*3).reshape(-1,3).tolist());me.materials.append(m);ob=bpy.data.objects.new('x',me);sc.collection.objects.link(ob);c=Vector(((p.min((0,1))+p.max((0,1)))/2).tolist());r=[]
        for i,v in enumerate([(0,-1,0),(0,1,0),(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(1,-1,.6),(1,1,.6),(-1,-1,.6),(-1,1,.6),(1,-1,-.7),(1,1,-.7),(-1,-1,-.7),(-1,1,-.7)]):
            v=Vector(v).normalized();cam.location=c+v*200;cam.rotation_euler=v.to_track_quat('Z','Y').to_euler();cam.data.ortho_scale=1.1*float(np.linalg.norm(np.ptp(p.reshape(-1,3),axis=0)));f=f'{out}/{L}_{what}_{i:02}.png';sc.render.filepath=f;bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(f);a=np.empty(im.size[0]*im.size[1]*4,'f4');im.pixels.foreach_get(a);a=a.reshape(-1,4);s=a[:,3]>.5;r.append(round(100*float((a[s,0]>.5).mean()),2));bpy.data.images.remove(im)
        print(f'BACKS L{L} {what}: % red per side',r);bpy.data.objects.remove(ob)
