"""Run in Blender 4.5 in the project root. Export every prop with the same SteelProps sheet as the ATM."""
import json
import math
import runpy
import sys
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Shared/SteelProps"))
from steel import Steel

EXPORT = HERE.parents[4] / ".agents/skills/pryors-decor/scripts/export_prop.py"
UV = [(0, 0), (1, 0), (1, 1), (0, 1)]


def box(p, q, region, bevel=0, faces="fklrtb"):
    k.bx(m, p, q, {faces: region}, bevel if near else 0,
         region[2:] if near and bevel and region.startswith("p_") else None)


def tube(at, axis, r, a, b, side="steel", cap="steel", back=None, end=None):
    k.tube(m, at, axis, r, a, b, (12, 8, 8)[level], side, cap, back, end)


def garage():
    # Keep a lip between the existing recessed display and the sun shield.
    for sign in (-1, 1):
        y = 16.4 * sign
        box((29.32, y-.5, 105.5), (30.45, y+.5, 129.5), "steel")
        box((29.1, y*1.72-1.6, 3.8), (31, y*1.72+1.6, 8.6), "black")
    box((29.4, -15.9, 105.55), (30.5, 15.9, 106.3), "steel")
    box((29, -29, 10), (30, 29, 13), "black", .2)
    box((29, -21, 17), (29.6, 21, 29), "p_char", .25)
    box((29.6, -20, 18), (29.8, 20, 28), "grille", faces="f")
    box((29.2, -13.1, 69), (33.4, 13.1, 70), "steel", .22)
    box((32.6, -13.1, 70), (33.4, 13.1, 71.3), "black", .15)
    for sign in (-1, 1):
        y = sign*12.7
        box((29.2, y-.4, 70), (32.6, y+.4, 74), "black")
        # Narrow side service vents and screw heads, outside the navy side walls.
        k.bx(m, (-24, min(sign*36, sign*36.3), 34), (11, max(sign*36, sign*36.3), 46),
             {"l" if sign == 1 else "r": "grille"})
    box((29, -26, 150), (29.65, 26, 153), 'p_navy', .15)
    if level == 2:
        return
    tube((26.5, 73), 0, 2.45, 29, 30, "steel", "lock")
    box((30.4, -14.8, 92.5), (32.8, -4.2, 93.3), "steel", .15)
    box((30.4, -14.8, 88.8), (32.3, -4.2, 89.7), "black", .15)
    if near:
        for i in range(3):
            for j in range(4):
                y, z = 3.95+4.05*i, 86.8+2.84*j
                box((30.4, y-1.5, z-1.06), (31.22, y+1.5, z+1.06),
                    "p_mint" if not (i or j) else "steel", .16)
        for y in (-30.3, 30.3):
            for z in (6.2, 101, 152):
                tube((y, z), 0, .66, 29, 29.27, "black", "lock")
        for z in (25, 133):
            for h in (-5.1, 4.45):
                tube((29.9, -33), 2, 1.05, z+h, z+h+.65, "black", "steel", "steel")
        box((29, -6.5, 98.4), (29.55, -3, 99.3), "p_green")
        box((29, -11, 98.4), (29.55, -7.5, 99.3), "amber")


def board():
    for s in (-45, 45):
        box((-2.5, s-2.5, 0), (2.5, s+2.5, 145), "wood", .26)
    box((2.5, -51, 58), (6.5, 51, 138), "p_char", .25)
    for z in (58, 135):
        box((6.5, -51, z), (7.8, 51, z+3), "walnut", .15)
    if level < 2:
        for y in (-51, 48):
            box((6.5, y, 61), (7.5, y+3, 135), "walnut", .15)
    if near:
        for y in (-45, 45):
            for z in (59.5, 136.5):
                tube((y,z), 0, .58, 7.8, 7.82, "steel", "lock")


def wheel():
    n, w = ((24, 6), (16, 4), (12, 4))[level]
    def ring(i, j):
        a, b = math.tau*i/n, math.tau*j/w
        normal = (math.sin(b), math.cos(a)*math.cos(b), math.sin(a)*math.cos(b))
        return Vector((0, 19*math.cos(a), 19*math.sin(a)))+Vector(normal)*1.8, normal
    for i in range(n):
        for j in range(w):
            p, ns = zip(*(ring(i+u, j+v) for u, v in UV))
            k.face(m, p, list(ns), "steel", UV)
    box((-1.15, -1.5, -18), (1.15, 1.5, 18), "black", .23)
    tube((0, 0), 0, 3.8, -3.9, 2.1, "steel", "dial")
    tube((0, 19), 0, 2.38, 1.4, 15, "walnut", "steel", "steel", 2)
    if near:
        for x in (2, 13.9):
            tube((0, 19), 0, 2.4, x, x+.65, "brass", "steel", "steel")


def camera():
    for i in range(3):
        a = i*math.tau/3
        start = Vector((37*math.cos(a), 37*math.sin(a), 0))
        end = Vector((4*math.cos(a), 4*math.sin(a), 136))
        tangent = Vector((-math.sin(a), math.cos(a), 0))
        radial = tangent.cross(end-start).normalized()
        corners = [tangent*u+radial*v for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for j in range(4):
            u,v = corners[j], corners[(j+1)%4]
            k.face(m, [start+Vector((u.x*1.25,u.y*1.25,0)), start+Vector((v.x*1.25,v.y*1.25,0)), end+v*2, end+u*2],
                   tuple((u+v).normalized()), "wood", UV)
        k.tube(m, tuple(start[:2]), 2, 2, 0, 3, 4 if level == 2 else 8, "black", "black")
    tube((0,0), 2, 7.5, 132, 136, "steel", "steel", "black")
    box((-10,-13,136),(10,13,156),"p_char",.55)
    tube((0,146),0,7,10,21,"black","glass",end=6)
    box((-3,-4,156),(4,4,159),"black",.15)
    if level < 2:
        tube((0,146),0,6.6,18,20,"steel","black")
        tube((0,146),0,4.7,21,21.3,"black","screen")
        box((-10.5,-6,147),(-10,6,154),"screen")
    if near:
        tube((1,9),2,2.1,156,157.5,"steel","dial")
        box((-10.1,-13.6,137),(10.2,-10.7,155),"black",.35)


def recorder():
    box((-12,-17,0),(12,17,7.5),"p_char",.45)
    box((-8,-7,7.5),(2,13,8.5),"steel",.22)
    if level < 2:
        box((-7.55,-6.45,8.5),(1.6,12.45,8.7),"dark")
        box((-9,-15.8,7.5),(4,-9,7.85),"grille")
        for i in range(6):
            y = -6.7+3.45*i
            box((5,y,7.5),(10,y+3,8.55),"p_cream" if i%2 else "steel",.13)
    tube((-9,15),2,1.3,7.5,8.7,"black","dial")


def reel():
    tube((0,0),2,2.8,-.5,.75 if level==2 else .5,"steel","dial","dark")
    if level < 2:
        tube((0,0),2,.77,.5,.75,"black","black")
    if near:
        for i in range(3):
            a = math.tau*i/3
            k.tube(m,(1.65*math.cos(a),1.65*math.sin(a)),2,.55,.5,.6,6,"dark","dark")


def shoes():
    # The silver pump profile from the approved drive-in activity, with a closed sole and lining.
    for side in (-1,1):
        n = (21, 11, 6)[level]
        def section(i):
            u = i/n
            rise = .65+9.5*(.5+.5*math.cos(math.pi*min(1,u/.42)))
            half = 2.4+5*u if u<.12 else 3+1.2*math.sin((u-.12)/.6*math.pi*.9) if u<.72 else 3.4*((1-u)/.28)**.62+.1
            wall = 5-12*u if u<.2 else 2.6-4.5*(u-.2) if u<.5 else 1.25+3*min(1,(u-.5)/.2)
            wall *= 1-.6*max(0,(u-.85)/.15)
            y = side*(5.6+u*2)
            def p(t,z): return (25*u-12.5,y+half*t,rise+z)
            return [p(-.89,-.65),p(.89,-.65),p(1,wall*.58),p(.83,wall),
                    p(0,wall*1.2 if u>.58 else .05),p(-.83,wall),p(-1,wall*.58)]
        for i in range(n):
            a,b = section(i),section(i+1)
            for j in range(7):
                h=(j+1)%7
                pts = [a[j],a[h],b[h],b[j]]
                normal=(Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[3])-Vector(pts[0])).normalized()
                region = "black" if j==0 else "walnut" if j in (3,4) and i/n<.58 else "steel"
                k.face(m,pts,tuple(normal),region,UV)
        for i in (0,n):
            p=section(i)
            for a,b in ((1,4),(4,5),(5,6),(1,2),(2,3)):
                k.face(m,[p[4] if a in (1,2) and b!=4 else p[0],p[a],p[b]],(-1 if not i else 1,0,0),"steel",UV[:3])
        tube((-11.4,side*5.7),2,.62,0,9.5,"steel",None if level == 2 else "steel","black",1.3)


for name, fn, budget in (("Garage",garage,1800),("Board",board,600),("Crank",wheel,650),
                         ("Camera",camera,500),("Deck",recorder,700),("Reel",reel,200),("Shoes",shoes,700)):
    folder = HERE/name
    folder.mkdir(exist_ok=True)
    spec = dict(id="Pipas"+name, title=name, family="SteelProps", sheet="../../../../Shared/SteelProps",
                content="Interiors", mount="wall" if name in ("Garage","Crank","Reel") else "floor",
                budget=budget, moves={}, meshes={"":{"parts":["Body"],"collision":[]}}, lod_screen=[1,.13,.04])
    path = folder/"prop.json"
    path.write_text(json.dumps(spec,indent=2))
    k=Steel(folder/"build.py")
    def build(lod):
        global m, level, near
        m,level,near=k.mesh(),lod,lod==0
        fn()
        return {"Body":m}
    k.done(build)
    d,w,h=json.loads((folder/"report.json").read_text())["LOD0"]["size_cm"]
    spec["size_cm"]=[w,d,h]
    path.write_text(json.dumps(spec,indent=2)+"\n")
    runpy.run_path(str(EXPORT))



