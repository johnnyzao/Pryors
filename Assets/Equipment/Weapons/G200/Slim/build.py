import bpy,sys,numpy as np,json
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));sys.dont_write_bytecode=True
from shape import *
R=H.parents[2]/'Assets/Equipment/Weapons/G200'
E=H/'export';E.mkdir(exist_ok=True)
D=dict(np.load(R/'Base/levels.npz'));T=dict(D)
def size(p):return np.ptp(p.reshape(-1,3),0).round(5).tolist()
def faces(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
def check(p,q,n,v):
    a,b=faces(p),faces(q)
    return dict(triangles=[len(p),len(q)],size_cm=[size(p),size(q)],nonfinite=int(sum((~np.isfinite(x)).sum() for x in (p,q,n,v))),flips=int(((a*b).sum(1)<=0).sum()),normal_flips=int(((n*v).sum(-1)<=0).sum()))
report={'base':{},'files':{},'width_cm':{},'axis_cm':{},'clearance_cm':{}}
lookup=[]
for l in '0123':
    p,n=D['p'+l],D['n'+l];q,v=p.copy(),n.copy()
    names=np.array([s.split('/')[0] for s in D['chart'+l]])
    lut={}
    for name in np.unique(names):
        m=names==name;a=p[m].reshape(-1,3);c=(a.min(0)+a.max(0))/2
        q[m]=warp(p[m],name,c);v[m]=normal(p[m],n[m],name,c)
        if True:
            for t in a:
                for precision in (1000,100,10):lut[(precision,*np.rint(t*precision).astype(int))]=(name,c)
    lookup.append(lut);T['p'+l]=q;T['n'+l]=v
    report['base'][l]=check(p,q,n,v)
    if l=='0':
        for name in ['stock','lower','casing','grip','mag']:
            m=names==name if name!='mag' else D['obj0']=='mag'
            report['width_cm'][name]=[size(x[m])[1] for x in (p,q)]
        for name in ['pipe','endcap','rear','post','tip']:
            def center(t):
                a=t[names==name].reshape(-1,3);return ((a.min(0)+a.max(0))/2)[1:].round(5).tolist()
            report['axis_cm'][name]=[center(t) for t in (p,q)]
        for name in ['binding','case']:
            report['clearance_cm'][name+'_to_casing_signed_z']=[float(t[names=='casing',:,2].min()-t[names==name,:,2].max()) for t in (p,q)]
        for name in ['bagRear1','bagFront1']:
            report['clearance_cm'][name+'_to_binding_signed_y']=[float(t[names==name,:,1].min()-t[names=='binding',:,1].max()) for t in (p,q)]
np.savez_compressed(H/'thin.npz',**T)
def read(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(f),use_custom_normals=True)
    return sorted(bpy.context.selected_objects,key=lambda o:o.name)
def arrays(o):
    m=o.data
    return np.array([x.co[:] for x in m.vertices])*100,np.array([x.vertex_index for x in m.loops]),np.array([x.vector[:] for x in m.corner_normals]),np.array([[x.uv[:] for x in u.data] for u in m.uv_layers])
for f in sorted((R/'Base/export').glob('*.fbx'))+sorted((R/'Levels/export').glob('*.fbx')):
    l=int(f.stem[-1]);obs=read(f);old=[];new=[];ns=[];vs=[];saved=[]
    for o in obs:
        m=o.data;p,i,n,u=arrays(o);q=p.copy();v=n.copy()
        groups={}
        extra=set(j for face in m.polygons if face.material_index==1 for j in face.vertices)
        for j,t in enumerate(p):
            x,y,z=t;name,c='body',(0,0,0)
            if j not in extra:
                key=t.copy()
                if ('_L0_' in f.name or '_L1_' in f.name) and x>61.5:key[0]+=6.6
                for precision in (1000,100,10):
                    match=lookup[l].get((precision,*np.rint(key*precision).astype(int)))
                    if match is not None:name,c=match;break
                else:
                    if x>54.89 and ('_L0_' in f.name or '_L1_' in f.name):name='pipe'
                    else:raise ValueError((f,t))
            elif x>58:name='shield'

            if j in extra and '_L2_' in f.name and 17.99<x<26 and abs(y)>5.68:
                for cx,cz,r in [(18.45,7.12,.4),(22.6,4.7,.3),(25.2,4.7,.3)]:
                    if abs(np.hypot(x-cx,z-cz)-r)<.001 or abs(np.hypot(x-cx,z-cz)-r*.8)<.001:name,c='leverPin',(cx,0,cz)
            groups.setdefault((name,c[0]),[]).append(j)
        for (name,cx),idx in groups.items():
            q[idx]=warp(p[idx],name,(cx,0,0));a=np.isin(i,idx);v[a]=normal(None,n[a],name)
        m.vertices.foreach_set('co',(q*.01).astype('f').ravel());m.update();m.normals_split_custom_set(v.tolist())
        old.append(p[i].reshape(-1,3,3));new.append(q[i].reshape(-1,3,3));ns.append(n);vs.append(v);saved.append((q[i],u,v))
    bpy.ops.export_scene.fbx(filepath=str(E/f.name),use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
    info=check(*map(np.concatenate,(old,new,ns,vs)));report['files'][f.name]=info
    reload=read(E/f.name);assert len(reload)==len(saved)
    errors=[]
    for o,(q,u,v) in zip(reload,saved):
        a,b,c,d=arrays(o);errors.append([abs(a[b]-q).max(),abs(u-d).max(),(c*v).sum(1).min()])
    info.update(max_error_cm=float(max(x[0] for x in errors)),uv_error=float(max(x[1] for x in errors)),min_normal_dot=float(min(x[2] for x in errors)))
    (H/'result.json').write_text(json.dumps(report,indent=2))
print('DONE',len(report['files']))
