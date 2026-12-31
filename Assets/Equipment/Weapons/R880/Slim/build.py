import sys,json,bpy,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(D))
from shape import warp,normal,CENTRES,HEIGHT,RADIAL
from mathutils.kdtree import KDTree
A=D.parents[2]/'Assets/Equipment/Weapons/R880'
E=D/'export'
E.mkdir(exist_ok=True)
def status(msg):
    if msg in (D/'STATUS.md').read_text(encoding='utf8'):return
    with (D/'STATUS.md').open('a',encoding='utf8') as f:f.write('\n- '+msg+'\n')
def size(p):return np.ptp(p,axis=0).round(5).tolist()
def pair(p,n=None):return [size(p),size(warp(p,n))]
d=np.load(A/'Base/levels.npz')
p=d['p0'].reshape(-1,3)
names=np.repeat([s.split('/')[0] for s in d['chart0'].astype(str)],3)
zones={k:[a[1] for a in pair(p[names==v],v)] for k,v in dict(stock='stock',handguard='fore',receiver='receiver',magazine='tube').items()}
wrist=p[(names=='stock')&(abs(p[:,0]-1.75)<1.5)]
zones['grip']=[a[1] for a in pair(wrist)]
assert zones['grip'][1]>=2.2
r=dict(units='cm',order=['original','thin'],dimensions=pair(p,names),widths=zones,files={})
print(r,flush=True)
fore=p[names=='fore']
tube=p[names=='tube']
r['pump']={}
for travel in (0,4.5,6.6):
    moved=fore-[travel,0,0]
    assert np.allclose(warp(moved,"fore"),warp(fore,"fore")-[travel,0,0])
    gaps=[moved[:,0].min()-tube[:,0].min(),tube[:,0].max()-moved[:,0].max(),53-moved[:,0].max()]
    r['pump'][travel]=dict(rearTubeMargin_frontTubeMargin_clusterGap=[gaps,gaps],maxSlideError=float(abs(warp(moved,"fore")-warp(fore,"fore")+[travel,0,0]).max()))
for name in ['barrel','tube','sight']:
    q=p[names==name]
    r[name]=[[(v[:,i].min()+v[:,i].max())/2 for i in [1,2]] for v in (q,warp(q,name))]
r['silencer']=None
r['fitValid']=False
r['clampRadialCoverCm']={'barrel':[1.82-1.57,(1.82-1.57)*RADIAL],'tube':[1.9-1.52-.05,(1.9-1.52)*RADIAL-.05*HEIGHT]}
r['frontSightOverlapCm']=[3.43+1.57-4.75,3.43*HEIGHT+1.57*RADIAL-4.75*HEIGHT]
for travel,row in r['pump'].items():
    gap=53.6-fore[:,0].max()+travel
    row['shortTubeFrontMargin']=[gap,gap]
    gap=fore[:,0].min()-24-travel
    row['rearMarginToX24']=[gap,gap]
    row['tubeDiameter']=zones['magazine']
    row['envelopeOnly']=True
from shape import HEIGHT,RADIAL,AXES
from checks import validate
thin=dict(d)
def owners(level):
    coords=d['p'+level].reshape(-1,3)
    labels=np.repeat([s.split('/')[0] for s in d['chart'+level].astype(str)],3)
    normals=d['n'+level].reshape(-1,3)
    thin['p'+level]=warp(coords,labels).reshape(-1,3,3)
    thin['n'+level]=normal(coords,normals,labels).reshape(-1,3,3)
    tree=KDTree(len(coords))
    for i,v in enumerate(coords):tree.insert(v,i)
    tree.balance()
    def lookup(points,faces):
        lab=np.full(len(points),'plain',dtype='U20')
        for i,v in enumerate(points):
            _,j,dist=tree.find(v)
            if dist<.00015:lab[i]=labels[j]
        # Distinguish the level-specific additions and the cut end of the short tube.
        parent=list(range(len(points)))
        def root(i):
            while parent[i]!=i:
                parent[i]=parent[parent[i]];i=parent[i]
            return i
        for a,b,c in faces:
            parent[root(b)]=root(a);parent[root(c)]=root(a)
        ids=np.array([root(i) for i in range(len(points))])
        for k in np.unique(ids[lab=='plain']):
            m=ids==k;q=points[m];lo=q.min(0);hi=q.max(0);x,y,z=(lo+hi)/2
            name='plain'
            if abs(lo[0]-23.7)<.02 and abs(hi[0]-53.6)<.02:name='tube'
            elif lo[0]>69:name='choke'
            elif lo[0]>52.8:
                name='holder'
                if lo[0]>53.65 and hi[0]<65.6:
                    name='upper' if z> -1.25 else 'lower' if z< -3 else 'side'
                if lo[0]>65.9 and hi[0]<66.8:
                    name='upper' if z> -1.25 else 'lower' if z< -3 else 'side'
            elif abs(x-14.5)<.01 and abs(z-9)<.02:name='dot'
            elif abs(x-12)<.02 and 5.9<z<6.8:name='optic12'
            elif abs(x-14.1)<.02 and 5.9<z<6.8:name='optic14'
            elif abs(x-11.9)<.02 and 7<z<7.3:name='dial'
            if name!='plain':lab[m]=name
            if src.name=='SM_R880_L2_LOD0.fbx':print('EXTRA',name,lo.round(3),hi.round(3))
        return lab
    return lookup
lookups={str(i):owners(str(i)) for i in range(4)}
np.savez_compressed(D/'thin.npz',**thin)
r['heightFactor']=HEIGHT
r['radialFactor']=RADIAL
bpy.ops.wm.read_factory_settings(use_empty=True)
def read(path):
    bpy.data.batch_remove(list(bpy.data.objects)+list(bpy.data.meshes)+list(bpy.data.materials))
    bpy.ops.import_scene.fbx(filepath=str(path),use_custom_normals=True)
    return {o.name:data(o) for o in bpy.context.scene.objects if o.type=='MESH'}
def data(o):
    m=o.data
    v=np.array([v.co[:] for v in m.vertices])*100
    f=np.array([t.vertices[:] for t in m.loop_triangles])
    n=np.array([c.vector[:] for c in m.corner_normals])
    uv=[np.array([j.uv[:] for j in l.data]) for l in m.uv_layers]
    return o,m,v,f,n,uv
def cross(v,f):
    a,b,c=v[f].transpose(1,0,2)
    return np.cross(b-a,c-a)
for src in sorted(A.glob('*/export/SM_R880*.fbx')):
    lookup=lookups[src.stem[-1]]
    items=read(src)
    for o,m,v,f,n,uv in items.values():
        if src.name=='SM_R880_LOD0.fbx':assert np.allclose(size(np.vstack([i[2] for i in items.values()])),size(p),atol=.001),size(v)
        cx=lookup(v,f)
        q=warp(v,cx)
        idx=[l.vertex_index for l in m.loops]
        ni=normal(v[idx],n,cx[idx])
        m.vertices.foreach_set('co',np.ascontiguousarray(q/100,dtype='f').ravel())
        m.update()
        m.normals_split_custom_set(ni.tolist())
    dst=E/src.name
    bpy.ops.export_scene.fbx(filepath=str(dst),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,path_mode='STRIP')
    out=read(dst)
    assert items.keys()==out.keys()
    parts={}
    for key,(_,_,v,f,n,uv) in items.items():
        q=warp(v,lookup(v,f))
        _,_,a,b,c,u=out[key]
        assert np.array_equal(f,b) and np.allclose(q,a,atol=.0001)
        assert len(uv)==len(u) and all(np.allclose(i,j,atol=1e-6) for i,j in zip(uv,u))
        if src.name in ('SM_R880_L2_LOD0.fbx','SM_R880_LOD0.fbx'):
            validate(r,src.name,key,v,a,lookup(v,f))
        dot=(cross(v,f)*cross(a,b)).sum(1)
        report=dict(triangles=[len(f),len(b)],dimensions=[size(v),size(a)],inverted=int((dot<0).sum()),flipped=int(((n*c).sum(1)<0).sum()),finite=bool(np.isfinite(a).all() and np.isfinite(c).all()),uvLayers=len(u))
        edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
        dv=v[edges[:,1]]-v[edges[:,0]]
        da=a[edges[:,1]]-a[edges[:,0]]
        mask=(abs(dv[:,0])>.1)&(np.linalg.norm(dv[:,1:],axis=1)<1e-6)
        tilt=np.degrees(np.arctan2(np.linalg.norm(da[mask,1:],axis=1),abs(da[mask,0])))
        report.update(parallelEdges=int(mask.sum()),maxTiltDegrees=float(tilt.max(initial=0)))
        assert report['maxTiltDegrees']<.05 and abs(np.ptp(a[:,0])-np.ptp(v[:,0]))<.1
        print(src.name,report,flush=True)
        parts[key]=report
        assert report['finite'] and not report['inverted'] and not report['flipped']
    r['files'][src.name]=dict(parts=parts,triangles=[sum(len(i[3]) for i in group.values()) for group in (items,out)],dimensions=[size(np.vstack([i[2] for i in group.values()])) for group in (items,out)])
    if src.stem.endswith('_LOD3'):status('Exportei e reli os quatro LOD de '+src.stem[:-5]+'.')
assert len(r['files'])==36
(D/'result.json').write_text(json.dumps(r,indent=2))
status('Correção A. Verifiquei as medidas, o curso da bomba, os triângulos, as normais e os UV dos 36 FBX.')
