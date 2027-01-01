"""Yard metres. Pure Python for stand support placement, including in Blender."""
import json
import math
import re
import runpy
from pathlib import Path
from functools import lru_cache

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SRC = ROOT / "Assets/Environments/Pipas/Miradouro"
ZONE = HERE.parent / "zone.json"
zone = json.loads(ZONE.read_text(encoding="utf-8-sig"))
layout = runpy.run_path(str(SRC / "runtime_layout.py"))["adapt"](
    json.loads((SRC / "out/a.json").read_text()))
up, fight, exit_way, pit = [zone[k] for k in ("way_up", "fighters_way", "second_exit", "hollow")]
x0, y0, x1, y1 = pit["floor"]
floor = pit["height"]
bank = pit["bank_run"]
axis = up["centreline"][0][1]
crest = up["bridge_start"]
def measure(field, text, regex):
    return float(up[field]) if field in up else float(re.search(regex, text)[1])

shoulder = measure("shoulder_run", up["earth"], r"shoulders out ([\d.]+) m")
toe = measure("bank_end", up["earth"], r"by X (\d+(?:\.\d+)?)")
flights = sorted([s for s in zone["stairs"] if s["name"].startswith("approach")],
                 key=lambda s: s["foot"][0])
assert all(s["direction"] == [1,0] and s["foot"][1] == axis for s in flights)
assert toe > crest and floor == zone["ring"]["height"]
approach = [[*p] for p in up["centreline"] if p[0] < crest] + [[crest,axis,up["centreline"][-1][2]]]
tracks = [approach, fight["centreline"], exit_way["centreline"]]
radii = [t["width"]/2 for t in (up,fight,exit_way)]

def clamp(v):
    return max(0.,min(1.,v))

def smooth(v):
    t = clamp(v)
    return t*t*(3-2*t)

def dist_box(x,y,rect):
    a,b,c,d = rect
    return math.hypot(max(a-x,0,x-c),max(b-y,0,y-d))

def path(x,y,line):
    best = math.inf
    for (a,b,h),(c,d,k) in zip(line,line[1:]):
        u,v = c-a,d-b
        t = clamp(((x-a)*u+(y-b)*v)/(u*u+v*v))
        r = math.hypot(x-a-t*u,y-b-t*v)
        if r < best:
            best, z = r,h+(k-h)*t
    return best,z

def profile(x):
    for (a,_,h),(b,_,k) in zip(approach,approach[1:]):
        if x < b:
            t = clamp((x-a)/(b-a))
            # The stringer covers a sloped subgrade below the tread tops.
            if k<=h: return h
            n = next(s["steps"] for s in flights if s["foot"][0] == a)
            return h+(k-h)*t - min(t*n,(1-t)*n,1)*up["recess"]
    return approach[-1][2]

def shape(x,y,old):
    if toe-1e-5<=x<=x1+1e-5 and y0-1e-5<=y<=y1+1e-5:
        return floor
    dp = dist_box(x,y,pit["floor"])
    df,zf = path(x,y,tracks[1])
    de,_ = path(x,y,tracks[2])
    # Continue the grade across the full width at the inside of both turns.
    _,ze = path(x,y,tracks[2][2:4])
    df,de = max(0,df-radii[1]), max(0,de-radii[2])
    dx = max(0,approach[0][0]-x,x-crest)
    dy = max(0,abs(y-axis)-radii[0])
    da = math.hypot(dx,dy)
    w = 1-smooth(dp/bank)
    z = old + w*(floor-old)
    z += (zf-z)*(1-smooth(df/fight["width"]))
    # Keep the southern escape grade even where its inner edge meets the pit.
    fade = exit_way["width"]
    if y > tracks[2][2][1]:
        clear = y0-tracks[2][2][1]-radii[2]
        fade = min(fade,max(.001,clear)+max(0,x0-x))
        # Inside the elbow the crossfall must vanish before the stair landing.
        blend = smooth((y-tracks[2][2][1])/max(.001,clear+radii[2]))
        ze += (floor-ze)*blend*smooth((x-x0)/max(.001,tracks[2][2][0]-radii[2]-x0))
    z += (ze-z)*(1-smooth(de/fade))*smooth(df/max(df+de,1e-8))
    # Between the high road and the fighters interpolate from lip to lip.
    if da < max(shoulder,toe-crest) and x < toe:
        weight = (1-smooth(dy/shoulder))*(1-smooth(max(0,x-crest)/(toe-crest)))
        weight *= 1-smooth(max(0,approach[0][0]-x)/shoulder)
        if y < axis:
            weight *= smooth(df/max(df+dy,1e-8)) / max(1e-8,1-smooth(dy/shoulder)) if df+dy < shoulder else 1
            weight = clamp(weight)
        z += (profile(x)-z)*weight*smooth(de/radii[2])
    return z

@lru_cache(maxsize=1)
def source():
    v = list(zip(*[layout["land"][i::4] for i in range(3)]))
    f = layout["landIndex"]
    return [[v[j] for j in f[i:i+3]] for i in range(0,len(f),3)]

def interpolate(faces,x,y):
    for (a,b,h),(c,d,k),(e,f,l) in faces:
        if not (min(a,c,e)-1e-6 <= x <= max(a,c,e)+1e-6 and min(b,d,f)-1e-6 <= y <= max(b,d,f)+1e-6):
            continue
        det = (c-a)*(f-b)-(d-b)*(e-a)
        s = ((x-a)*(f-b)-(y-b)*(e-a))/det
        t = ((c-a)*(y-b)-(d-b)*(x-a))/det
        if min(s,t,1-s-t) >= -1e-6:
            return h+(k-h)*s+(l-h)*t

@lru_cache(maxsize=1)
def exported():
    p = HERE / "surface.json"
    if p.exists():
        data = json.loads(p.read_text())
        import hashlib
        if data["zone_sha256"] == hashlib.sha256(ZONE.read_bytes()).hexdigest():
            return [[data["vertices"][i] for i in f] for f in data["faces"]]
    return None

def height(x,y):
    if exported():
        z = interpolate(exported(),x,y)
        if z is None:
            raise ValueError((x,y))
        return z
    return shape(x,y,interpolate(source(),x,y) or 0.)
