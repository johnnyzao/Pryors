import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
sys.dont_write_bytecode=True
import shape
A=H.parent
E=A.parents[3]/'output/GR12-rebuild'; E.mkdir(parents=True,exist_ok=True)
d=dict(np.load(A/'Base/levels.npz'))
centres={}; names={}; trees=[]
for i in np.unique(d['part0']):
    m=d['part0']==i
    p=d['p0'][m].reshape(-1,3)
    centres[i]=(p.min(0)+p.max(0))/2
    names[i]=d['chart0'][m][0].split('/')[0]
report={}
def check(a,b,n,q):
    def cross(t):return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return dict(triangles=[len(a),len(b)],nonfinite=int(sum((~np.isfinite(x)).sum() for x in (b,q))),reversed=int((np.sum(cross(a)*cross(b),1)<0).sum()),flipped_normals=int((np.sum(n*q,-1)<0).sum()),cm=[np.ptp(x.reshape(-1,3),0).round(5).tolist() for x in (a,b)])
for l in '0123':
    a=d['p'+l].astype(float); n=d['n'+l].astype(float); b=a.copy();q=n.copy()
    tree=KDTree(len(a))
    for j,c in enumerate(a.mean(1)):tree.insert(c,j)
    tree.balance(); trees.append(tree)
    for i in np.unique(d['part'+l]):
        m=d['part'+l]==i
        b[m]=shape.warp(a[m],names[i],centres[i])
        q[m]=shape.normal(a[m],n[m],names[i],centres[i])
    report['source'+l]=check(a,b,n,q)
    d['p'+l]=b.astype('f');d['n'+l]=q.astype('f')
np.savez_compressed(E/'thin.npz',**d)
def move(o,l):
    me=o.data
    v=np.array([p.co[:] for p in me.vertices])*100
    vi=np.array([u.vertex_index for u in me.loops])
    n=np.array([x.vector[:] for x in me.corner_normals])
    s=np.ones_like(v);t=np.zeros_like(v)
    for f in me.polygons:
        idx=list(f.vertices);c=v[idx].mean(0)
        if f.material_index==0:
            _,j,r=trees[int(l)].find(c)
            if r<.02:
                i=d['part'+l][j];k=names[i];ctr=centres[i]
            else:
                assert 'Piece' in o.name and f.index==0,(o.name,c,r)
                k='box';ctr=c
        else:
            k='choke' if c[0]>49 else 'optic' if c[2]>15 else 'box'
            ctr=c
        s[idx],t[idx]=shape.affine(k,ctr)
    w=v*s+t
    q=n/s[vi];q/=np.linalg.norm(q,axis=1,keepdims=True)
    me.vertices.foreach_set('co',(w*.01).astype('f').ravel());me.update();me.normals_split_custom_set(q.tolist())
    return v[vi].reshape(-1,3,3),w[vi].reshape(-1,3,3),n,q
for folder in ('Base','Levels'):
    bpy.ops.wm.open_mainfile(filepath=str(A/folder/('final.blend' if folder=='Base' else 'levels.blend')))
    for l in '0123':
        if folder=='Base':
            a,b,c=[bpy.data.objects['GR12_'+k+'_L'+l] for k in ('body','mag','handle')]
            groups={'':[a,b,c],'_Fixed':[a],'_Piece':[b],'_Handle':[c]}
        else:groups={o.name[7:-5]:[o] for o in bpy.data.objects if o.type=='MESH' and o.name.endswith('LOD'+l)}
        data={o:move(o,l) for o in set(sum(groups.values(),[]))}
        for suffix,obs in groups.items():
            name='SM_GR12'+suffix+'_LOD'+l
            report[name]=check(*(np.concatenate(x) for x in zip(*(data[o] for o in obs))))
            bpy.ops.object.select_all(action='DESELECT')
            for o in obs:
                o.hide_viewport=False;o.hide_set(False);o.select_set(True)
            bpy.context.view_layer.objects.active=obs[0]
            bpy.ops.export_scene.fbx(filepath=str(A/folder/'export'/(name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
(E/'checks.json').write_text(json.dumps(report,indent=2))


