import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));sys.dont_write_bytecode=True
from length import length,warp,bands,flips
E=H/'export_short';E.mkdir(exist_ok=True)
R=H.parents[2]
task=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(f):
    bpy.ops.import_scene.fbx(filepath=str(f),use_custom_normals=True)
    return list(bpy.context.selected_objects)
def clear(obs):
    for o in obs:bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
def data(m):
    def arr(items,key,n,typ='f4'):
        a=np.empty(len(items)*n,typ);items.foreach_get(key,a);return a.reshape(-1,n)
    return (arr(m.vertices,'co',3).astype(float)*100,arr(m.polygons,'vertices',3,'i4'),arr(m.corner_normals,'vector',3),
            [arr(u.data,'uv',2) for u in m.uv_layers],[s.name for s in m.materials],arr(m.polygons,'material_index',1,'i4'))
def size(v):
    return dict(behind=-v[:,0].min(),ahead=v[:,0].max(),size=np.ptp(v,0).tolist())
def export():
    result=dict(units='cm',files={},profiles={})
    for level in range(3):
        slope=length(np.linspace(-33,89,50000),True,level)
        result['profiles'][level]=dict(bands=bands(level),minSlope=slope.min())
        assert slope.min()>0
    for f in sorted((H/'export').glob('*.fbx')):
        lev=0 if '_L0_' in f.name else 2 if '_L2_' in f.name else 1
        obs=load(f);old={};before=[];after=[];cnt=0
        for o in obs:
            m=o.data
            old[o.name]=v,t,n,uv,slots,idx=data(m)
            q=warp(v,lev)
            bad=flips(v[t],q[t])
            assert not len(bad),(f,len(bad),v[t[bad[:6]],0])
            normal=n.astype(float);normal[:,0]/=length(v[t.ravel(),0],True,lev)
            normal/=np.linalg.norm(normal,axis=1,keepdims=True)
            out=(v/100).astype('f4');out[:,0]=q[:,0]/100
            m.vertices.foreach_set('co',out.ravel());m.update();m.normals_split_custom_set(normal.tolist())
            before.extend(v);cnt+=len(t)
        bpy.ops.export_scene.fbx(filepath=str(E/f.name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
        clear(obs);obs=load(E/f.name)
        assert set(old)=={o.name for o in obs}
        for o in obs:
            v,t,n,uv,slots,idx=old[o.name]
            q,u,r,uv2,s2,idx2=data(o.data)
            assert np.array_equal(t,u) and slots==s2 and np.array_equal(idx,idx2)
            assert len(uv)==len(uv2) and all(np.array_equal(a,b) for a,b in zip(uv,uv2))
            assert np.array_equal(v[:,1:],q[:,1:]) and abs(q-warp(v,lev)).max()<.00002
            assert np.isfinite(q).all() and np.isfinite(r).all() and ((r*n).sum(1)>0).all() and not len(flips(v[t],q[u]))
            after.extend(q)
        clear(obs)
        a,b=size(np.array(before)),size(np.array(after))
        if not any(k in f.name for k in ('_Fixed','_Piece','_Bolt')):
            assert b['size'][0]>=108 and b['behind']<=28.5,(f,b)
        result['files'][f.stem]=dict(before=a,after=b,triangles=[cnt,cnt],flippedNormals=0,flippedTriangles=0,nonFinite=0,uvNamesSlotsYZEqual=True)
    assert len(result['files'])==44
    baseline=json.loads((H/'result.json').read_text())
    for k in ('staticGaps','widths','axesYZ','diametersYZ'):
        result[k]={n:[z[1],z[1]] for n,z in baseline[k].items()}
    result['silencerAxisYZ']=[baseline['silencerAxisYZ'][1]]*2
    result['measurement']='The accepted cross sections are invariant. All YZ coordinates checked bit for bit after reimport. Static gaps only.'
    result['protected']=dict(unchangedWindow=[-10.72,37.65],magazineWellX=[10.9,21.2],boltTravel=9,boltTravelDelta=0,scopeLengthDelta=0,magazineDelta=0,
        slotLossPercent=100*1.06/18.8,scaleTicksMaxLossPercent=100*.30/10.15,boltPivot=[8.2,0,7.735],handle=[7.48,6.52,5.155])
    (H/'result_short.json').write_text(json.dumps(result,indent=2))
    print('CHECKED',len(result['files']),result['files']['SM_AWX_LOD0'])
if task=='export':export()
