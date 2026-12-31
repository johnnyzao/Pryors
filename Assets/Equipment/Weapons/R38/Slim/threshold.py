import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build import *
out=D/'jogo'
for suffix in ('','_Fixed'):
    name=f'SM_R38_L2{suffix}_LOD0.fbx'
    o=read(E/name)
    m=o.data
    p,i,n,u=data(m)
    t=p[i].reshape(-1,3,3)
    area=np.linalg.norm(cross(t),axis=1)
    tiny=(area>.0000938)&(area<.0000942)
    assert tiny.sum()==2
    q=p.copy()
    for a,b,c in t[tiny]:
        v=a-(b+c)/2
        q[np.linalg.norm(p-a,axis=1)<.00001]+=.001*v/np.linalg.norm(v)
    print('CHECK',name,(area<=.0001).sum(),(np.linalg.norm(cross(q[i]),axis=1)<=.0001).sum(),flush=True)
    assert (np.linalg.norm(cross(q[i]),axis=1)<=.0001).sum()==(area<=.0001).sum()-2
    assert (cross(q[i])*cross(p[i])).sum(1).min()>0
    m.vertices.foreach_set('co',(q*.01).astype('f').ravel())
    m.update()
    m.normals_split_custom_set(n.tolist())
    bpy.ops.export_scene.fbx(filepath=str(out/name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
    r,j,h,v=data(read(out/name).data)
    assert np.abs(q[i]-r[j]).max()<.00001 and abs(u-v).max()<.00001
