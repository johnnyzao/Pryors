import sys,json,bpy
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));sys.dont_write_bytecode=True
from shape import *
B=H.parents[2]/'Assets/Equipment/Weapons/PX9S'
E=H/'export';E.mkdir(exist_ok=True)
d=dict(np.load(B/'Base/levels.npz'))
R={'units':'cm','files':{},'base':[]}
def bounds(p):
    p=p.reshape(-1,3)
    return p.min(0),p.max(0)
def check(a,b,n,m):
    def face(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    def flips(x,y):return int(((x*y).sum(-1)<0).sum())
    r=dict(triangles=[len(a),len(b)],reversed=flips(face(a),face(b)),flippedNormals=flips(n,m),finite=bool(all(np.isfinite(t).all() for t in (a,b,n,m))),sizes=[np.ptp(t.reshape(-1,3),0).astype(float).round(5).tolist() for t in (a,b)])
    assert r['finite'] and not r['reversed'] and not r['flippedNormals'] and abs(r['sizes'][0][0]-r['sizes'][1][0])<.1,r
    return r
def metrics(p,c):
    def box(*names):return bounds(p[np.isin(c,names)])
    def width(*names):
        l,h=box(*names);return h[1]-l[1]
    def mid(*names):return np.mean(box(*names),0)[1:].tolist()
    return dict(grip=width('frame','plateL','plateR'),receiver=width('slidefront','sliderear'),magazine=width('mag'),stock=None,handguard=None,slideFrameGap=box('sliderear')[0][2]-box('frame')[1][2],magSeatGap=box('wellrim')[0][2]-box('mag')[1][2],axisYZ={k:mid(*v) for k,v in dict(barrel=['barrel'],silencer=['tube'],bore=['bore'],front=['post'],rear=['sightL','sightR']).items()})
lookup=[]
def key(v):return tuple(np.rint(v*1000).astype(int))
for i in range(4):
    a,n,c=[d[k+str(i)] for k in ('p','n','chart')]
    c=np.array([s.split('/')[0] for s in c])
    b,m=warp(a),normal(a,n)
    table={}
    for name in pins:
        mask=c==name
        if not mask.any():continue
        center=np.mean(bounds(a[mask]),0)
        b[mask]=warp(a[mask],name,center);m[mask]=n[mask]
        for x,y in zip(a[mask].reshape(-1,3),b[mask].reshape(-1,3)):table[key(x)]=y[0]
    lookup.append(table)
    R['base'].append(check(a,b,n,m))
    if i==0:R['sections']=[metrics(t,c) for t in (a,b)]
    d['p'+str(i)],d['n'+str(i)]=b,m.astype(n.dtype)
np.savez_compressed(H/'thin.npz',**d)
def save():
    (H/'result.json').write_text(json.dumps(R,indent=2,default=float))
save()
def read(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f),axis_forward='-Y',axis_up='Z',use_manual_orientation=True)
    data={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH':continue
        o.select_set(True)
        assert np.allclose(o.matrix_world,np.eye(4),atol=.00001)
        me=o.data
        data[o.name]=(me,np.array([v.co[:] for v in me.vertices])*100,np.array([v.vector[:] for v in me.corner_normals]),np.array([v.vertex_index for v in me.loops]),[np.array([v.uv[:] for v in u.data]) for u in me.uv_layers])
    return data
for f in sorted(B.glob('*/export/SM_PX9S*.fbx')):
    source=read(f)
    i=int(f.stem[-1]);expected={};count=0
    for name,(me,a,n,idx,uv) in source.items():
        b=warp(a);m=normal(a,n)
        mask=np.zeros(len(a),bool)
        for j,x in enumerate(a):
            k=key(x)
            if k in lookup[i]:b[j,0]=lookup[i][k];mask[j]=True
        count+=int(mask.sum())
        m[mask[idx]]=n[mask[idx]]
        me.vertices.foreach_set('co',(b/100).astype('f').ravel());me.update()
        me.normals_split_custom_set(m.tolist())
        expected[name]=b[idx]
    bpy.ops.export_scene.fbx(filepath=str(E/f.name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
    out=read(E/f.name)
    assert source.keys()==out.keys()
    rows=[]
    for name,(_,q,r,z,u) in out.items():
        _,a,n,idx,uv=source[name]
        assert np.allclose(q[z],expected[name],atol=.0001) and len(uv)==len(u) and all(np.allclose(x,y,atol=.00001) for x,y in zip(uv,u)),f
        rows.append((a[idx].reshape(-1,3,3),q[z].reshape(-1,3,3),n,r))
    result=dict(check(*(np.concatenate(t) for t in zip(*rows))),objects=list(out),uvLayers=len(u),pinVertices=count)
    if f.stem==f'SM_PX9S_LOD{i}':assert result['triangles']==R['base'][i]['triangles']
    R['files'][f.name]=result
assert len(R['files'])==40
save()
(H/'complete.marker').touch()
print('VERIFIED',len(R['files']))
