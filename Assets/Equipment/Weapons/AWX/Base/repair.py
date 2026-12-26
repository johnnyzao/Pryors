import bpy,numpy as np,os
d=dict(np.load('original.npz'))
bpy.ops.wm.read_factory_settings(use_empty=True)
for l in '0123':
 if l=='3':
  for k in ['p','n','uv','part','obj','chart']:
   d[k+l]=np.concatenate([d[k+l][~np.char.startswith(d['chart3'],'bitop/')],d[k+'2'][np.char.startswith(d['chart2'],('bitop/'))|np.char.startswith(d['chart2'],'glassR/')|np.char.startswith(d['chart2'],'brakebore/')|np.char.startswith(d['chart2'],'stubtop/')]])
 if l=='3':
  x=d['p3'][:,:,0];x[np.char.startswith(d['chart3'],'brakeC/')[:,None] & (x<84.6)]=81.2
 c=d['chart'+l];q=np.isin(c,['turret/cap1','turretT/cap1'])
 for k in ['p','n','uv']:d[k+l][q]=d[k+l][q,::-1]
 P=d['p'+l];N=d['n'+l];F=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);F/=np.linalg.norm(F,axis=1)[:,None]
 w=(F[:,None]*N).sum(-1)<0;N[w]=F[np.where(w)[0]]
 for ob in np.unique(d['obj'+l]):
  mask=d['obj'+l]==ob; pts=P[mask].reshape(-1,3);part=d['part'+l][mask]
  _,ix,inv=np.unique(np.c_[np.round(pts*500),part.repeat(3)],axis=0,return_index=True,return_inverse=True)
  m=bpy.data.meshes.new('AWX_'+ob+'_L'+l);m.from_pydata((pts[ix]/100).tolist(),[],inv.reshape(-1,3).tolist())
  m.uv_layers.new(name='UVMap').data.foreach_set('uv',d['uv'+l][mask].ravel().astype('f4'))
  m.polygons.foreach_set('use_smooth',[True]*len(part));m.update();m.normals_split_custom_set(N[mask].reshape(-1,3).tolist())
  m.attributes.new('part','INT','FACE').data.foreach_set('value',part.astype('i4'))
  e=bpy.data.objects.new(m.name,m);bpy.context.scene.collection.objects.link(e);e.hide_render=e.hide_viewport=l!='0'
np.savez_compressed('levels.npz',**d)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('base.blend'))

