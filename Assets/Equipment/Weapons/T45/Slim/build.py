import bpy,sys,json,numpy as np,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons/T45'
sys.dont_write_bytecode=True
sys.path.insert(0,str(H))
from shape import warp,normal,K
from mathutils.bvhtree import BVHTree
for file,digest in [('levels.npz','424b370b19e5e6db37d0d3d5a08da02bc3b474d603458849a7c4a07d8f848afb'),('uv.json','8350a6ef8e2d536d7dc511044b87cdf9b9f2168ca48857b087583149dc8308c1')]:
    assert hashlib.sha256((A/'Base'/file).read_bytes()).hexdigest()==digest
D=dict(np.load(A/'Base'/'levels.npz'))
names=np.array(json.loads((A/'Base'/'uv.json').read_text())['names'])
bpy.ops.wm.open_mainfile(filepath=str(A/'Levels/levels.blend'),load_ui=False)
S=bpy.context.scene
for im in bpy.data.images:
    if im.source=='FILE':
        im.filepath=str(A/('Levels' if 'Parts' in im.name else 'Base')/'textures'/im.name)
        im.reload()
for o in S.objects:o.hide_render=True;o.hide_viewport=False
(H/'export').mkdir(exist_ok=True)
R={'units':'cm','meshes':{},'widths':{},'fit':{},'axis':{}}
def span(p):return np.ptp(p.reshape(-1,3),axis=0).round(6).tolist()
def check(name,p,q,n,m):
    def cross(a):return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    bad=int((np.sum(cross(p)*cross(q),axis=1)<=0).sum())
    flip=int((np.sum(n*m,axis=-1)<=0).sum())
    finite=all(np.isfinite(a).all() for a in (p,q,n,m))
    R['meshes'][name]=dict(before=span(p),after=span(q),triangles=[len(p),len(q)],inverted=bad,flipped_normals=flip,finite=finite)
    assert finite and not bad and not flip and len(p)==len(q) and np.allclose(p[...,0],q[...,0]),(name,bad,flip)
def export(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=str(H/'export'/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,path_mode='STRIP')
    o.hide_render=True
def base(name,p,n,uv):
    me=bpy.data.meshes.new(name)
    me.from_pydata((p.reshape(-1,3)*.01).tolist(),[],np.arange(p.size//3).reshape(-1,3).tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype('f').ravel())
    me.materials.append(bpy.data.materials['M_T45'])
    me.shade_smooth();me.normals_split_custom_set(n.reshape(-1,3).tolist())
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o);o.hide_render=True
    return o
def gap(a,b):
    def one(a,b):
        tree=BVHTree.FromPolygons(b.reshape(-1,3).tolist(),np.arange(len(b)*3).reshape(-1,3).tolist(),all_triangles=True)
        return min(tree.find_nearest(v)[3] for v in np.unique(a.reshape(-1,3),axis=0))
    return min(one(a,b),one(b,a))
def section(p):
    a=p.reshape(-1,3);b=np.roll(p,1,axis=1).reshape(-1,3)
    k=(a[:,2]<=0)&(b[:,2]>0)
    a,b=a[k],b[k]
    return float(np.ptp(a[:,1]-a[:,2]*(b[:,1]-a[:,1])/(b[:,2]-a[:,2])))
for L in range(4):
    p,n,uv,ids=[D[k+str(L)] for k in ('p','n','uv','part')]
    labels=names[ids];q=p.copy();m=n.copy();lookup={};centres={}
    for part in np.unique(labels):
        k=labels==part;a=p[k].reshape(-1,3);c=(a.min(0)+a.max(0))/2;centres[part]=c
        q[k]=warp(p[k],part,c);m[k]=normal(p[k],n[k],part,c)
        if part.startswith('pin') or part in ('grip','fore','drum'):
            lookup.update(dict.fromkeys(map(tuple,np.rint(a*1000).astype(int)),part))
    from mathutils.kdtree import KDTree
    tree=KDTree(p.size//3)
    for j,v in enumerate(p.reshape(-1,3)):tree.insert(v,j//3)
    tree.balance()
    def classify(v):
        _,j,d=tree.find(v)
        return labels[j] if d<.0002 else 'body'
    if L==0:
        for label,part in zip(('stock','rear_grip','front_grip','handguard','receiver','magazine'),('stock','grip','fore','rail','case','drum')):
            R['widths'][label]=[span(t[labels==part])[1] for t in (p,q)]
            if 'grip' in label:
                w=[section(t[labels==part]) for t in (p,q)]
                assert w[1]>=2.2
                R['widths'][label+'_palm']=w
        for part in ('ribs','stem','bell','rearSight','frontSight','drum'):
            R['axis'][part]=[]
            for t in (p,q):
                a=t[labels==part].reshape(-1,3)
                R['axis'][part].append(((a.min(0)+a.max(0))/2).tolist())
        R['fit']['drum50_top_minus_bridge_top']=[float(t[labels=='drum',:,2].max()-t[labels=='bridge',:,2].max()) for t in (p,q)]
        R['fit']['drum50_to_bridge_vertex_surface']=[gap(t[labels=='drum'],t[labels=='bridge']) for t in (p,q)]
    for suffix,k in [('',labels!=''),('_Fixed',labels!='drum'),('_Piece',labels=='drum')]:
        name=f'SM_T45{suffix}_LOD{L}'
        check(name,p[k],q[k],n[k],m[k])
        if not suffix and L in (0,2):base('Original'+str(L),p,n,uv)
        export(base(name,q[k],m[k],uv[k]))
    D['p'+str(L)]=q;D['n'+str(L)]=m
    for suffix in ('_L0','_L0_Fixed','_L1','_L1_Fixed','_L2_Piece','_L2_Fixed','_L2'):
        name=f'SM_T45{suffix}_LOD{L}'
        o=S.objects[name];me=o.data
        if L==0 and len(suffix)==3:
            old=o.copy();old.data=me.copy();old.name='Original'+suffix;S.collection.objects.link(old)
        a=np.array([v.co[:] for v in me.vertices])*100
        vi=np.array([l.vertex_index for l in me.loops])
        b=np.array([l.vector[:] for l in me.corner_normals])
        tags=np.array([classify(v) for v in a])
        if '_L2' in suffix:tags[tags=='drum']='body'
        x=a.copy();y=b.copy()
        for part in np.unique(tags):
            k=tags==part;c=centres.get(part)
            x[k]=warp(a[k],part,c);y[k[vi]]=normal(None,b[k[vi]],part,c)
        me.vertices.foreach_set('co',(x*.01).astype('f').ravel());me.update()
        me.normals_split_custom_set(y.tolist());me.update()
        tri=lambda v:v[vi].reshape(-1,3,3)
        check(name,tri(a),tri(np.array([v.co[:] for v in me.vertices])*100),b,np.array([l.vector[:] for l in me.corner_normals]))
        if L==0:
            if suffix=='_L2_Piece':piece=[tri(v) for v in (a,x)]
            if suffix=='_L2_Fixed':
                g=np.array([f.material_index for f in me.polygons])==1
                g &= (tri(a)[:,:,0].mean(1)>14)&(tri(a)[:,:,0].mean(1)<24)
                R['fit']['drum65_to_guides_vertex_surface']=[gap(t,tri(v)[g]) for t,v in zip(piece,(a,x))]
            if len(suffix)==3:
                R['axis'][suffix]=[]
                for v in (a,x):
                    end=v[v[:,0]>51.35]
                    R['axis'][suffix].append(((end.min(0)+end.max(0))/2).tolist())
        export(o)
    print('DONE',L,flush=True)
np.savez_compressed(H/'thin.npz',**D)
(H/'result.json').write_text(json.dumps(R,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(H/'study.blend'),relative_remap=False)
