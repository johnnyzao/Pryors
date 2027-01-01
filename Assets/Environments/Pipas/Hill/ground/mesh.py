"""Build a constrained triangulation. Preserve the existing valley outside the local edit."""
import sys
import hashlib
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sample import *
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector

digest = hashlib.sha256(ZONE.read_bytes()).hexdigest()
raw = list(zip(*[layout["land"][i::4] for i in range(3)]))
ids = layout["landIndex"]
old = {(x,y):z for x,y,z in raw}
points, edges = {},set()
def vertex(x,y):
    return points.setdefault((x,y),len(points))

def line(a,b,n=1,lock=False):
    last = vertex(*a)
    for i in range(1,n+1):
        curr = vertex(*(p+(q-p)*i/n for p,q in zip(a,b)))
        if lock and curr != last:
            edges.add(tuple(sorted((last,curr))))
        last = curr

def work(x,y,pad=0):
    if dist_box(x,y,pit["floor"]) < bank+pad: return True
    return any(path(x,y,t)[0] < r+run+pad for t,r,run in
               zip(tracks,radii,[max(shoulder,toe-crest),fight["width"],exit_way["width"]]))

# Retain the outer triangles verbatim, allowing a ring of unchanged points for blending.
for i in range(0,len(ids),3):
    tri = [raw[j][:2] for j in ids[i:i+3]]
    if any(work(*p,.6) for p in tri): continue
    for a,b in zip(tri,tri[1:]+tri[:1]):
        line(a,b,lock=True)
for p in old:
    if not work(*p): vertex(*p)

# The apron is now the centre of the same mesh, including the otherwise buried approach.
def grid(a,b,step):
    n = math.ceil((b-a)/step)
    return [a+(b-a)*i/n for i in range(n+1)]

def band(a,b,side,offsets,step):
    for d in offsets:
        u,v = [(x+d*side[0],y+d*side[1]) for x,y in (a,b)]
        line(u,v,max(1,math.ceil(math.dist(u,v)/step)),d==0)

# Keep the grade breaks and the full-width landings straight.
xs = set(p[0] for p in approach)
for s in flights:
    x = s["foot"][0]
    xs.update((x+s["tread"],x+s["tread"]*(s["steps"]-1)))
xs.update(grid(crest,toe,.55))
for a,b in zip(approach,approach[1:]):
    if a[2] == b[2]: xs.update(grid(a[0],b[0],1.7))
xs = sorted(xs)
for sign in (-1,1):
    y = axis+sign*radii[0]
    outer = axis+sign*min(shoulder+radii[0], abs(axis-tracks[1][0][1])-radii[1] if sign<0 else math.inf)
    for x in xs:
        line((x,y),(x,outer),5)
    line((xs[0],y),(toe,y),lock=True)
for x in xs:
    line((x,axis-radii[0]),(x,axis+radii[0]),lock=True)

for k in (1,2):
    run = 2*radii[k]
    for p,q in zip(tracks[k],tracks[k][1:]):
        a,b = p[:2],q[:2]
        length = math.dist(a,b)
        side = ((b[1]-a[1])/length,(a[0]-b[0])/length)
        for sign in (-1,1):
            u,v = [(x+sign*radii[k]*side[0],y+sign*radii[k]*side[1]) for x,y in (a,b)]
            line(u,v,math.ceil(length/1.6),True)
            if p[2]!=q[2] or min(p[2],q[2])<0:
                band(u,v,side,[sign*run*j/4 for j in range(1,5)],1.65)
        for x,y in [a,b]:
            line((x-radii[k]*side[0],y-radii[k]*side[1]),(x+radii[k]*side[0],y+radii[k]*side[1]),lock=True)
# Flat where the structure bears. A separate set of contours ties the excavation back to grass.
line((toe,y0),(toe,y1),lock=True)
line((x0,y0),(x1,y0),lock=True)
turn = tracks[2][2]
line(turn[:2],tracks[2][3][:2],lock=True)
line(turn[:2],tracks[2][1][:2],lock=True)
corners = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
for a,b in zip(corners,corners[1:]+corners[:1]):
    l = math.dist(a,b)
    side = ((b[1]-a[1])/l,(a[0]-b[0])/l)
    if a[1]==b[1]==y0:
        clear = y0-tracks[2][2][1]-radii[2]
        if clear>0:
            for f in (0,.25,.5,.75):
                line((x0,y0-clear*f),(tracks[2][2][0],y0-clear*f),6,f==0)
        a = (tracks[2][2][0],y0)
    if a[0]==b[0]==x0:
        line((a[0],axis+radii[0]+shoulder),a,lock=True)
        continue
    band(a,b,side,[bank*j/6 for j in range(7)],1.65)
for x,y in corners:
    for s in range(1,6):
        angle = math.pi*s/12
        for t in (1/3,2/3,1):
            vertex(x+math.copysign(t*bank*math.cos(angle),x-x1 if x<x1 else 1),
                   y+math.copysign(t*bank*math.sin(angle),y-y1 if y<y1 else 1))
for x in grid(x0-bank,x0,1.1):
    for y in grid(y0,y1,1.1):
        if not (abs(y-axis)<radii[0] or abs(y-tracks[1][0][1])<radii[1]): vertex(x,y)

def build(level):
    # Decimate only distant rings. Keep exactly the same walked triangles in every level.
    keep = []
    remap = {}
    for p,i in points.items():
        r = math.dist(p,zone["ring"]["centre"])
        if level and r > (235 if level==1 else 150) and r<800 and \
           math.hypot(*p) < 585 and i%(3 if level==1 else 5)!=0:
            continue
        remap[i] = len(keep)
        keep.append(Vector(p))
    locked = [(remap[i],remap[j]) for i,j in sorted(edges) if i in remap and j in remap]
    vs,_,fs,*_ = delaunay_2d_cdt(keep,locked,[],0,1e-5,False)
    verts = []
    for v in vs:
        x,y = v
        if not work(x,y):
            # Recover exact source heights after the float conversion.
            h = lookup.get((x,y))
        else:
            h = None
        if h is None:
            base = interpolate(source(),x,y)
            h = shape(x,y,base or 0)
        verts.append([x,y,h])
    return {"vertices":verts,"faces":fs,"zone_sha256":digest}

lookup = {tuple(Vector(p)):z for p,z in old.items()}
for lod in range(3):
    data = build(lod)
    print("GROUND",lod,len(data["vertices"]),len(data["faces"]),flush=True)
    (HERE/("surface.json" if not lod else f"lod{lod}.json")).write_text(json.dumps(data,separators=(',',':')))

for stage in ("finish.py","metadata.py","verify.py"):
    runpy.run_path(str(HERE/stage),run_name="__main__")
