"""TestZone purple key home. Same local coordinates and room API as TownInteriors.
Two floor levels, separate interactive actors. All lengths are cm.
"""
import json
import math
import random
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ENV = HERE.parents[1]
ROOT = ENV.parents[1]
sys.path[:0] = [str(ENV / "TownInteriors"), str(ROOT / "Tools")]
import rooms as kit
from clay import PALETTE

# Model, X, Y, floor, yaw. Only the game creates these parts.
CACHE = ((4, -390, -386, 4, 0), (3, -408, -15, 4, 0), (5, 155, 35, 4, -90),
         (2, 395, 167, 4, 180), (0, 403, 342, 4, 180), (1, -406, 165, 4, 0),
         (7, 203, 94, 4, 90), (5, 1340, -240, 4, 180), (0, 1333, -35, 4, 180),
         (2, -395, 223, 328, 0), (1, -406, -324, 328, 0),
         (0, 565, 11, 328, -90), (7, 1336, -130, 328, 180))
LIGHTS = ((-199, -224, 237), (218, -156, 249), (-43, 263, 253))
EXTENSION_LIGHTS = ((926,-172,246), (550,296,257), (905,325,579), (-118,-141,561),
                    (-106,274,568), (483,-191,572), (1106,-190,569), (436,130,583))
COLOURS = {**PALETTE, **kit.COLOURS, "steel": "979795", "glass": "474948",
           "sage": "6A756F", "chalk": "D3CEC0", "shell": "A9A494", "clay": "89604F",
           "black": "292827", "linen": "D8D1C0", "grey": "8D8984", "paper": "DAD3C0",
           "azul": "687988", "leaf": "515F43", "lime": "777F58", "pine": "3C4B3C",
           "petrol": "43514F", "terracotta": "87543E", "lemon": "B39652",
           "ink": "25272A", "oat": "BCA484", "tomato": "8D3E2C", "salmon": "9F6750",
           "mint": "9EA899", "brass": "937652", "warm": "FFE9CB", "mustard": "957242",
           "orange": "B36234", "sky": "99A6AC", "pearl": "C7C4AF", "hill": "8A897F",
           "wave": "697C7E", "navy": "394655", "wine": "6F423F", "kraft": "A88762"}
FURNITURE = ENV / "Interiors"
SHEETS = {"HouseFurniture": FURNITURE / "DrawerChest/final", "HouseSoft": ENV / "Shared/HouseSoft"}
REGIONS = {family: json.loads((path / "regions.json").read_text()) for family, path in SHEETS.items()}
WOOD, FABRIC, WEAVE = "HouseFurniture:board", "HouseSoft:blue", "HouseSoft:olive"
LEDGE = "HouseFurniture:rail"
CLOTH = "HouseSoft:linen"
MAT = "HouseSoft:cushion"
# Shared materials and their existing paths. No changes to shared packages.
TOWN = "/Game/Pryors/Art/Town/"
MATERIALS = {"Paint": TOWN + "M_Town_Paint", "Glow": TOWN + "M_Town_Glow",
             "Plaster": TOWN + "MI_Town_Trim_cloud", "Stone": TOWN + "MI_Town_Stone_granite",
             **{k: "/Game/Pryors/Environments/Interiors/M_" + k for k in SHEETS}}


def slot(key):
    family = key.split(":")[0]
    return "Paint" if family in ("Flat", "Glass", "Gloss") else family


def linear(tone):
    rgb = [int(COLOURS[tone][i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb)


class Faces(dict):
    """Town position and normal arrays with optional per-corner sheet UVs."""
    def __init__(self):
        super().__init__()
        self.uv = {}


def atlas(key, u, v):
    family, region = key.split(":")
    x, y, w, h = REGIONS[family][region]
    return ((x + 2 + u * (w - 4)) / 1024, (y + 2 + v * (h - 4)) / 1024)


def map_face(m, key, vertices, uv):
    m.poly(key, *vertices)
    out = m.faces.uv.setdefault(key, [])
    for i in range(1, len(vertices) - 1):
        out.extend(atlas(key, *uv[j]) for j in (0, i, i + 1))


def sheet_projection(faces, key):
    """Fit the dominant side to each timber or cloth island. Town polygons are triangle fans."""
    arr = faces[key]
    out = []
    for i in range(0, len(arr), 18):
        p = [arr[j:j + 3] for j in range(i, i + 18, 6)]
        n = arr[i + 3:i + 6]
        axes = [a for a in range(3) if a != max(range(3), key=lambda k: abs(n[k]))]
        lo = [min(q[a] for q in p) for a in axes]
        spans = [max(q[a] for q in p) - low for low, a in zip(lo, axes)]
        indices = sorted(range(2), key=lambda k: spans[k], reverse=key != WOOD)
        for q in p:
            out.append(atlas(key, *((q[axes[k]] - lo[k]) / max(.05, spans[k]) for k in indices)))
    return out


def corners(faces, key):
    values = faces[key]
    family, tone = key.split(":")
    if slot(key) in ("Paint", "Glow"):
        r, g, b = linear(tone)
        first, second = (r, g), (b, {"Glass": .18, "Gloss": .34}.get(family, .68))
    else:
        first, second = (0., 0.), (0., .6)
    uvs = faces.uv.get(key)
    if family in SHEETS and uvs is None:
        uvs = sheet_projection(faces, key)
    if uvs is not None:
        assert len(uvs) * 6 == len(values), key
    for i in range(0, len(values), 6):
        yield values[i:i + 3], values[i + 3:i + 6], uvs[i // 6] if uvs else first, second


def place_prop(p, name, scale=(1, 1, 1)):
    """Read the fixed, single-body GLBs from HouseKit. Keep original UVs, hard edges and LODs."""
    folder = FURNITURE / name / "final"
    prop = json.loads((folder / "prop.json").read_text(encoding="utf-8"))
    data = (folder / f"SM_{name}_LOD{p.m.level}.glb").read_bytes()
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:end])
    assert len(gltf["nodes"]) == 1 and set(gltf["nodes"][0]) <= {"name", "mesh"}
    primitive, = gltf["meshes"][0]["primitives"]

    def read(index, fmt):
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        start = end + 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        assert "byteStride" not in view and struct.calcsize(fmt) * accessor["count"] == view["byteLength"]
        return list(struct.iter_unpack(fmt, data[start:start + view["byteLength"]]))

    attributes = primitive["attributes"]
    points = read(attributes["POSITION"], "<fff")
    normals = read(attributes["NORMAL"], "<fff")
    uv = read(attributes["TEXCOORD_0"], "<ff")
    indices = read(primitive["indices"], "<H")
    key = prop["family"] + ":" + name
    out = p.m.faces.setdefault(key, [])
    mapped = p.m.faces.uv.setdefault(key, [])
    sx, sy, sz = scale
    for start in range(0, len(indices), 3):
        # glTF (x,y,z) -> Blender (x,-z,y) -> town (-x,-z,y). Reverse winding.
        for j in (0, 2, 1):
            index, = indices[start + j]
            x, y, z = points[index]
            position = p.p(-100*x*sx, -100*z*sy, 100*y*sz)
            a, b, c = normals[index]
            a, b, c = -a/sx, -c/sy, b/sz
            length = math.sqrt(a*a + b*b + c*c)
            out.extend((*position, (a*p.c-b*p.s)/length, (a*p.s+b*p.c)/length, c/length))
            mapped.append(uv[index])
    for shape in prop["meshes"][""]["collision"]:
        centre, size = shape["centre_cm"], shape["size_cm"]
        bounds = [scale[i] * (centre[i] + sign*size[i]/2) for sign in (-1, 1) for i in range(3)]
        p.solid(*bounds)


def floor(m, west=-430, east=430):
    m.solid(west, -450, 0, east, 450, 4)
    m.box("Flat:black", west, -450, .1, east, 450, 3.8)
    rng = random.Random(58 + west)
    for row in range(60):
        y = -450 + row*15
        x = west - rng.randint(8, 131)
        while x < east:
            end = x + rng.randint(133, 186)
            a, b = max(west, x), min(east, end)
            if b - a > .6:
                u, v = rng.uniform(.03, .76), rng.uniform(0, .13)
                span = (b-a)/217
                if rng.randrange(2):
                    v, span = 1-v, -span
                map_face(m, "HouseFurniture:boards",
                         [(a+.16, y+.14, 4), (b-.16, y+.14, 4), (b-.16, y+14.86, 4), (a+.16, y+14.86, 4)],
                         [(u,v), (u,v+span), (u+.19,v+span), (u+.19,v)])
            x = end


def curtains(side, x, end, tone):
    u = side.U(x)
    span = 121 if x<0 else 102
    side.block("Gloss:brass", u-span, 259, u+span, 261.5, 10, 12)
    for sign in (-1, 1):
        side.block("Gloss:brass", u+sign*86-1, 258, u+sign*86+1, 262, 0, 11)
        width = 32 + sign*3
        count = (14, 8, 4)[side.m.level]
        def point(i, j):
            z, k = ((end, 1.20), (137, .87), (259, 1))[j]
            t = i/count
            phase = math.cos(i*math.pi)
            return side.at(u + sign*(span-4 - width*k*t), z + phase*(1 if not j else 0), 11 + 2.4*phase)
        for i in range(count):
            for j in (0, 1):
                q = [point(i,j), point(i+1,j), point(i+1,j+1), point(i,j+1)]
                side.m.poly(tone, *q)
                side.m.poly(tone, *q[::-1])


def enclosure(room):
    m = room.m
    floor(m)
    for i, side in enumerate(room.s):
        trims = {0: [(0,549),(749,898)], 3: [(0,360),(498,858)]}
        for a,b in trims.get(i, [(0,side.width)]):
            side.block(LEDGE, a, 4, b, 13, -1, 1.4)
        side.block("Plaster:cloud", 0, 302, side.width, 307.9, -1, 3)
        if i in (1, 3):
            for x in (-263, 263):
                curtains(side, x, 66 if i == 3 else 32, CLOTH if x < 0 else WEAVE)
    for a,b in ((-430,-80), (80,430)):
        m.box("Plaster:cloud", a,55,4,b,71,308)
        m.solid(a,55,4,b,71,308)
        for y in (53,71):
            m.box(LEDGE,a,y,4,b,y+2,13)
    m.box("Plaster:cloud",-80,55,242,80,71,308,True)
    m.solid(-80,55,242,80,71,308)
    for a,b in ((-88,-79.7),(79.7,88)):
        m.box(WOOD,a,52,4,b,74,241.7)
    m.box(LEDGE,-88,52,241.7,88,74,250,True)
    for y in (54,71):
        m.box("Gloss:chalk",-111,y-1,120,-103,y+1.5,130)
        m.box("Flat:shell",-109,y-1.3,122,-105,y+1.8,128)
    for x,y,z in LIGHTS:
        kit.pendant(room.at(x,y,308),308-z-14.88,24,WEAVE if y < 0 else FABRIC)
    kit.mat(room.at(0,-398,2,90), WEAVE, 108, 61)
    kit.hangers(room.s[3],room.s[3].U(124),179,87,["coat:navy","bag:leather"])
    kit.shoes(room.at(131,-413,2,82),"Flat:leather")


def towel(p, length, stripe="Flat:wine"):
    """Tea towel over a chair or worktop. Short checks at the hem."""
    p.box(CLOTH,-11,-13,0,1.2,13,.5)
    p.box(CLOTH,.2,-13,-length,1.2,13,0,True)
    if p.near:
        for y in (-10,-8,7,9):
            p.box(stripe,1.2,y,-length,1.4,y+.7,.4)
        for z in (-length+3,-length+5):
            p.box(stripe,1.2,-13,z,1.5,13,z+.7)


def coffee(p):
    p.cyl(WEAVE,0,0,0,.7,9,n=12)
    p.turn("Gloss:steel",0,0,[(6,.7),(5.9,1.6),(4.1,8),(4.1,9.3),
                               (6.2,18),(6.4,18.7),(2.2,20)],8)
    if p.near:
        p.cyl(kit.DARK,0,0,8.3,9,4.3,n=8)
        p.cyl(kit.DARK,0,0,20,22,1.1,1.5,n=8)
        p.rod(kit.DARK,(0,5,17),(0,10,16),.95)
        p.rod(kit.DARK,(0,10,16),(0,9,10),.9)
        p.rod("Gloss:steel",(0,-5,15),(0,-8,18),1.2)


def kitchen(room):
    s = room.s[2]
    u = s.U(-204)
    kit.tiles(s,u-142,91,u+142,166,15,"Gloss:chalk","Gloss:azul")
    top = kit.worktop(s,u,278,h=92,deep=61,front=WOOD,top="Stone:granite",stove=True)
    kit.cupboard(s,u-66,163,138,69,34,WOOD,3)
    kit.hangers(s,u+71,182,117,["pan","ladle","cloth:wine","pan"])
    kit.bottle(top.to(12,-113),"Gloss:pine",25)
    kit.jar(top.to(15,-19),"Gloss:chalk",17)
    kit.jar(top.to(15,-4),"Gloss:clay",13)
    kit.jar(top.to(14,11),"Gloss:chalk",20)
    kit.plate(top.to(35,-31),11)
    kit.mug(top.to(39,-7),"Gloss:azul")
    kit.radio(room.at(-411,-31,76),"Flat:sage")
    kit.bottle(room.at(-415,8,76),"Gloss:pine",27)
    kit.jar(room.at(-380,-396,189),"Gloss:clay",22,7)
    kit.jar(room.at(-379,-375,189),"Gloss:pine",17,6)
    kit.pot(room.at(-405,-375,189),"Gloss:steel",12,16)
    towel(room.at(-385,-423,189,-90),23)
    # The 26 cm cloth hangs between handles, each 15.2 cm from the centre.
    towel(top.to(61,0,.1),34,"Flat:navy")
    top.box(WOOD,4,10,0,6,36,37,c=.8)
    top.box(WOOD,4,20,37,6,26,44,c=.9)
    # Freestanding oven, knobs, utensil drawer and dark inner glass.
    top.box(kit.DARK,61.7,47,-83,63,93,-4,True)
    top.box("Gloss:steel",63,48,-18,63.6,92,-5)
    top.box("Glass:glass",63,51,-68,63.5,89,-28)
    top.box("Gloss:steel",63,49,-25,67,91,-22,True)
    if top.near:
        for y in (53,64,76,87):
            top.box(kit.DARK,63.5,y-2.5,-14,66,y+2.5,-9,c=.5)
        for i in range(1,19):
            x = u - 142 + i * 284 / 19
            s.block("Flat:shell",x-.22,92,x+.22,166,1.2,1.32)
        for i in range(1,5):
            s.block("Flat:shell",u-142,91+i*15-.22,u+142,91+i*15+.22,1.2,1.32)
    kit.clock(s,s.U(-19),195,18,kit.WOOD)
    # A narrow dining table and a chair pushed back from an unfinished meal.
    place_prop(room.at(-199,-224,4),"Table")
    chair = room.at(-202,-309,2,86)
    kit.chair(chair,WOOD,WEAVE)
    chair.box(WOOD,-20,-16,83,-17,16,88)
    drape = chair.to(-20,0,88,180)
    towel(drape,34)
    drape.box(CLOTH,-11,-13,-23,-10,13,0,True)
    kit.chair(room.at(-139,-195,2,173),WOOD,WEAVE)
    kit.chair(room.at(-200,-127,2,-81),WOOD,FABRIC)
    q = room.at(-199,-224,80)
    q.box(CLOTH,-14,-68,.1,14,68,.65)
    for x in (-11,9):
        q.box("Flat:wine",x,-68,.6,x+1.6,68,.85)
    kit.fruit(q.to(-14,4,.9),("orange","lemon","tomato"),13,"Gloss:chalk")
    coffee(q.to(-25,38,0,12))
    kit.mug(q.to(19,41),"Gloss:chalk")
    kit.papers(q.to(2,42,1),1)
    if q.near:
        d = q.to(2,-42,.9,11)
        kit.plate(d,13,"Gloss:chalk","Gloss:shell")
        for a,b,r in ((3,2,3.8),(-4,-2,2.4),(-2,4,2.2)):
            kit.ball(d.to(a,b,2+r*.79),"Flat:orange" if a<0 else "Flat:clay",r,5)
        for x in (-17,16):
            d.box("Gloss:steel",x,-9,0,x+1.4,8,.6)
        kit.mug(q.to(23,-22),"Gloss:azul")
    # Back of the kitchen, looking towards the bedroom.
    wall = kit.Side(room.m,(-430,55,-80,71),"F")
    kit.picture(wall,173,170,86,57,1,WOOD)


def sitting(room):
    place_prop(room.at(315,8,4,-90),"Sofa")
    kit.rug(room.at(277,-114,2,90),236,152,MAT,WEAVE,"Flat:shell",4)
    place_prop(room.at(299,-112,6,-90),"Table",(.74,.82,.55))
    p = room.at(299,-112,47.8,-90)
    kit.pile(p.to(4,27),3,21)
    kit.mug(p.to(-10,-5),"Gloss:chalk")
    kit.papers(p.to(-5,-28,.1),2)
    kit.cushion(room.at(260,13,63,-86),FABRIC,36)
    kit.cushion(room.at(366,13,63,-94),CLOTH,34)
    s = kit.Side(room.m,(80,55,430,71),"F")
    kit.picture(s,223,174,128,73,3,WOOD)
    kit.plant(room.at(373,-375,4),79,seed=36,n=15)
    kit.lamp(room.at(402,-62,4),162,CLOTH,"Gloss:brass",20,False)
    kit.pile(room.at(136,35,199),4,19,29)
    kit.plant(room.at(179,35,199),31,seed=5,n=9)
    kit.papers(room.at(118,-76,4.2,12),2)
    kit.papers(room.at(202,-160,6.2,21),2)
    kit.basket(room.at(309,-396,2),18,38,FABRIC)


def bedroom(room):
    place_prop(room.at(-325,267,4),"Bed")
    kit.lamp(room.at(-409,159,56),37,CLOTH,"Gloss:sage",12)
    kit.pile(room.at(-402,179,56),2,8,15)
    kit.rug(room.at(-69,271,2),224,205,FABRIC,WEAVE,"Flat:shell",3)
    kit.picture(room.s[2],room.s[2].U(268),157,86,58,3,WOOD)
    kit.picture(room.s[0],room.s[0].U(344),164,68,93,4,WOOD)
    kit.carton(room.at(393,144,214,3),57,45,33,solid=False)
    kit.basket(room.at(396,202,212),19,25,CLOTH)
    kit.pile(room.at(405,322,94),4,3,25)
    kit.flowers(room.at(409,366,94),"Gloss:chalk",("clay","wine","shell"),19)
    kit.papers(room.at(389,348,94.1,75),2)
    # Two boxes conceal the safe from the doorway. Their front edge leaves the lock clear.
    kit.carton(room.at(140,99,4,90),48,43,43)
    kit.carton(room.at(139,99,47,86),39,33,24,solid=False)
    kit.carton(room.at(266,98,4,90),48,43,36)
    kit.shoes(room.at(-373,354,2,-7),kit.WOOD)
    kit.basket(room.at(-392,404,2),22,42,WEAVE)
    kit.papers(room.at(-173,196,4.1,-13),3)
    kit.papers(room.at(-128,221,6.2,8),2)
    kit.papers(room.at(-40,303,6.1,-45),2)
    place_prop(room.at(208,403,4,-90),"Table",(.69,.94,1))
    kit.chair(room.at(176,357,2,83),WOOD,WEAVE)
    kit.pile(room.at(254,408,80),4,6,28)
    kit.lamp(room.at(164,413,80),34,CLOTH,kit.DARK,11,False)
    kit.papers(room.at(197,400,80.1,-39),3)
    kit.mug(room.at(229,390,80),"Gloss:clay")
    kit.carton(room.at(110,414,4,-85),44,36,40)
    rear = kit.Side(room.m,(80,55,430,71),"B")
    kit.hangers(rear,224,184,80,["coat:moss","bag:leather"])
    kit.picture(rear,122,162,63,44,1,WOOD)
    kit.pile(room.at(204,93,42),3,18,24)
    kit.papers(room.at(228,147,4.2,13),2)
    kit.plant(room.at(44,412,4),68,seed=11)
    kit.hangers(room.s[1],room.s[1].U(-85),173,118,["bag:leather","coat:ink","hat:oakdark"])


def wing_wall(m, x0, x1, side):
    """Local decorator with u along the inner face and coordinates relative to the whole house."""
    frame = kit.Room(m,x1-x0+42,940,308,3,136)
    wall = frame.s[side]
    shift = (x0+x1)/2
    wall.o = (wall.o[0]+shift,wall.o[1],0)
    if side in (1,3):
        wall.half -= shift*wall.sign
    return wall


def wing_trim(m):
    # The facade supplies the threshold at the street and both slabs. Line only the new passage.
    m.box("Stone:granite",430,-300,0,450,-100,4)
    m.solid(430,-300,0,450,-100,4)
    for y0,y1 in ((-307,-299.7),(-100.3,-93)):
        m.box(WOOD,427,y0,4,453,y1,253.7)
    m.box(LEDGE,427,-307,253.7,453,-93,262,True)
    for low,x0,x1,windows in ((4,450,1360,(666,1110)),(328,-430,1360,(-263,263,666,1110))):
        for i in range(4):
            s = wing_wall(m,x0,x1,i)
            runs = [(0,150),(350,900)] if low==4 and i==2 else [(0,s.width)]
            for a,b in runs:
                s.block(LEDGE,a,low,b,low+9,0,2)
            s.block("Plaster:cloud",0,low+298,s.width,low+303.9,0,3)
            if i not in (1,3):
                continue
            for x in windows:
                if low==4 and i==1:
                    # The stairs run by these panes. Keep the rear reveal clear.
                    continue
                u = s.U(x)
                span = {-263:121,263:102,666:204,1110:219}[x]
                s.block("Gloss:brass",u-span,low+255,u+span,low+257,7,9)
                bottom = low + (25 if x!=666 else 9)
                for sign in (-1,1):
                    edge = u+sign*(span-5)
                    s.block("Flat:black",edge-1,low+254,edge+1,low+258,0,8)
                    kit.curtain(s,edge,bottom,low+255,39 if x!=666 else 32,
                                CLOTH if x in (666,-263) else WEAVE,-sign)
    for x,y,z in EXTENSION_LIGHTS:
        top = 308 if z<308 else 632
        kit.pendant(kit.Put(m,x,y,top),top-z-13.64,22,WEAVE if y<0 else CLOTH)


def stairs(m):
    """18 solid 18 cm rises. A straight flight, with clear upper and lower landings."""
    x0,x1,y0,y1 = 620,1230,235,425
    run = (x1-x0)/18
    p = kit.Put(m,0,0)
    for i in range(18):
        a = x0 + run*i
        b = x0 + run*(i+1)
        z = 4+18*(i+1)
        m.solid(a,y0,4,b,y1,z)
        m.box("Plaster:cloud",a,y0,4,b,y1,z-3)
        m.box(WOOD,a,y0,z-3,b,y1,z,True)
        if m.level<2:
            m.box(LEDGE,a-1.6,y0,z-3,a,y1,z,True)
        for y in (242,418):
            if not m.level or i%3==0 or i==17:
                m.box(kit.DARK,a+2,y-1.3,z,a+4.8,y+1.3,z+91)
            m.solid(a,y-2,z,b,y+2,z+91)
    for y in (242,418):
        p.rod(WOOD,(620,y,111),(1230,y,435),3.1)
        if m.level<2:
            for x,z in ((620,111),(1230,435)):
                p.box(WOOD,x-3.4,y-3.4,z-3.4,x+3.4,y+3.4,z+3.4,True)
        if m.level<2:
            p.rod(kit.DARK,(620,y,64),(1230,y,388),1.3)
    # Upper gallery barrier. The last 130 cm beside the outer wall are the turn at the top.
    for a,b in (((620,231),(1228,231)),((620,429),(1228,429)),((616,231),(616,429))):
        dx,dy = b[0]-a[0],b[1]-a[1]
        count = round(math.hypot(dx,dy)/(21 if m.level==0 else 61))
        for i in range(count+1):
            x,y = a[0]+dx*i/count,a[1]+dy*i/count
            m.box(kit.DARK,x-1.5,y-1.5,328,x+1.5,y+1.5,424)
        m.box(WOOD,a[0]-3,a[1]-3,423,b[0]+3,b[1]+3,429,True)
        m.box(kit.DARK,a[0]-2,a[1]-2,336,b[0]+2,b[1]+2,340,True)
        m.solid(a[0]-3,a[1]-3,328,b[0]+3,b[1]+3,429)


def gallery(m):
    """Three upper rooms open onto the gallery. No doors swing across the stair landing."""
    def wall(x0,y0,x1,y1,z=328):
        m.box("Plaster:cloud",x0,y0,z,x1,y1,632,True)
        m.solid(x0,y0,z,x1,y1,632)
        if z==328:
            m.box(LEDGE,x0-1.3,y0-1.3,z,x1+1.3,y1+1.3,337)
    wall(144,-450,160,50)
    wall(144,216,160,450)
    wall(144,50,160,216,574)
    for y0,y1 in ((43,50.3),(215.7,223)):
        m.box(WOOD,141,y0,328,163,y1,573.7)
    m.box(LEDGE,141,43,573.7,163,223,581,True)
    wall(862,-450,878,40)
    for a,b in ((160,280),(442,696),(852,985),(1145,1360)):
        wall(a,40,b,56)
    for a,b in ((280,442),(696,852),(985,1145)):
        wall(a,40,b,56,574)
        for x0,x1 in ((a-7,a+.3),(b-.3,b+7)):
            m.box(WOOD,x0,37,328,x1,59,573.7)
        m.box(LEDGE,a-7,37,573.7,b+7,59,581,True)
    # The reading bench and two planters keep the centre of the passage clear.
    place_prop(kit.Put(m,375,392,328,-90),"Sofa",(.91,1,1))
    kit.cushion(kit.Put(m,319,400,387,-82),CLOTH,34)
    kit.cushion(kit.Put(m,442,399,387,-92),FABRIC,36)
    kit.plant(kit.Put(m,532,389,328),71,seed=30,n=12)
    kit.lamp(kit.Put(m,225,393,328),158,CLOTH,"Gloss:brass",19,False)
    kit.rug(kit.Put(m,371,284,326,90),278,124,WEAVE,MAT,"Flat:shell",3)
    kit.pile(kit.Put(m,317,273,330),3,9,28)
    kit.papers(kit.Put(m,367,292,330.1,-16),2)
    rear = kit.Side(m,(442,40,696,56),"B")
    kit.picture(rear,127,506,114,63,3,WOOD)


def family(room):
    at=room.at
    front=wing_wall(room.m,450,1360,3)
    side=wing_wall(room.m,450,1360,0)
    # Deep seating faces the television, leaving a continuous route along the open gallery.
    place_prop(at(904,-13,4,-90),"Sofa",(1.06,1.14,1))
    place_prop(at(1120,-182,4,180),"Sofa",(.97,.82,1))
    for x,y,yaw,mat in ((826,-7,-82,FABRIC),(962,-5,-95,CLOTH),(1124,-134,173,WEAVE)):
        kit.cushion(at(x,y,63,yaw),mat,36)
    kit.rug(at(937,-185,2,90),338,235,WEAVE,FABRIC,"Flat:shell",5)
    place_prop(at(933,-163,6,90),"Table",(1,1.12,.57))
    q=at(933,-163,49.32)
    kit.pile(q.to(41,0),4,24,29)
    kit.papers(q.to(-18,1,.1,17),3)
    kit.mug(q.to(32,-19),"Gloss:chalk")
    kit.bottle(q.to(-51,18),"Gloss:pine",26)
    kit.plate(q.to(-50,-13),11,"Gloss:chalk")
    place_prop(at(887,-404,4,90),"Table",(.68,1.4,.65))
    kit.telly(at(887,-408,53.4,90),114)
    kit.pile(at(816,-397,53.4),4,11,26)
    kit.radio(at(962,-397,53.4,90),"Flat:walnut")
    kit.clock(side,side.U(-138),202,17,kit.WOOD)
    kit.plant(at(1240,-380,4),91,seed=22,n=15)
    kit.plant(at(524,-374,4),83,seed=34,n=14)
    kit.lamp(at(1102,-44,4),161,CLOTH,"Gloss:brass",23,False)
    kit.picture(side,side.U(-35),175,89,61,3,WOOD)
    kit.pile(at(1337,-54,94),4,38,26)
    kit.flowers(at(1339,-12,94),"Gloss:chalk",("clay","wine","shell"),18)
    kit.carton(at(1338,-243,199,180),41,27,22,solid=False)
    # A card table in the daylight beside the stairs.
    place_prop(at(1210,132,4,90),"Table",(.85,.89,1))
    kit.chair(at(1116,130,2,5),WOOD,WEAVE)
    kit.chair(at(1308,135,2,177),WOOD,FABRIC)
    kit.picture(side,side.U(149),167,114,70,1,WOOD)
    kit.papers(at(1206,127,80.1,-10),3)
    kit.mug(at(1173,143,80),"Gloss:azul")
    kit.pile(at(1240,126,80),2,17,22)
    kit.plant(at(507,387,4),67,seed=14,n=12)
    kit.rug(at(700,-118,2),372,86,FABRIC,WEAVE,"Flat:shell",5)
    for i,kind in enumerate((1,3)):
        kit.picture(wing_wall(room.m,450,1360,2),496+i*94,168,72,56,kind,WOOD)


def main_bedroom(room):
    at=room.at
    left = wing_wall(room.m,-430,1360,2)
    back = wing_wall(room.m,-430,1360,1)
    # A double bed with separate pillows. Keep the original blue folded cover and weave.
    place_prop(at(-325,-189,328),"Bed",(1,1.62,1))
    kit.cushion(at(-394,-211,371,9),CLOTH,39)
    kit.cushion(at(-392,-162,371,-7),WEAVE,37)
    kit.rug(at(-89,-184,326),285,192,MAT,FABRIC,"Flat:shell",4)
    kit.picture(left,left.U(-190),495,128,73,3,WOOD)
    kit.lamp(at(-411,-330,380),38,CLOTH,"Gloss:clay",12)
    kit.pile(at(-407,-309,380),3,27,15)
    kit.basket(at(-394,-56,326),24,43,WEAVE)
    kit.shoes(at(-271,-63,326,-62),kit.WOOD)
    kit.plant(at(74,-362,328),86,seed=7,n=14)
    kit.carton(at(-390,209,538),58,41,33,solid=False)
    kit.carton(at(-391,58,328,-2),52,42,37)
    kit.carton(at(-392,59,365,6),44,34,26,solid=False)
    kit.papers(at(-181,-117,330.1,15),2)
    # Dressing mirror on the solid wall opposite the bed.
    inner=kit.Side(room.m,(144,-450,160,50),"L")
    kit.picture(inner,227,471,71,157,4,WOOD)
    kit.hangers(inner,87,511,113,["coat:ink","bag:leather","coat:moss"])
    place_prop(at(-76,396,328,-90),"Table",(.78,1.15,1))
    kit.chair(at(-51,343,326,88),WOOD,FABRIC)
    kit.radio(at(-121,401,404,-90),"Flat:walnut")
    kit.pile(at(-13,395,404),3,24,28)
    kit.papers(at(-72,398,404.1,12),2)
    kit.mug(at(-42,381,404),"Gloss:chalk")
    kit.picture(back,back.U(-77),493,103,63,1,WOOD)
    kit.rug(at(-123,204,326),160,184,WEAVE,MAT,"Flat:shell",3)
    kit.lamp(at(74,377,328),160,WEAVE,"Gloss:brass",22,False)
    kit.plant(at(-356,373,328),68,seed=8)


def youth_room(room):
    at=room.at
    # The gap to the middle window is also the access to the dresser.
    for i,x in enumerate((273,753)):
        place_prop(at(x,-262,328,90),"Bed")
        kit.rug(at(x,-94,326,90),119,79,WEAVE if i else FABRIC,MAT,"Flat:shell")
        kit.shoes(at(x,-96,330,95),kit.WOOD if i else kit.DARK)
        kit.pile(at(x,-229,371.7,14),2,42+i,18)
    place_prop(at(492,-393,328,90),"Table",(.78,1,1))
    kit.chair(at(490,-327,326,-92),WOOD,WEAVE)
    kit.books(at(551,-404,404,90),42,11)
    kit.papers(at(501,-380,404.1,9),2)
    kit.lamp(at(445,-402,404),42,FABRIC,"Gloss:brass",14,False)
    kit.pile(at(585,11,418),4,63,25)
    kit.radio(at(548,11,418,-90),"Flat:navy")
    kit.hangers(kit.Side(room.m,(862,-450,878,40),"L"),124,502,84,["coat:navy","bag:leather"])
    kit.picture(kit.Side(room.m,(144,-450,160,40),"R"),197,489,92,58,3,WOOD)
    kit.papers(at(513,-165,328.1,-7),3)
    kit.basket(at(202,-53,326),17,32,FABRIC)


def office(room):
    at=room.at
    # The desk faces a window. Keep the safe front and the entire doorway unobstructed.
    place_prop(at(1115,-389,328,90),"Table",(1,1.41,1))
    kit.chair(at(1117,-316,326,-86),WOOD,WEAVE)
    kit.monitor(at(1118,-407,404,90))
    kit.pile(at(1183,-397,404),5,27,32)
    kit.papers(at(1046,-375,404.1,4),3)
    kit.mug(at(1173,-368,404),"Gloss:chalk")
    kit.lamp(at(1042,-410,404),46,CLOTH,"Gloss:brass",15,False)
    wall=wing_wall(room.m,-430,1360,0)
    kit.clock(wall,wall.U(-253),501,20,kit.WOOD)
    kit.pile(at(1338,-129,366),3,3,26)
    kit.carton(at(1330,-193,328,180),48,41,38)
    kit.carton(at(1330,-193,366,175),39,33,25,solid=False)
    kit.plant(at(1306,-393,328),62,seed=81)
    kit.rug(at(1114,-163,326),180,228,WEAVE,MAT,"Flat:shell",3)
    kit.papers(at(1200,-138,330.1,-53),2)
    west = wing_wall(room.m,878,1360,2)
    for i,z in enumerate((432,476,520)):
        q = kit.ledge(west,west.U(-201),z,194,WOOD,27)
        kit.books(q.to(-2,-91),56,12+i)
        kit.pile(q.to(-13,-12),3,13+i,24)
        kit.books(q.to(-1,15),51,22+i)
        kit.jar(q.to(-16,79),"Gloss:shell",17,6)
    kit.carton(at(917,-254,328),58,45,40)
    kit.carton(at(917,-253,368,6),49,41,34,solid=False)
    kit.basket(at(920,-115,326),18,38,CLOTH)


def generate(level):
    m = kit.Mesh(level)
    m.faces = Faces()
    room = kit.Room(m,900,940,308,3,136)
    for part in (enclosure,kitchen,sitting,bedroom):
        part(room)
    floor(m,450,1360)
    wing_trim(m)
    stairs(m)
    gallery(m)
    for part in (family,main_bedroom,youth_room,office):
        part(room)
    return m


def build(name="Interior"):
    assert name == "Interior"
    return [generate(i).faces for i in range(3)]


def solids(name="Interior"):
    assert name == "Interior"
    return generate(0).boxes


REGIONS["HouseFurniture"]["boards"] = REGIONS["HouseFurniture"]["board"]
if __name__ == "__main__":
    for i, faces in enumerate(build()):
        for key in faces:
            assert slot(key) in MATERIALS
            assert len(list(corners(faces,key))) == len(faces[key]) // 6
        print("LOD",i,"triangles",sum(map(len,faces.values()))//18, "slots",sorted(set(map(slot,faces))))
    print("Collision boxes",solids())
