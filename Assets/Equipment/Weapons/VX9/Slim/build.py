import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));sys.dont_write_bytecode=True
from shape import *
A=H.parents[2]/'Assets/Equipment/Weapons/VX9'
E=H/'export';E.mkdir(exist_ok=True)
D=dict(np.load(A/'Base/levels.npz'));F=D.copy()
S=bpy.context.scene
R={'meshes':{},'width_cm':{}}
def box(p):return np.ptp(p.reshape(-1,3),0).round(5).tolist()
def check(name,p,q,n,m):
    def cross(a):return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    r=R['meshes'][name]=dict(before=box(p),after=box(q),triangles=[len(p),len(q)],flips=int(((cross(p)*cross(q)).sum(1)<=0).sum()),normal_flips=int(((n*m).sum(-1)<=0).sum()),finite=bool(all(np.isfinite(a).all() for a in (p,q,n,m))))
    assert abs(r['before'][0]-r['after'][0])<.1 and r['finite'] and not r['flips'] and not r['normal_flips'],(name,r)
def export(o):
    bpy.ops.object.select_all(action='DESELECT');o.hide_viewport=False;o.hide_set(False);o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.fbx(filepath=str(E/(o.name+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
def base(name,p,n,uv):
    me=bpy.data.meshes.new(name);me.from_pydata((p.reshape(-1,3)/100).tolist(),[],np.arange(p.size//3).reshape(-1,3).tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype('f').ravel());me.materials.append(bpy.data.materials['M_VX9']);me.shade_smooth();me.normals_split_custom_set(n.reshape(-1,3).tolist())
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o);return o
for L in range(4):
    p,n,uv,ids,obj,charts=[D[k+str(L)] for k in ('p','n','uv','part','obj','chart')]
    q,m=p.copy(),n.copy();tree=KDTree(len(p))
    for i,c in enumerate(p.mean(1)):tree.insert(c,i)
    tree.balance();names={};centres={}
    for i in np.unique(ids):
        mask=ids==i;v=p[mask].reshape(-1,3);c=centres[i]=(v.min(0)+v.max(0))/2
        k=names[i]=str(charts[mask][0]).split('/')[0]
        q[mask]=warp(p[mask],k,c);m[mask]=normal(p[mask],n[mask],k,c)
    F['p'+str(L)],F['n'+str(L)]=q,m
    if not L:
        for zone,keys in dict(grip=['grip'],stock=['pad','frame','tube'],receiver=['lower','upperL','upperR'],handguard=['hgL','hgR'],magazine=['mag']).items():
            mask=[names[i] in keys for i in ids];R['width_cm'][zone]=[box(a[mask])[1] for a in (p,q)]
        for k in ['barrel','can','peep','post','lip','magstub','stub','bore']:
            mask=[str(s).split("/")[0]==k for s in charts];R[k]=[[a[mask].reshape(-1,3).min(0).tolist(),a[mask].reshape(-1,3).max(0).tolist()] for a in (p,q)]
    for suffix,b in [('',np.ones(len(p),bool)),('_Fixed',obj=='body'),('_Piece',obj=='mag')]:
        name=f'SM_VX9{suffix}_LOD{L}';check(name,p[b],q[b],n[b],m[b]);export(base(name,q[b],m[b],uv[b]))
    for o in list(S.objects):
        if not o.name.startswith('SM_VX9_L') or not o.name.endswith('LOD'+str(L)) or o.name.startswith('SM_VX9_LOD'):continue
        me=o.data;v=np.array([x.co[:] for x in me.vertices])*100;vi=np.array([x.vertex_index for x in me.loops]);tri=vi.reshape(-1,3)
        nn=np.array([x.vector[:] for x in me.corner_normals]);w=v.copy();mm=nn.copy()
        owner=np.full(len(v),-1);extra=[]
        for f in me.polygons:
            if f.material_index:extra.append(f);continue
            _,j,d=tree.find(f.center*100)
            owner[list(f.vertices)]=ids[j] if d<.025 else -1
        # Added components retain independent vertex indices.
        parent=list(range(len(v)))
        def root(i):
            while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
            return i
        for f in extra:
            a,b,c=f.vertices;parent[root(b)]=root(a);parent[root(c)]=root(a)
        for f in extra:
            for j in f.vertices:owner[j]=-2-root(j)
        for i in np.unique(owner):
            b=owner==i;u=v[b];c=(u.min(0)+u.max(0))/2;e=np.ptp(u,0)
            k=names.get(i,'other')
            if i>=0:c=centres[i]
            elif i<-1:
                if c[0]>44:k='muzzle'
                elif u[:,2].max()<-2.4:k='drum'
                elif c[2]>13 and e[0]<1.4 and abs(e[0]-e[2])<.04:k='dial'
                elif c[2]>17 and e[0]<.02:k='peep'
            w[b]=warp(u,k,c);mm[b[vi]]=normal(None,nn[b[vi]],k,c)
        me.vertices.foreach_set('co',(w/100).astype('f').ravel());me.update();me.normals_split_custom_set(mm.tolist())
        check(o.name,v[tri],w[tri],nn,mm);export(o)
np.savez_compressed(H/'thin.npz',**F)
assert len(R['meshes'])==40,len(R['meshes'])
(H/'result.json').write_text(json.dumps(R,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(H/'thin.blend'),relative_remap=True)
