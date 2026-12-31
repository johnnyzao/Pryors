import sys,json,array
from pathlib import Path
import numpy as np
from io_scene_fbx import parse_fbx,encode_bin
from mathutils.kdtree import KDTree
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));sys.dont_write_bytecode=True
import shape
A=H.parents[2]/'Assets/Equipment/Weapons/LB6'
D=dict(np.load(A/'Base/levels.npz')); thin=D.copy()
E=H/'export';E.mkdir(exist_ok=True)
def box(p):
    p=p.reshape(-1,3)
    return np.array([p.min(0),p.max(0)])
def size(p):return np.diff(box(p),axis=0)[0].round(5).tolist()
def cross(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
def check(p,q,n,m):
    a,b=cross(p),cross(q)
    dot=lambda x,y:(x*y).sum(-1)
    return dict(triangles=[len(p),len(q)],cm=[size(p),size(q)],nonfinite=int((~np.isfinite(q)).sum()+(~np.isfinite(m)).sum()),flipped=int((dot(a,b)<=0).sum()),normalFlips=int((dot(n,m)<=0).sum()),newInward=int(((dot(a[:,None],n)>0)&(dot(b[:,None],m)<=0)).sum()))
def walk(o):
    yield o
    for c in o.elems:yield from walk(c)
def encode(o):
    t=encode_bin.FBXElem(o.id)
    for k,v in zip(o.props_type,o.props):
        getattr(t,'add_'+dict(S='string',R='bytes',I='int32',L='int64',D='float64',F='float32',C='char',B='bool',Y='int16',i='int32_array',d='float64_array',l='int64_array',f='float32_array',b='bool_array')[chr(k)])(v)
    t.elems.extend(map(encode,o.elems));return t
def geometry(root):
    for g in walk(root):
        if g.id!=b'Geometry':continue
        z={a.id.decode():a for a in walk(g)}
        get=lambda k:np.array(z[k].props[0])
        v=get('Vertices').reshape(-1,3)*100
        f=get('PolygonVertexIndex').reshape(-1,3);assert np.all(f[:,2]<0)
        f[:,2]=~f[:,2]
        n=get('Normals').reshape(-1,3)[get('NormalsIndex')].reshape(-1,3,3)
        yield z,v,f,n
R=dict(base={},files={},width_cm={},fit={},axes={},scale=shape.K)
for l in range(4):
    p,n,ids,charts=[D[k+str(l)] for k in ('p','n','part','chart')]
    q,m=p.copy(),n.copy()
    kd=KDTree(len(p))
    for j,c in enumerate(p.mean(1)):kd.insert(c,j)
    kd.balance()
    n=n.copy();a=cross(p);a/=np.linalg.norm(a,axis=1,keepdims=True);n=np.where(np.linalg.norm(n,axis=2,keepdims=True)==0,a[:,None],n);m=n.copy()
    parts={}
    for i in np.unique(ids):
        mask=ids==i;name=charts[mask][0].split('/')[0];c=box(p[mask]).mean(0)
        parts[i]=(name,c)
        q[mask]=shape.warp(p[mask].reshape(-1,3),name,c).reshape(-1,3,3)
        m[mask]=shape.normal(None,n[mask],name,c)
    thin['p'+str(l)],thin['n'+str(l)]=q,m
    R['base'][l]=check(p,q,n,m)
    if not l:
        for label,group in dict(grip=[29],stock=[24,25,26,27,28],receiver=range(21),handguard=range(38,76),magazine=[76,77]).items():
            R['width_cm'][label]=[size(t[np.isin(ids,group)])[1] for t in (p,q)]
        for t,label in [(p,'original'),(q,'thin')]:
            lip=box(t[ids==22]);mag=box(t[ids==76]);seat=box(t[ids==21])
            R['fit'][label]=dict(lateral_lip_margin_cm=float(mag[0,1]-lip[1,1]),vertical_overlap_cm=float(mag[1,2]-seat[0,2]))
            R['axes'][label]={parts[i][0]:box(t[ids==i]).mean(0)[1:].round(5).tolist() for i in (87,90,93,125,133,135)}
    for src in ('Base','Levels'):
        for file in sorted((A/src/'export').glob(f'*_LOD{l}.fbx')):
            root,ver=parse_fbx.parse(str(file));before=[];after=[];ns=[]
            for z,v,f,N in geometry(root):
                owner=np.full(len(v),-1)
                for j,pt in enumerate(v[f].mean(1)):
                    _,idx,dist=kd.find(pt)
                    if dist<.0001:owner[f[j]]=ids[idx]
                # Separate connected turned fasteners on the additional level parts.
                extra=np.flatnonzero(owner[f[:,0]]<0)
                graph={}
                for tri in f[extra]:
                    for a in tri:graph.setdefault(a,set()).update(tri)
                num=-2
                while graph:
                    todo={next(iter(graph))};group=set()
                    while todo:
                        a=todo.pop();group.add(a);todo.update(graph.pop(a,set())-group)
                    ix=list(group);bounds=box(v[ix]);x,y,h=bounds[1]-bounds[0]
                    if .3<x<1.6 and abs(x-h)<.12 and (y>3 or bounds[1,2]<0):
                        parts[num]=('bolt',bounds.mean(0));owner[ix]=num;num-=1
                V=v.copy();M=N.copy();parts[-1]=('other',None)
                for i in np.unique(owner):
                    name,c=parts[i];mask=owner==i
                    V[mask]=shape.warp(v[mask],name,c)
                    sel=mask[f];M[sel]=shape.normal(None,N[sel],name,c)
                before.append(v[f]);after.append(V[f]);ns.append(N)
                for key,val in [('Vertices',V/100),('Normals',M),('NormalsIndex',np.arange(M.size//3))]:
                    a=z[key].props[0];z[key].props[0]=array.array(a.typecode,val.ravel())
            dest=E/file.name;encode_bin.write(str(dest),encode(root),ver)
            back,_=parse_fbx.parse(str(dest));out=list(geometry(back))
            Q=np.concatenate([v[f] for _,v,f,_ in out]);assert np.allclose(Q,np.concatenate(after))
            report=check(np.concatenate(before),Q,np.concatenate(ns),np.concatenate([n for _,_,_,n in out]))
            R['files'][file.name]=report
            if any(report[k] for k in ['nonfinite','flipped','normalFlips','newInward']):print(file.name,report)
    print('LOD',l,flush=True)
np.savez_compressed(H/'thin.npz',**thin)
(H/'result.json').write_text(json.dumps(R,indent=2))
