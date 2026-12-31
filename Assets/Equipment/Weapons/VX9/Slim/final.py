import bpy,sys,numpy as np,json
from pathlib import Path
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(H),str(H.parents[2]/'Assets/Equipment/Weapons/Pull')]
from parts import cut,write
from shape import *
D=np.load(H.parents[2]/'Assets/Equipment/Weapons/VX9/Base/levels.npz')
R=json.loads((H/'result.json').read_text())
E=H/'export'
for l in range(4):
    names={i:str(D[f'chart{l}'][j]).split('/')[0] for i,j in zip(*np.unique(D[f'part{l}'],return_index=True))}
    body,mag=[bpy.data.objects[f'VX9_{s}_L{l}'] for s in ('body','mag')]
    for o in (body,mag):
        o.hide_viewport=False;o.hide_set(False);me=o.data
        v=np.array([x.co[:] for x in me.vertices])*100;vi=np.array([x.vertex_index for x in me.loops]);tri=vi.reshape(-1,3)
        n=np.array([x.vector[:] for x in me.corner_normals]);w=v.copy();m=n.copy()
        ids=np.array([x.value for x in me.attributes['part'].data]);owner=np.zeros(len(v),int);owner[vi]=np.repeat(ids,3)
        for i in np.unique(owner):
            b=owner==i;u=v[b];c=(u.min(0)+u.max(0))/2
            w[b]=warp(u,names[i],c);m[b[vi]]=normal(None,n[b[vi]],names[i],c)
        me.vertices.foreach_set('co',(w/100).astype('f').ravel());me.update();me.normals_split_custom_set(m.tolist())
        if o==body:
            keep=[names[i]=='handle' for i in ids]
            if any(keep):
                last=cut(o,keep,'Handle');write(cut(o,[not x for x in keep],'Open'),str(E),f'SM_VX9_Open_LOD{l}')
                mask=np.array(keep)
                R.setdefault('handle',{})[l]=[np.ptp(a[tri[mask]].reshape(-1,3),0).tolist() for a in (v,w)]
            else:write(o,str(E),f'SM_VX9_Open_LOD{l}')
            write(last,str(E),f'SM_VX9_Handle_LOD{l}')
    for suffix,obs in [('',[body,mag]),('_Fixed',[body]),('_Piece',[mag])]:
        name=f'SM_VX9{suffix}_LOD{l}'
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs:o.select_set(True)
        bpy.context.view_layer.objects.active=obs[0]
        bpy.ops.export_scene.fbx(filepath=str(E/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
        q=R['meshes'][name];q['raw_triangles']=q['triangles'];q['triangles']=[sum(len(o.data.polygons) for o in obs)]*2
R['moving_part']='Handle and magazine. The pull chart supersedes the historical handoff.'
(H/'result.json').write_text(json.dumps(R,indent=2))
