import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons/AWX'
sys.dont_write_bytecode=True
sys.path.insert(0,str(H))
import shape
D=dict(np.load(A/'Base/levels.npz'))
E=H/'export'
E.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(f):
    bpy.ops.import_scene.fbx(filepath=str(f),use_custom_normals=True)
    o=bpy.context.selected_objects[0]
    return o
def points(o):return np.array([v.co[:] for v in o.data.vertices])*100
def box(v):return np.ptp(v.reshape(-1,3),0).round(6).tolist()
def unit(n):return n/np.linalg.norm(n,axis=-1,keepdims=True)
def face(t):return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
def dot(a,b):return (a*b).sum(-1)
R={'units':'cm','files':{}}
thin=D.copy()
params=[]
for i in range(76):
    m=D['part0']==i
    v=D['p0'][m].reshape(-1,3)
    name=D['chart0'][m][0].split('/')[0]
    params.append(shape.transform(name,(v.min(0)+v.max(0))/2))
params.extend([shape.transform('can',None),shape.transform('wellpin',[15.35,0,.75])])
S,B=map(np.array,zip(*params))
for l in range(4):
    p,n,t=[D[k+str(l)] for k in ('p','n','part')]
    thin[f'p{l}']=p*S[t,None]+B[t,None]
    thin[f'n{l}']=unit(n/S[t,None])
    kd=KDTree(len(p))
    for j,c in enumerate(p.mean(1)):kd.insert(c,j)
    kd.balance()
    for f in sorted(A.glob(f'*/export/SM_AWX*LOD{l}.fbx')):
        load(f)
        obs=list(bpy.context.selected_objects)
        bef=[];aft=[];flips=0;bad=0
        for o in obs:
            me=o.data
            for slot in o.material_slots:
                slot.material=bpy.data.materials[slot.material.name.split('.')[0]]
            V=points(o)
            vi=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',vi)
            F=vi.reshape(-1,3)
            assert len(F)==len(me.polygons)
            a=V[F];C=a.mean(1)
            owner=np.full(len(V),15)
            for k,(c,poly) in enumerate(zip(C,me.polygons)):
                if poly.material_index:
                    i=76 if c[0]>60 else 77 if abs(c[1]-.02)>2.58 and abs(c[0]-15.35)<.45 and abs(c[2]-.75)<.45 else 15
                else:
                    _,j,d=kd.find(c)
                    assert d<.01 or ('_L2' in f.name and 10<c[0]<22 and c[2]<3.2),(f,c,d)
                    i=t[j] if d<.01 else 72
                owner[F[k]]=i
            W=V*S[owner]+B[owner]
            N=np.empty(len(vi)*3,'f4');me.corner_normals.foreach_get('vector',N)
            N=N.reshape(-1,3)
            Q=unit(N/S[owner[vi]])
            me.vertices.foreach_set('co',(W/100).astype('f').ravel());me.update()
            me.normals_split_custom_set(Q.tolist())
            b=points(o)[F]
            assert np.isfinite(b).all() and np.isfinite(Q).all()
            flips+=int((dot(face(a),face(b))<=0).sum())
            actual=np.empty(N.size,'f4');me.corner_normals.foreach_get('vector',actual)
            bad+=int((dot(N,actual.reshape(-1,3))<=0).sum())
            bef.extend(a);aft.extend(b)
        a,b=map(np.array,(bef,aft))
        R['files'][f.stem]=dict(before=box(a),after=box(b),triangles=[len(a),len(b)],flippedFaces=flips,flippedNormals=bad,nonFinite=0)
        assert not flips+bad,(f,flips,bad)
        bpy.ops.export_scene.fbx(filepath=str(E/f.name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
        for o in obs:bpy.data.objects.remove(o,do_unlink=True)
np.savez_compressed(H/'thin.npz',**thin)
(H/'result.json').write_text(json.dumps(R,indent=2))
