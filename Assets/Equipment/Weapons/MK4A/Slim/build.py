import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons'
sys.dont_write_bytecode=True
sys.path[:0]=[str(H),str(A/'Pull')]
import shape as s,parts
D=dict(np.load(A/'MK4A/Base/MK4A/levels.npz'))
out=H/'export'
out.mkdir(exist_ok=True)
report={}
def box(p):
    return np.ptp(p.reshape(-1,3),0).round(5).tolist()
def cross(p):
    return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
def read(me,attr,field,k,dtype='f'):
    a=np.empty((len(attr),k),dtype)
    attr.foreach_get(field,a.ravel())
    return a
for l in range(4):
    p=D[f'p{l}'].astype(float)
    names=np.array([x.split('/')[0] for x in D[f'chart{l}']])
    pt=D[f'part{l}']
    tree=KDTree(len(p))
    for j,c in enumerate(p.mean(1)):tree.insert(c,j)
    tree.balance()
    info={}
    q=p.copy()
    n=D[f'n{l}'].copy()
    for i in np.unique(pt):
        m=pt==i
        a=p[m].reshape(-1,3)
        name=names[m][0]
        c=(a.min(0)+a.max(0))/2
        info[i]=name,c
        q[m]=s.warp(a,name,c).reshape(-1,3,3)
        n[m]=s.normal(a,n[m],name,c)
    D[f'p{l}']=q
    D[f'n{l}']=n
    if not l:
        def measures(t):
            def points(*keys):return t[np.isin(names,keys)].reshape(-1,3)
            def span(*keys):return np.ptp(points(*keys)[:,1])
            def mid(k):
                v=points(k)
                return ((v.min(0)+v.max(0))/2)[1:].tolist()
            return dict(size_cm=box(t),width_cm=dict(grip=span('grip'),stock=span('butt','tube','heel'),receiver=span('lower','upper','well'),handguard=span('railL','railR','railB','railT'),magazine=span('mag')),axis_yz_cm={k:mid(k) for k in ('barrel','hider','peep','post')},mag_seam_z_cm=points('magstub')[:,2].min()-points('mag')[:,2].max(),handle_bridge_overlap_x_cm=points('handle')[:,0].max()-points('handlebridge')[:,0].min(),handle_bridge_overlap_z_cm=points('handle')[:,2].max()-points('handlebridge')[:,2].min())
        report['base']=[measures(t) for t in (p,q)]
    for o in list(bpy.data.objects):
        if not o.name.endswith('LOD'+str(l)):continue
        me=o.data
        v=read(me,me.vertices,'co',3).astype(float)*100
        vi=read(me,me.loops,'vertex_index',1,'i').reshape(-1,3)
        N=read(me,me.corner_normals,'vector',3).astype(float)
        own=np.full(len(v),-1)
        handle=[]
        for f,c in zip(me.polygons,v[vi].mean(1)):
            _,j,d=tree.find(c)
            i=pt[j] if d<.002 and f.material_index==0 else -1
            if i<0 and c[0]>48:i=-2
            if i<0 and c[2]>14 and c[0]<22:i=-3
            own[vi[f.index]]=i
            handle.append(i>=0 and names[j] in s.HANDLE)
        info.update({-1:('mag',None),-2:('silencer',None),-3:('optic',None)})
        u=v.copy()
        nn=N.copy()
        for i in np.unique(own):
            k,c=info[i]
            m=own==i
            u[m]=s.warp(v[m],k,c)
            b=m[vi.ravel()]
            nn[b]=s.normal(None,N[b],k,c)
        me.vertices.foreach_set('co',(u/100).astype('f').ravel())
        me.update()
        me.normals_split_custom_set(nn.tolist())
        U=read(me,me.vertices,'co',3).astype(float)*100
        NN=read(me,me.corner_normals,'vector',3)
        r=dict(triangles=[len(vi),len(me.polygons)],size_cm=[box(v),box(U)],flipped=int((np.sum(cross(v[vi])*cross(U[vi]),1)<0).sum()),normal_flips=int((np.sum(N*NN,1)<0).sum()),nonfinite=int((~np.isfinite(U)).sum()+(~np.isfinite(NN)).sum()))
        report[o.name]=r
        assert not (r['flipped'] or r['normal_flips'] or r['nonfinite']), (o.name,r)
        parts.write(o,str(out),o.name)
        if o.name==f'SM_MK4A_L0_Fixed_LOD{l}':
            if any(handle):last=parts.cut(o,handle,'lever'+str(l))
            parts.write(last,str(out),f'SM_MK4A_Handle_LOD{l}')
        if o.name==f'SM_MK4A_L0_LOD{l}':
            count=sum(D[f'obj{l}']=='mag')
            parts.write(parts.cut(o,[False]*(len(vi)-count)+[True]*count,'mag'+str(l)),str(out),f'SM_MK4A_Piece_LOD{l}')
    for suffix in ('','_Fixed','_Open'):
        import shutil
        shutil.copyfile(out/f'SM_MK4A_L0{suffix}_LOD{l}.fbx',out/f'SM_MK4A{suffix}_LOD{l}.fbx')
np.savez_compressed(H/'thin.npz',**D)
(H/'result.json').write_text(json.dumps(report,indent=2,allow_nan=False))
print(report['base'])
