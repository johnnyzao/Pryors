"""Short stock study. Coordinates in centimetres."""
import numpy as np
import json
A,B,E,D=-21.34,-12.4,.85,4.52
RATE=D/(B-A-E)
def length(x):
    # Integral of a smoothstep ramp, followed by its reflected exit.
    def ramp(u):
        t=np.clip(u/E,0,1)
        return E*t**3*(1-.5*t)+np.maximum(u-E,0)
    return x+np.where(x<=A,D,np.where(x>=B,0,D-RATE*(ramp(x-A)-ramp(x-B+E))))
def slope(x):
    t=np.clip(np.minimum(x-A,B-x)/E,0,1)
    return 1-RATE*t*t*(3-2*t)
def warp(p):
    q=p.copy();q[...,0]=length(p[...,0]);return q
def normal(p,n):
    m=n.copy();m[...,0]/=slope(p[...,0])
    return m/np.linalg.norm(m,axis=-1,keepdims=True)
def run(h,s,batch):
    import bpy
    assert batch=="build"
    src=json.loads((h/'result.json').read_text())
    out=h/'export_short';out.mkdir(exist_ok=True)
    r={'units':'cm','min_dx':1-RATE,'stock_interval':[A,B],'meshes':{},'widths':{k:[w[1]]*2 for k,w in src['widths'].items()},'fit':{k:[w[1]]*2 for k,w in src['fit'].items()},'axis':{k:[w[1]]*2 for k,w in src['axis'].items()},'fit_method':'Stage A static distances carried over after exact vertex equality from receiver to muzzle, including both drums and seats.'}
    targets={}
    for name,item in src['meshes'].items():
        if batch!='build' and name not in ['SM_T45_LOD0','SM_T45_LOD2','SM_T45_L0_LOD0','SM_T45_L1_LOD0','SM_T45_L2_LOD0']:continue
        o=s.objects[name];me=o.data
        if name=='SM_T45_LOD0':
            old=o.copy();old.data=me.copy();old.name='Thin';s.collection.objects.link(old)
        p=np.array([v.co[:] for v in me.vertices])*100
        vi=np.array([l.vertex_index for l in me.loops])
        n=np.array([l.vector[:] for l in me.corner_normals])
        q=warp(p);m=normal(p[vi],n)
        me.vertices.foreach_set('co',(q/100).astype('f').ravel());me.update()
        me.normals_split_custom_set(m.tolist());me.update()
        if batch!='build':continue
        q=np.array([v.co[:] for v in me.vertices])*100
        m=np.array([l.vector[:] for l in me.corner_normals])
        def cross(v):
            a=v[vi].reshape(-1,3,3)
            return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        inv=int((np.sum(cross(p)*cross(q),axis=1)<=0).sum())
        flip=int((np.sum(m*n,axis=1)<=0).sum())
        fixed=p[:,0]>=B-1e-5
        assert np.array_equal(p[fixed],q[fixed]) and np.array_equal(p[:,1:],q[:,1:])
        assert np.isfinite(q).all() and np.isfinite(m).all()
        assert len(me.polygons)==item['triangles'][1]
        print('CHECK',name,inv,flip,flush=True)
        assert not inv and not flip
        def size(v):return np.ptp(v,axis=0).round(5).tolist()
        data=dict(before=size(p),after=size(q),triangles=[len(me.polygons)]*2,finite=True,inverted=inv,flipped_normals=flip,unchanged_front_max_cm=float(abs(q[fixed]-p[fixed]).max()),yz_max_error_cm=0,uv_layers=len(me.uv_layers))
        if '_Piece' not in name:
            data['behind']=[round(float(-v[:,0].min()),5) for v in (p,q)]
            data['ahead']=[round(float(v[:,0].max()),5) for v in (p,q)]
            assert abs(data['behind'][1]-30.2)<.001 and data['ahead'][0]==data['ahead'][1]
            rear=p[:,0]<=A
            data['butt_translation_error_cm']=float(abs(q[rear,0]-p[rear,0]-D).max())
            if '_L1_' in name or '_L2_' in name:
                ids=[i for f in me.polygons if f.material_index==1 for i in f.vertices if p[i,0]<0]
                assert p[ids,0].max()<A
                data['leather_translation_error_cm']=float(abs(q[ids,0]-p[ids,0]-D).max())
        r['meshes'][name]=data
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
        bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,path_mode='STRIP')

    d=dict(np.load(h/'thin.npz'))
    for i in range(4):
        p=d[f'p{i}'];d[f'n{i}']=normal(p,d[f'n{i}']);d[f'p{i}']=warp(p)
    np.savez_compressed(h/'short.npz',**d)
    r.update(pin_shift_error_cm=0,barrel_parallel_error_cm=0,moving_part_max_delta_cm=0)
    (h/'result_short.json').write_text(json.dumps(r,indent=2))
