"""A single, open, static triangle sheet. Vertical errors are bounded on triangle overlays."""
from audit import *
from functools import lru_cache

def trim(v,f):
    """Retain whole triangles within the perimeter plus a bank run for overshoot."""
    t=v[f,:2]
    poly=np.array(zone["edge"],float)
    active=np.zeros(len(t),bool)
    inside=np.zeros(len(v),bool)
    for a,b in zip(poly,np.roll(poly,-1,0)):
        u=b-a
        if u[1]:
            inside ^= ((v[:,1]>a[1])!=(v[:,1]>b[1])) & (v[:,0]<a[0]+(v[:,1]-a[1])*u[0]/u[1])
        def close(p,q,x):
            d=q-p
            r=x-p
            ratio=(r*d).sum(-1)/(d*d).sum(-1)
            return np.linalg.norm(r-d*np.clip(ratio,0,1)[...,None],axis=-1)<=bank
        active|=close(a,b,t).any(1)
        nxt=np.roll(t,-1,axis=1)
        active|=close(t,nxt,a).any(1)
        sides=det(u,t-a)
        e=det(nxt-t,a-t)
        h=det(nxt-t,b-t)
        # Tangencies are already covered by endpoint proximity. Infinite
        # collinear extensions of the trigger must not select distant faces.
        active|=(e>=0).all(1)|((sides*np.roll(sides,-1,axis=1)<0)&(e*h<0)).any(1)
    return active|inside[f].any(1)

def boundary(f):
    edges=Counter((i,j) for i,j,k in f for i,j in [(i,j),(j,k),(k,i)])
    assert max(edges.values())==1
    return {(i,j) for i,j in edges if (j,i) not in edges}

class Overlay:
    def __init__(self,v,f):
        self.v=v
        self.xy=v[:,:2]
        self.xylo=self.xy.min(0)
        edges=np.array(sorted({tuple(sorted((a,b))) for i,j,k in f for a,b in ((i,j),(j,k),(k,i))}))
        self.a=v[edges[:,0]]
        self.b=v[edges[:,1]]
        self.e=self.b-self.a
        self.lo=np.minimum(self.a[:,:2],self.b[:,:2])
        self.hi=np.maximum(self.a[:,:2],self.b[:,:2])
        self.used=np.unique(f)
        self.old=set(tuple(sorted(t)) for t in f)
        self.tested=0

    @lru_cache(maxsize=None)
    def crossing(self,i,j):
        # Both endpoints lie on the source surface. Check all interior crossings.
        a,b=self.v[i],self.v[j]
        d=b-a
        ids=np.flatnonzero(((self.lo<=np.maximum(a,b)[:2])&(self.hi>=np.minimum(a,b)[:2])).all(1))
        den=det(d,self.e[ids])
        ok=np.abs(den)>1e-12
        if not ok.any():return 0.
        ids=ids[ok]
        delta=self.a[ids]-a
        t=det(delta,self.e[ids])/den[ok]
        u=det(delta,d)/den[ok]
        ok=(t>=0)&(t<=1)&(u>=0)&(u<=1)
        self.tested+=int(ok.sum())
        return float(np.max(np.abs(t[ok]*d[2]-delta[ok,2]-u[ok]*self.e[ids[ok],2]),initial=0))

    @lru_cache(maxsize=None)
    def bound(self,face):
        if face in self.old:return 0.
        a,b,c=self.v[list(face)]
        p,q=b-a,c-a
        den=det(p,q)
        xy=np.array([a[:2],b[:2],c[:2]])
        lo,hi=xy.min(0),xy.max(0)
        ids=self.used[((self.xy[self.used]>=lo)&(self.xy[self.used]<=hi)).all(1)]
        delta=self.v[ids]-a
        s=det(delta,q)/den
        t=det(p,delta)/den
        ok=(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
        error=float(np.max(abs(delta[ok,2]-p[2]*s[ok]-q[2]*t[ok]),initial=0))
        if error>.018:return error
        i,j,k=face
        return max(error,self.crossing(i,j),self.crossing(i,k),self.crossing(j,k))

def compact(v,original):
    # Replace a vertex star with a fan only if every face remains upward and its
    # entire area is within budget relative to the ORIGINAL, even after many passes.
    overlay=Overlay(v,original)
    rim=boundary(original)
    fixed={i for pair in rim for i in pair}
    incident=defaultdict(set)
    for face in original.tolist():
        for i in face:incident[i].add(tuple(face))
    def simplify(i,budget):
        fan=sorted(incident[i])
        if i in fixed or len(fan)<3:return False
        cycle={}
        for face in fan:
            k=face.index(i)
            cycle[face[(k+1)%3]]=face[(k+2)%3]
        if len(cycle)!=len(fan) or set(cycle)!=set(cycle.values()):return False
        def dist2(j):
            x,y=v[j,:2]-v[i,:2]
            return x*x+y*y
        for anchor in sorted(cycle,key=dist2):
            new=[(anchor,u,w) for u,w in cycle.items() if anchor!=u and anchor!=w]
            t=v[new]
            if np.min(det(t[:,1]-t[:,0],t[:,2]-t[:,0]))<.001:continue
            if any(overlay.bound(tuple(sorted(face)))>budget for face in new):continue
            for tri in fan:
                for k in tri:incident[k].remove(tri)
            for tri in new:
                for k in tri:incident[k].add(tri)
            return True
        return False

    candidates=list(sorted(incident))
    for tol in (1e-5,.007,.018,.018):
        candidates=[i for i in sorted(candidates,key=lambda k:(len(incident[k]),k)) if not simplify(i,tol)]
    result=np.array(sorted(set().union(*incident.values())),int)
    assert boundary(result)==rim
    assert len(np.unique(result))-(len(result)+len(rim))//2==1
    assert len({i for i,j in rim})==len(rim)
    diffs=[overlay.bound(tuple(sorted(face))) for face in result]
    return result,max(diffs),len(rim)

def generate():
    v,f=load(0)
    # Use exactly the coordinates representable in the FBX, including heights.
    v=v.astype(np.float32).astype(float)
    mask=trim(v,f)
    faces,error,edges=compact(v,f[mask])
    ids,remap=np.unique(faces.ravel(),return_inverse=True)
    stats=dict(shapes=1,hulls=0,triangles=len(faces),vertices=len(ids),boundary_edges=edges,
               covered_triangles=int(mask.sum()),max_error_cm=error*100,buffer_m=bank,
               mode="CTF_USE_COMPLEX_AS_SIMPLE")
    stats["walk"]=routes(v,faces)
    # Check route points on the actual reduced surface as well as on Land.
    mesh=v[faces].tolist()
    stats["walk"]["waiting_height_error_cm"]=max(abs(interpolate(mesh,x,y)-z)*100 for x,y,z in fight["waiting"])
    stats["walk"]["knot_error_cm"]=max(abs(interpolate(mesh,x,y)-z)*100 for t in tracks for x,y,z in t)
    for k in ("way_up","fighters_way","second_exit"):
        assert stats["walk"][k]["grade_error_cm"]<=2,stats["walk"][k]
    assert max(stats["walk"][k] for k in ("knot_error_cm","waiting_height_error_cm"))<=2
    print("CONTACT",stats,flush=True)
    data=dict(vertices=v[ids].tolist(),faces=remap.reshape(-1,3).tolist(),
              zone_sha256=hashlib.sha256(ZONE.read_bytes()).hexdigest())
    (HERE/"contact.json").write_text(json.dumps(data,separators=(',',':')))
    return stats,mask
if __name__=="__main__":generate()
