import sys,json,bpy,numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons/DesertHawk'
sys.path[:0]=[str(H),str(A.parent/'Pull')]
import parts,shape
D=dict(np.load(A/'Base/levels.npz'))
E=H/'export'
E.mkdir(exist_ok=True)
R={'units':'cm','order':['original','thin'],'meshes':{},'widths':{'stock':None}}
def bounds(p):
    p=p.reshape(-1,3)
    return p.min(0),p.max(0)
def centre(p):return sum(bounds(p))/2
def size(p):return np.ptp(p.reshape(-1,3),0).round(6).tolist()
def face(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
def check(p,q):
    a,b=face(p),face(q)
    assert np.isfinite(q).all() and (np.sum(a*b,1)>0).all()
def status(s):
    with (H/'STATUS.md').open('a',encoding='utf8') as f:f.write('- '+s+'\n')
out=dict(D)
for l in range(4):
    p=D[f'p{l}']; n=D[f'n{l}']
    chart=np.array([str(c).split('/')[0] for c in D[f'chart{l}']])
    q=p.copy(); nn=n.copy()
    for name in set(chart):
        m=chart==name
        v=p[m].reshape(-1,3)
        q[m]=shape.warp(v,name,centre(v)).reshape(-1,3,3)
        nn[m]=shape.normal(v,n[m].reshape(-1,3),name).reshape(-1,3,3)
    starts=[[2826,2846,2866,2844,2864,2884],[1825,1837,1835,1847],[1015,1027,1025,1037],[468,474]][l]
    targets=np.unique(q[[j for i in starts for j in (i,i+1)]].reshape(-1,3),axis=0)
    assert np.allclose(abs(targets[:,1]),1.2104)
    def separate(points,labels):
        moved=np.zeros(len(points),bool)
        for t in targets:
            moved |= (labels=='strap') & (abs(points-t).max(axis=1)<.00003)
        points[moved,1]+=np.sign(points[moved,1])*.000545
        return moved.sum()
    separate(q.reshape(-1,3),chart.repeat(3))
    check(p,q)
    assert np.isfinite(nn).all() and (np.sum(n*nn,2)>0).all()
    out[f'p{l}']=q;out[f'n{l}']=nn
    if l==0:
        R['size']=[size(t) for t in (p,q)]
        for zone,name in [('grip','grip'),('handguard','slide'),('receiver','core'),('magazine','magbase')]:
            R['widths'][zone]=[size(t[chart==name])[1] for t in (p,q)]
        assert R['widths']['grip'][1]>=2
        R['gaps']={}
        for i,t in enumerate((p,q)):
            def box(name):return bounds(t[chart==name])
            for key,val in dict(slide_arm_to_block=box('armR')[0][1]-1.2*(1 if not i else shape.K),
                                hammer_to_slot=box('slotwallR')[0][1]-box('hammer')[1][1],
                                magazine_plate_to_base=box('base')[0][2]-box('magbase')[1][2]).items():
                R['gaps'].setdefault(key,[]).append(float(val))
        R['sight_y']={k:[float(centre(t[chart==k])[1]) for t in (p,q)] for k in ('frontsight','rearsight','bore')}
    tree=KDTree(len(p))
    for j,c in enumerate(p.mean(1)):tree.insert(c,j)
    tree.balance()
    def save(o,suffix,extra=0):
        me=o.data
        name='SM_DesertHawk'+suffix+'_LOD'+str(l)
        v=np.array([x.co[:] for x in me.vertices])*100
        vi=np.array([a.vertex_index for a in me.loops])
        N=np.array([a.vector[:] for a in me.corner_normals])
        uv=[np.array([a.uv[:] for a in u.data]) for u in me.uv_layers]
        w=v.copy();norm=N.copy()
        ids=np.full(len(v),'other',dtype='U32')
        centres={}
        for f in me.polygons:
            if f.index>=len(me.polygons)-extra:
                if f.index<len(me.polygons)-12:ids[list(f.vertices)]='hidden'
            elif f.material_index==0:
                _,j,dist=tree.find(f.center*100)
                assert dist<.003,(name,dist)
                k=chart[j];ids[list(f.vertices)]=k
                if k not in centres:centres[k]=centre(p[chart==k])
        for x,z,r in [(12.6,8.27,.2),(14.6,8.27,.2),(11.9,3.72,.24),(17,3.72,.24),(18.7,3.1,.36)]:
            if l>=2:continue
            mask=(ids=='other')&(np.hypot(v[:,0]-x,v[:,2]-z)<r+.001)&(abs(v[:,1])>=1.279)
            # Isolate the turned fasteners by connected component below.
            for sign in (-1,1):
                group=set(np.flatnonzero(mask&(v[:,1]*sign>0)))
                if not group:continue
                key='screw'+str(x)+str(sign)
                ids[list(group)]=key;centres[key]=(x,0,z)
        for k in np.unique(ids):
            m=ids==k
            w[m]=shape.warp(v[m],k,centres.get(k))
            norm[m[vi]]=shape.normal(v[vi[m[vi]]],N[m[vi]],k)
        count=separate(w,ids)
        print('STRAP',name,count)
        if suffix not in ('_Piece','_Handle'):assert count>=len(targets)
        me.vertices.foreach_set('co',(w/100).astype('f').ravel());me.update()
        me.normals_split_custom_set(norm.tolist());me.update()
        w=np.array([x.co[:] for x in me.vertices])*100
        check(v[vi].reshape(-1,3,3),w[vi].reshape(-1,3,3))
        new=np.array([a.vector[:] for a in me.corner_normals])
        assert (np.sum(N*new,1)>0).all(),name
        assert all(np.array_equal(a,[b.uv[:] for b in u.data]) for a,u in zip(uv,me.uv_layers))
        if extra:
            R['hidden_axis_yz']=[centre(t[ids=='hidden'])[1:].tolist() for t in (v,w)]
        if suffix=='_L2' and l==0:
            R['suppressor_axis_yz']=[centre(t[t[:,0]>31])[1:].tolist() for t in (v,w)]
        R['meshes'][name]=dict(triangles=[len(vi)//3,len(me.polygons)],size=[size(v),size(w)],flipped=0,nonfinite=0,uv_equal=True)
        parts.write(o,str(E),name)
    for level in range(3):
        s='_L'+str(level)
        whole=bpy.data.objects['SM_DesertHawk'+s+'_LOD'+str(l)]
        fixed=bpy.data.objects['SM_DesertHawk'+s+'_Fixed_LOD'+str(l)]
        moving=[f.material_index==0 and chart[tree.find(f.center*100)[1]] in parts.CHARTS['DesertHawk'] for f in fixed.data.polygons]
        assert sum(moving)==np.isin(chart,parts.CHARTS['DesertHawk']).sum()
        def subset(o,mask):return parts.cut(o,mask,'working')
        rest=subset(fixed,np.logical_not(moving))
        parts.barrel(rest,'DesertHawk',parts.spot(D,l))
        if level==0:
            save(subset(fixed,moving),'_Handle')
            save(subset(rest,[not f.material_index for f in rest.data.polygons]),'_Open',58)
            for src,suf in [(whole,''),(fixed,'_Fixed'),(whole,'_Piece')]:
                mask=[f.material_index==0 and (suf!='_Piece' or D[f'obj{l}'][tree.find(f.center*100)[1]]=='mag') for f in src.data.polygons]
                b=subset(src,mask)
                b.data.materials.pop(index=1)
                save(b,suf)
        save(rest,s+'_Open',58)
        save(whole,s);save(fixed,s+'_Fixed')
    print('DONE',l,flush=True)
np.savez_compressed(H/'thin.npz',**out)
assert len(R['meshes'])==56
(H/'result.json').write_text(json.dumps(R,indent=2,allow_nan=False))
print(R['size'],R['gaps'],R['hidden_axis_yz'],R['suppressor_axis_yz'])
