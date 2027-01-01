"""Numerical audit in plan space. No engine modules or third party geometry libraries."""
from sample import *
from collections import defaultdict, Counter
import hashlib
import numpy as np

def load(lod):
    data = json.loads((HERE/(f"lod{lod}.json" if lod else "surface.json")).read_text())
    assert data["zone_sha256"] == hashlib.sha256(ZONE.read_bytes()).hexdigest()
    return np.asarray(data["vertices"]), np.asarray(data["faces"],int)

def det(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def plane(tris):
    n = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    assert np.all(n[:,2]>0)
    return np.c_[-n[:,:2],np.sum(n*tris[:,0],axis=1)] / n[:,2,None]

def topology(v,f):
    edges = Counter((int(a),int(b)) for face in f for a,b in zip(face,face[[1,2,0]]))
    rim = {a:b for a,b in edges if (b,a) not in edges}
    assert max(edges.values())==1 and len(v)-(len(edges)+len(rim))//2+len(f)==1
    assert len(set(rim.values())) == len(rim)
    assert len(np.unique(v[:,:2],axis=0))==len(v)
    # A consistently oriented disc with the same simple outer loop is a single cover.
    outer = np.array(raw[-len(rim):],dtype=np.float32)
    assert set(map(tuple,v[list(rim),:2])) == set(map(tuple,outer[:,:2])) and len(rim)==44
    t = v[f]
    grad = plane(t)
    area = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]/2
    return dict(triangles=len(f),vertices=len(v),outer_edges=len(rim),interior_open_edges=0,
                min_area_m2=float(area.min()),area_m2=float(sum(area)),
                steepest_deg=float(np.degrees(np.arctan(np.linalg.norm(grad[:,:2],axis=1))).max()))

def clip(poly,fn):
    out=[]
    a = poly[-1]
    d = fn(a)
    for b in poly:
        e = fn(b)
        if (d>=0)!=(e>=0):
            out.append(a+(b-a)*(d/(d-e)))
        if e>=0: out.append(b)
        a,d = b,e
    return out

def volumes(tris):
    # Overlay the old and new TINs, split each convex intersection at dh=0.
    # Integrate each linear function exactly on a fan of triangles.
    old = np.asarray(source())
    base = np.array(raw[:88])
    centre = base.mean(0)
    apron = np.array([[centre,a,b] for a,b in zip(base,np.roll(base,-1,0))])
    old = np.vstack((old,apron[:,::-1]))
    a,b = old[:,:,:2].min(1),old[:,:,:2].max(1)
    co = plane(old)
    added = dug = area = 0.
    peaks = [0.,0.]
    lo = np.min([p[:2] for t in tracks for p in t]+[[x0,y0]],0)-bank*3
    hi = np.max([p[:2] for t in tracks for p in t]+[[x1,y1]],0)+bank*3
    sub = tris[((tris[:,:,:2].min(1)<=hi)&(tris[:,:,:2].max(1)>=lo)).all(1)]
    for tri,g in zip(sub,plane(sub)):
        xy = tri[:,:2]
        for j in np.flatnonzero(((a<=xy.max(0))&(b>=xy.min(0))).all(1)):
            poly = list(xy)
            for u,v in zip(old[j],old[j,[1,2,0]]):
                poly = clip(poly,lambda p:det(v-u,p-u[:2]))
                if not poly: break
            if len(poly)<3:continue
            f = g-co[j]
            heights = [np.array([*p,f[0]*p[0]+f[1]*p[1]+f[2]]) for p in poly]
            for i,sign in enumerate([1,-1]):
                side = clip(heights,lambda p:sign*p[2])
                if len(side)<3:continue
                peaks[i]=max(peaks[i],max(sign*p[2] for p in side))
                for u,v in zip(side[1:],side[2:]):
                    size = det(u-side[0],v-side[0])/2
                    vol = size*(side[0][2]+u[2]+v[2])/3
                    if i==0: added+=vol
                    else: dug-=vol
                    if abs(vol)>1e-10: area+=size
    return dict(fill_m3=added,cut_m3=dug,max_fill_m=peaks[0],max_cut_m=peaks[1],changed_m2=area)

raw = list(zip(*[layout["land"][i::4] for i in range(3)]))
def routes(v,f):
    tris = v[f]
    g = plane(tris)
    output = {}
    for key,t,r in zip(("way_up","fighters_way","second_exit"),tracks,radii):
        max_angle = error = 0.
        samples = 0
        for a,b in zip(t,t[1:]):
            u = np.subtract(b,a)
            L = np.linalg.norm(u[:2])
            d = u[:2]/L
            ortho = np.array([-d[1],d[0]])
            uv = tris[:,:,:2]-a[:2]
            s,w = uv@d,uv@ortho
            candidates = np.flatnonzero((s.max(1)>1e-5)&(s.min(1)<L-1e-5)&(w.max(1)>-r+1e-5)&(w.min(1)<r-1e-5))
            for j in candidates:
                poly = list(np.array([s[j],w[j],tris[j,:,2]]).T)
                for k,sign,z in [(0,1,0),(0,-1,L),(1,1,-r),(1,-1,r)]:
                    poly = clip(poly,lambda p:sign*(p[k]-z))
                    if len(poly)<3: break
                if len(poly)<3:continue
                area=sum(det(b1-poly[0],b2-poly[0]) for b1,b2 in zip(poly[1:],poly[2:]))/2
                if area<1e-6:continue
                samples+=1
                covered = key=="way_up" and u[2]!=0
                if covered: continue
                angle = math.degrees(math.atan(math.hypot(*g[j,:2])))
                max_angle = max(max_angle,angle)
                for p in poly:
                    xy = a[:2]+p[0]*d+p[1]*ortho
                    want = a[2]+p[0]*u[2]/L
                    if key=="second_exit":
                        want = shape(*xy,0.)
                    error=max(error,abs(p[2]-want))
        output[key] = dict(triangles_clipped=samples,max_deg=max_angle,grade_error_cm=100*error)
    output["waiting_height_error_cm"] = max(abs(height(x,y)-z)*100 for x,y,z in fight["waiting"])
    output["knot_error_cm"] = max(abs(height(x,y)-z)*100 for t in tracks for x,y,z in t)
    output["approach_pitch_deg"] = max(math.degrees(math.atan(s["rise"]/s["tread"])) for s in flights)
    return output

