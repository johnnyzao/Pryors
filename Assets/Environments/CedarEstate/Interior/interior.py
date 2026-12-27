"""Cedar Estate interior generated in UE local centimetres. Furniture with stock stays separate."""
import json
import math
import random
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "Pryors.uproject").is_file())
ENV = ROOT / "Assets/Environments"
sys.path[:0] = [str(ENV / "TownInteriors"), str(ROOT / "Tools")]
import rooms as kit
from clay import PALETTE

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




# Model, X, Y, floor, yaw. The interactive actors are separate in TestZone.
CACHE = (
    (5,-480,-316,4,0), (0,470,-310,4,180),                  # entrance
    (14,-1748,-924,4,0), (14,-1748,-870,4,0), (21,-1728,-672,4,0),   # garage
    (0,-1109,-754,4,0), (3,-546,-881,4,180),                 # dining room
    (0,1108,-911,4,180), (5,1118,-694,4,180),                # sitting room
    (5,1182,-696,4,0), (5,1182,-804,4,0), (0,1748,-908,4,180), # study
    (21,-1216,747,4,180), (21,-1216,904,4,180),              # wine store
    (4,-562,242,4,180), (3,-545,356,4,180), (3,-545,782,4,180), # kitchen
    (0,1109,784,4,180), (5,1118,913,4,180),                   # music room
    (15,1200,673,4,0), (15,1200,732,4,0), (7,1187,801,4,0),    # records
    (1,-1185,-749,364,180), (1,-1185,-501,364,180), (2,-1740,-921,364,0),
    (0,-1748,-245,364,0),                                     # guest suite
    (1,-1114,-570,364,0), (5,-543,-262,364,180), (2,-557,-886,364,180), # twins
    (2,560,-870,364,0), (2,560,-734,364,0), (0,1109,-683,364,180),
    (7,1115,-798,364,180),                                    # dressing room
    (1,1186,-820,364,0), (1,1186,-555,364,0), (0,1749,-292,364,180), # main bedroom
    (2,-1199,254,364,180), (1,-1185,759,364,180), (0,-1748,918,364,0), # back bedroom
    (3,-545,277,364,180),                                     # linen cupboard
    (5,1118,822,364,180), (0,1108,943,364,180),                # reading room
    (8,1734,284,364,180), (15,1200,731,364,0), (15,1200,791,364,0),
    (5,1182,915,364,0),                                       # director's office
)

# Pools under actual fittings, measured from the town origin. Reach cm and candelas.
LAMPS = (
    (0,-849,251,515,48),(0,-297,355,682,82),(0,431,578,640,73),
    (-1460,-617,271,582,58),(-823,-605,241,564,53),
    (819,-603,255,577,54),(1460,-611,262,581,56),
    (-1468,600,263,591,48),(-836,637,260,598,61),
    (837,604,256,579,52),(1465,595,261,570,51),
    (-1150,0,270,515,44),(1150,0,270,515,44),(0,905,268,418,34),
    (-1460,-581,621,588,50),(-808,-598,618,591,56),
    (819,-572,625,585,46),(1460,-609,614,568,53),
    (-1464,583,625,590,53),(-813,610,625,584,58),
    (816,593,615,571,49),(1460,582,619,580,59),
    (-1150,0,631,514,43),(1150,0,631,514,43),
    (-375,-312,628,487,47),(375,-312,628,487,47),
    (-375,523,627,470,40),(375,523,627,470,40),(0,922,629,412,41),
)



P = kit.Put
STONE, WALL = "Stone:granite", "Plaster:cloud"
DARK, BRASS = kit.DARK, "Gloss:brass"
REGIONS["HouseFurniture"]["boards"] = REGIONS["HouseFurniture"]["board"]
REGIONS["HouseFurniture"]["staves"] = REGIONS["HouseFurniture"]["board"]
SLAB = ((-1780,-1030,1780,-710), (-1780,780,1780,1030),
        (-1780,-710,-240,780), (240,-710,1780,780))


def board(m,a,b,c,d,z,rng):
    # Crop the original plank texture at physical scale with a different end cut per row.
    u = rng.uniform(.03,.72)
    v = rng.uniform(.02,.12)
    if rng.randrange(2):
        v = 1-v
    span = min((c-a)/230,.83)*(1 if v<.5 else -1)
    map_face(m,"HouseFurniture:boards",[(a,b,z),(c,b,z),(c,d,z),(a,d,z)],
             [(u,v),(u,v+span),(u+.22,v+span),(u+.22,v)])


def surface(m,a,b,c,d,z,stone=False):
    rng = random.Random(a*7+b*29+z)
    if stone:
        m.poly(STONE,(a,b,z),(c,b,z),(c,d,z),(a,d,z))
        if not m.level:
            for x in range(a+65,c-1,65):
                m.poly("Flat:hill",(x,b,z+.1),(x+.5,b,z+.1),(x+.5,d,z+.1),(x,d,z+.1))
            for y in range(b+65,d-1,65):
                m.poly("Flat:hill",(a,y,z+.1),(c,y,z+.1),(c,y+.5,z+.1),(a,y+.5,z+.1))
        return
    m.poly(DARK,(a,b,z-.2),(c,b,z-.2),(c,d,z-.2),(a,d,z-.2))
    inc=(18,25,40)[m.level]
    for y in range(b,d,inc):
        x=a-rng.randrange(140)
        while x<c:
            end=x+rng.randint(146,191)
            lo,hi=max(a,x),min(c,end)
            if hi-lo>1 and d-y>1:
                board(m,lo+.14,y+.14,hi-.14,min(d,y+inc)-.14,z,rng)
            x=end


def slab(m):
    m.solid(-1780,-1030,0,1780,1030,4)
    for a,b,c,d in SLAB:
        m.solid(a,b,340,c,d,364)
        m.box(WALL,a,b,340,c,d,363.5,True)
        surface(m,a,b,c,d,364)
    # Back-of-house stone gives way to boards at the kitchen thresholds.
    surface(m,-1780,-1030,-1150,1030,4,True)
    surface(m,-1150,-1030,-510,140,4)
    surface(m,-1150,140,-510,1030,4,True)
    surface(m,-510,-1030,510,1030,4,True)
    surface(m,510,-1030,1780,1030,4)
    m.poly(WALL,(-1780,1030,700),(1780,1030,700),(1780,-1030,700),(-1780,-1030,700))
    m.solid(-1780,-1030,700,1780,1030,708)
    for s in (-1,1):
        for edge in (188,198,480):
            x=s*edge
            m.box(LEDGE,x-1,-1029,4.1,x+1,1029,4.3)
    # Timbers change cadence between the grand stairwell and the service bays.
    for y in (-942,-694,-415,-122,179,453,739,985):
        m.box("HouseSoft:beam",-501,y-11,673,501,y+11,700,True)
        for x in (-475,475):
            m.box(WOOD,x-24,y-14,648,x+24,y+14,674,True,1.2)
            m.box(LEDGE,x-22,y-12,642,x+22,y+12,649,True)
    for x in (-1600,-1350,-986,-683,681,986,1347,1614):
        for y in (-1030,150):
            m.box("HouseSoft:beam",x-7,y,684,x+7,y+880,700,True)
    for z in (4,364):
        for x in (-1779,1779):
            m.box(LEDGE,x-1,-1030,z,x+1,1030,z+12)
        for y in (-1029,1029):
            for a,b in (((-1780,-72),(72,1780)) if y<0 else ((-1780,1780),)):
                if y<0 and z==4:
                    a=max(a,-1220)
                m.box(LEDGE,a,y-1,z,b,y+1,z+12)


def partition(m,z,axis,offset,begin,end,holes):
    # Wall and skirting are split around each room opening. A header is a real overhead blocker.
    def bounds(a,b,lo,hi,w=10):
        if axis=="x":
            return offset-w,a,z+lo,offset+w,b,z+hi
        return a,offset-w,z+lo,b,offset+w,z+hi
    start=begin
    for a,b in list(holes)+[(end,end)]:
        if a>start:
            q=bounds(start,a,0,336)
            m.box(WALL,*q)
            m.solid(*q)
            m.box(LEDGE,*bounds(start,a,0,11,11.8))
            m.box("Flat:shell",*bounds(start,a,321,336,13),True)
            if axis=="x" and abs(offset)==510 and a-start>55:
                m.box(WOOD,*bounds(start,a,86,92,12),True)
                if m.level<2:
                    for k in range(int(start+12),int(a-15),45):
                        m.box("HouseSoft:beam",*bounds(k,k+5,11,86,11.3))
        if a<b:
            head=270
            q=bounds(a,b,head,336)
            m.box(WALL,*q,True)
            m.solid(*q)
            m.box("Flat:shell",*bounds(a,b,321,336,13),True)
            for p in (a-9,b-.9):
                m.box(WOOD,*bounds(p,p+9.9,0,head,13))
                m.box(LEDGE,*bounds(p-.3,p+10.2,0,23,14))
            m.box(LEDGE,*bounds(a-12,b+12,head-.1,head+10,14),True)
            m.box(WOOD,*bounds(a-16,b+16,head+10,head+14,16),True)
        start=b


def walls(m):
    for z in (4,364):
        for s in (-1,1):
            main=[(-130,130)]
            if z==4:
                main=[(-696,-444),(-130,130),(444,696)]
            partition(m,z,"x",510*s,-1030,1030,main)
            for b in (-1,1):
                begin,end=sorted((520*s,1780*s))
                holes=sorted(tuple(sorted((s*(x-125),s*(x+125)))) for x in (830,1460))
                partition(m,z,"y",140*b,begin,end,holes)
            if s==-1:
                partition(m,z,"x",-1150,-1030,-150,[(-556,-306)] if z==4 else [])
                partition(m,z,"x",-1150,150,1030,[(310,560)] if z==4 else [])
            elif z==4:
                # The two ground floor reception rooms share deep 4.5 m openings.
                partition(m,z,"x",1150,-1030,-150,[(-610,-180)])
                partition(m,z,"x",1150,150,1030,[(178,608)])
            else:
                partition(m,z,"x",1150,-1030,-150,[(-468,-208)])
                partition(m,z,"x",1150,150,1030,[(315,575)])


def rail(m,x,y,x1,y1):
    length=math.hypot(x1-x,y1-y)
    p=P(m,x,y,364,math.degrees(math.atan2(y1-y,x1-x)))
    p.box(WOOD,0,-4,97,length,4,104,True)
    p.box(LEDGE,0,-3,8,length,3,14,True)
    p.box(DARK,0,-2,75,length,2,78,True)
    p.solid(0,-4,0,length,4,104)
    n=math.ceil(length/(18,36,64)[m.level])
    for i in range(n+1):
        t=i*length/n
        if not i or i==n or not i%9:
            p.box(WOOD,t-5,-5,0,t+5,5,109)
            p.box(BRASS,t-6,-6,106,t+6,6,111)
        else:
            p.box(DARK,t-1.6,-1.6,13,t+1.6,1.6,98)
            if not m.level and not i%2:
                p.box(BRASS,t-2.6,-2.6,59,t+2.6,2.6,64)
    p.box("HouseSoft:beam",0,-6,-26,length,6,1,True)


def stairs(m):
    for i in range(20):
        y=100+34*i
        z=22+18*i
        m.solid(-170,y,4,170,y+34,z)
        m.box(WALL,-170,y,4,170,y+34,z-5)
        for x in (-170,0):
            m.box(WOOD,x,y,z-5,x+170,y+34,z,True)
        m.box("HouseFurniture:bevel",-170,y-1.6,z-3,170,y,z,True)
        if m.level<2:
            # The runner folds over each nosing and covers the tread as well as the riser.
            m.box("Flat:petrol",-81,y-.4,z-17,81,y,z-5)
            m.box("Flat:petrol",-81,y-2.4,z-5,81,y-1.6,z+1)
            m.box("Flat:petrol",-81,y-1.6,z,81,y+34,z+1)
        if not m.level:
            m.box("Flat:linen",-76,y-.6,z-12,76,y-.4,z-11)
            for s in (-1,1):
                m.box("Flat:linen",s*75-1,y-2.4,z+1,s*75+1,y+33.6,z+1.2)
        for s in (-1,1):
            x=s*162
            m.solid(x-3,y,z,x+3,y+34,z+97)
            m.box(DARK,x-2,y+2,z,x+2,y+6,z+96)
            if m.level<2:
                m.box(DARK,x-1.5,y+18,z,x+1.5,y+21,z+103)
                m.box(BRASS,x-3.5,y+1,z+72,x+3.5,y+7,z+77)
    for s in (-1,1):
        x=162*s
        p=P(m,0,0)
        for mat,z,r in ((WOOD,116,4),(DARK,86,1.5),(DARK,45,1.3)):
            p.rod(mat,(x,100,z),(x,780,z+360),r)
        for y,z in ((100,4),(780,364)):
            m.box(WOOD,x-9,y-9,z,x+9,y+9,z+117,True,1.2)
            m.box(LEDGE,x-11,y-11,z+108,x+11,y+11,z+115,True)
            p.cyl(BRASS,x,y,z+117,z+124,8,6)
            m.solid(x-9,y-9,z,x+9,y+9,z+124)
        rail(m,242*s,-710,242*s,780)
        rail(m,162*s,782,242*s,782)
    rail(m,-242,-712,242,-712)


def shell_trim(m):
    frame=kit.Room(m,3602,2102,336,3,136)
    for z in (4,364):
        for j,s in enumerate(frame.s):
            xs=(-1590,-1330,-960,-700,-285,285,700,960,1330,1590) if j==3 else (
                (-1590,-1330,-830,-285,285,830,1330,1590) if j==1 else (-745,-455,455,745))
            for x in xs:
                if z==4 and (j==2 or j in (1,3) and x<-1150):
                    continue
                if j==1 and abs(x)==285 and z==4:
                    continue
                u=s.U(x)
                w=105 if abs(x) in (285,830) else 82
                bottom=z+22 if abs(x)<500 and j in (1,3) else z+98
                if z==4 and j==1 and x==-830:
                    bottom=z+122
                mat=WEAVE if (j==3 and abs(x)<500 or z==364 and x>0) else CLOTH
                s.block(BRASS,u-w,z+277,u+w,z+279,11,14)
                for k in (-1,1):
                    edge=u+k*(w-4)
                    s.block(DARK,edge-1,z+275,edge+1,z+281,0,13)
                    kit.curtain(s,edge,bottom,z+277,32,mat,-k)


def lights(m):
    for x,y,z,reach,cd in LAMPS:
        high=700 if z>300 else 340
        p=P(m,x,y,high)
        if x==0 and y==-297:
            # One suspended iron ring under the central timber roof.
            drop=high-z-41
            p.cyl(BRASS,0,0,-6,0,12,bottom=True)
            p.rod(DARK,(0,0,-4),(0,0,-drop+93),1.3)
            for i in range(12):
                a=math.radians(i*30)
                b=math.radians((i+1)*30)
                u,v=64*math.cos(a),64*math.sin(a)
                p.rod(DARK,(u,v,-drop),(64*math.cos(b),64*math.sin(b),-drop),3)
                if not i%3:
                    p.rod(BRASS,(0,0,-drop+93),(u,v,-drop),1.1)
                if not i%2:
                    p.cyl(BRASS,u,v,-drop,-drop+10,5.5,4.5)
                    kit.ball(p.to(u,v,-drop+16),"Glow:warm",7,8)
        elif z<300 and x<-1150:
            kit.pendant(p,high-z-25,58,DARK,2)
        else:
            kit.pendant(p,high-z-30,24,WEAVE if x<0 else CLOTH)



def picture(m,wall,offset,along,z,w,h,kind=1):
    # Existing town framed landscapes. Offset is on the physical mounting plane.
    vertical=wall in ("L","R")
    x,y=(offset,along) if vertical else (along,offset)
    side=kit.Side(m,(x-100*(not vertical),y-100*vertical,x+100*(not vertical),y+100*vertical),wall)
    kit.picture(side,100,z,w,h,kind,WOOD)


def plant(m,x,y,z,seed,size=93):
    p=P(m,x,y,z)
    kit.plant(p,size,"Flat:terracotta","Flat:leaf",seed,14)
    if size>80:
        p.solid(-17,-17,0,17,17,size*.51)


def rug(m,x,y,z,w,d,mat=WEAVE):
    kit.rug(P(m,x,y,z-2),d,w,mat,MAT,"Flat:shell",5)


def desk(m,x,y,z,yaw,monitor=False):
    p=P(m,x,y,z,yaw)
    place_prop(p,"Table")
    q=p.to(0,0,76)
    kit.lamp(q.to(-14,50),43,CLOTH,BRASS,14,False)
    kit.pile(q.to(-8,-47),4,x,25)
    kit.mug(q.to(19,34),"Gloss:sage")
    kit.papers(q.to(19,4,.2,12),2)
    if monitor:
        kit.monitor(q.to(-18,1))
    else:
        kit.books(q.to(-14,-16),42,x+2)
    kit.chair(p.to(84,4,-2,173),WOOD,WEAVE)
    kit.papers(p.to(135,18,.2,31),2)


def sofa(m,x,y,z,yaw,fabric=FABRIC):
    p=P(m,x,y,z,yaw)
    place_prop(p,"Sofa")
    for d,mat in ((-55,fabric),(59,CLOTH)):
        kit.cushion(p.to(3,d,59,d/7),mat,36)


def tea(m,x,y,z,yaw):
    p=P(m,x,y,z,yaw)
    place_prop(p,"Table",(1,1,.56))
    q=p.to(0,0,42.56)
    kit.pile(q.to(6,-41),3,x,23)
    kit.papers(q.to(-8,8,.2,7),2)
    kit.mug(q.to(9,43),"Gloss:chalk")
    kit.bottle(q.to(-13,51),"Gloss:pine",29)


def library(p,w=218):
    # Open shelves of papers, not an interactive cupboard. Leave empty sections between bindings.
    p.box(WOOD,-17,-w/2,0,-13,w/2,226)
    for y in (-w/2,0,w/2):
        p.box(WOOD,-16,y-2,0,19,y+2,226)
    p.solid(-17,-w/2,0,19,w/2,226)
    for i in range(7):
        z=6+i*36
        p.box(WOOD,-14,-w/2-3,z-3,20,w/2+3,z,True)
        if i>=6 or not p.mid:
            continue
        for sign in (-1,1):
            q=p.to(10,-w/2+6 if sign<0 else 6,z)
            if (i+sign)%3:
                kit.books(q,68,i*2+sign+22,26,19)
                if p.near:
                    kit.pile(q.to(-8,82),3,i,17)
            else:
                kit.pile(q.to(-8,25),4,i+17,30)
                kit.pile(q.to(-8,72),2,i+1,34)


def entry(m):
    # An unbroken walk from the front door to the stair. Side benches, lamp stands and coats.
    for sign in (-1,1):
        site=P(m,sign*452,-853,4,0 if sign<0 else 180)
        place_prop(site,"Table")
        kit.lamp(site.to(0,-38,76),66,CLOTH,BRASS,20)
        kit.flowers(site.to(0,21,76),"Gloss:chalk",("wine","clay","shell"),44)
        kit.papers(site.to(13,50,76.1),2)
        plant(m,sign*414,780,4,43+sign,144)
        picture(m,"R" if sign<0 else "L",500*sign,-850,168,112,86,1)
        picture(m,"R" if sign<0 else "L",500*sign,302,181,119,150,3 if sign<0 else 0)
        picture(m,"R" if sign<0 else "L",500*sign,-370,549,186,88,1 if sign<0 else 0)
        picture(m,"R" if sign<0 else "L",500*sign,406,552,162,94,0 if sign<0 else 3)
        for y in (-707,707):
            x=sign*249
            p=P(m,x,y,4)
            p.box(STONE,-22,-22,0,22,22,26,c=1.5)
            p.box(WOOD,-16,-16,26,16,16,303,c=1.3)
            p.box(BRASS,-18,-18,28,18,18,33)
            p.box(WOOD,-22,-22,302,22,22,326)
            p.box(LEDGE,-25,-25,326,25,25,336)
            p.solid(-20,-20,0,20,20,335)
    picture(m,"F",1030,0,537,227,132,0)
    kit.mat(P(m,0,-931,2,90),WEAVE,148,80)
    kit.shoes(P(m,157,-975,2,-40),kit.WOOD)
    rug(m,0,-367,4,234,617,FABRIC)
    kit.basket(P(m,-436,-219,2),22,48,CLOTH)
    kit.pile(P(m,469,-295,94),4,16,30)
    kit.radio(P(m,464,-328,94,180),"Flat:sage")
    plant(m,-472,-319,199,24,44)
    kit.carton(P(m,-460,835,4),58,54,38)
    kit.carton(P(m,-460,836,42,8),48,43,33,solid=False)
    kit.papers(P(m,-335,232,4.2,-17),3)
    sofa(m,449,312,4,180)
    sofa(m,-444,313,4,0)
    # Beneath the return landing an old sideboard and tea set occupy the back of the stair.
    for x in (-310,310):
        kit.lamp(P(m,x,894,4),159,CLOTH,BRASS,24,False)
    place_prop(P(m,0,984,4,-90),"Table")
    kit.flowers(P(m,0,987,80),"Gloss:pine",("linen","clay","mustard"),42)
    kit.pile(P(m,49,974,80),2,18)
    kit.bottle(P(m,-43,990,80))
    for sign in (-1,1):
        plant(m,sign*439,-925,364,71+sign,93)
        picture(m,"R" if sign<0 else "L",500*sign,887,533,113,143,4)
    rug(m,0,-861,364,554,142,WEAVE)
    kit.papers(P(m,-115,-879,366.3,25),2)
    for sign in (-1,1):
        for z in (4,364):
            s=kit.Side(m,(sign*1780,-130,sign*1780,130),"L" if sign>0 else "R")
            kit.picture(s,130,z+165,138,88,1 if sign<0 else 3,WOOD)
            rug(m,sign*1130,0,z,864,129,FABRIC if z>10 else WEAVE)


def cask(p):
    # Curved staves on a double chock. One atlas crop per stave runs from head to head.
    m=p.m
    n=(20,12,8)[m.level]
    ring=[(math.cos(i*math.tau/n),math.sin(i*math.tau/n)) for i in range(n)]
    def point(x,r,i):
        u,v=ring[i%n]
        return p.p(x,r*u,62+r*v)
    def stave(x0,x1,r0,r1,steel=False):
        for i in range(n):
            corners=[point(x0,r0,i),point(x0,r0,i+1),point(x1,r1,i+1),point(x1,r1,i)]
            if steel:
                m.poly("Gloss:ink",*corners)
                continue
            u=(.09*i)% .78
            v0=.15+x0/210+.31
            v1=.15+x1/210+.31
            map_face(m,"HouseFurniture:staves",corners,[(u,v0),(u+.15,v0),(u+.15,v1),(u,v1)])
    knots=[(-58,38),(-32,43),(0,45),(32,43),(58,38)]
    for (x,a),(y,b) in zip(knots,knots[1:]):
        stave(x,y,a,b)
    for sign in (-1,1):
        for a,b,r,s in ((-56,-51,39.4,40.4),(-34,-30,43.6,44.1),(-16,-12,44.9,45.1)):
            if sign<0:
                a,b,r,s=-b,-a,s,r
            stave(a,b,r,s,True)
        m.poly(WOOD,*[point(58*sign,38,i) for i in range(n)][::sign])
        p.box(WOOD,sign*36-7,-39,0,sign*36+7,39,23)
        p.box(LEDGE,sign*36-7,-39,23,sign*36+7,-25,35)
        p.box(LEDGE,sign*36-7,25,23,sign*36+7,39,35)
    if p.mid:
        p.box(BRASS,58,-3,42,64,3,49,True)
        p.cyl(BRASS,63,0,37,48,2,n=7,bottom=True)
        p.box(DARK,61,-6,49,64,6,51)
        p.cyl(kit.OAK,3,0,106,109,4,n=8)
    p.solid(-58,-43,0,58,43,106)


def cellar(m):
    for i in range(6):
        cask(P(m,-1704,282+120*i,4))
    # Wine crates and spare bottles below the family ledgers.
    rack=P(m,-1476,1007,4,-90)
    for y in (-106,106,0):
        rack.box(WOOD,-19,y-2,0,20,y+2,236)
    rack.solid(-20,-108,0,20,108,236)
    for i in range(6):
        h=10+i*44
        rack.box(WOOD,-20,-108,h-4,21,108,h,True)
        if i<5 and rack.mid:
            for j in range(17):
                if j in (8,9) or (i+j*3)%11==1:
                    continue
                q=rack.to(9 if j%3 else 3,-96+j*12,h)
                q.cyl("Gloss:pine" if j%3 else "Gloss:wine",0,0,0,22,4.4,n=7)
                q.cyl("Gloss:pine",0,0,22,27,4.4,1.8,n=7)
                q.cyl("Gloss:pine",0,0,27,34,1.8,n=7)
                q.cyl("Flat:paper" if i%2 else "Flat:oat",0,0,6,16,4.5,n=7)
                if q.near:
                    q.cyl("Flat:wine",0,0,31,34.8,1.96,n=7)
    for y in (330,573,816):
        m.box("HouseSoft:beam",-1780,y-7,313,-1160,y+7,340,True)
    p=P(m,-1227,223,4,180)
    kit.pallet(p,103,84)
    kit.sacks(p,CLOTH)
    p.solid(-42,-51,0,42,51,60)
    kit.papers(P(m,-1377,784,4.2,32),3)
    kit.carton(P(m,-1240,594,4),57,43,39)


def garage(m):
    bench=P(m,-1205,-806,4,180)
    place_prop(bench,"Table",(1,1.48,1))
    kit.tools(kit.Side(m,(-1160,-957,-1160,-655),"L"),151,98,165,103)
    kit.radio(bench.to(4,-63,76),"Flat:wine")
    kit.papers(bench.to(1,-19,76.1,-13),3)
    for i in range(4):
        kit.jar(bench.to(-12,33+i*14,76),"Gloss:steel",17,6)
    for y in (-249,-330):
        p=P(m,-1708,y,4)
        for i in range(3):
            kit.tyre(p.to(0,0,21*i),35,20)
        p.solid(-34,-34,0,34,34,63)
    kit.drum(P(m,-1232,-237,4),"Flat:sage")
    kit.carton(P(m,-1697,-479,4),64,64,45)
    kit.carton(P(m,-1694,-480,49,6),54,55,27,solid=False)
    kit.papers(P(m,-1390,-673,4.2,28),3)
    for x in (-1694,-1226):
        m.box(DARK,x-4,-1030,286,x+4,-588,291,True)
        m.box("Gloss:steel",x-1.6,-631,292,x+1.6,-626,340)
        m.box(DARK,x-4,-1028,4,x+4,-1020,287)
    for x in (-1550,-1370):
        m.box("Flat:hill",x-3,-1029,4.1,x+3,-710,4.3)



def dining(m):
    # Two leaves of the extended table, a half-cleared supper and the second place left unused.
    for y in (-690,-555):
        place_prop(P(m,-830,y,4),"Table")
    q=P(m,-830,-622,80)
    q.box(CLOTH,-18,-137,.1,18,137,.7)
    for x in (-15,13):
        q.box("Flat:wine",x,-137,.7,x+2,137,.9)
    kit.flowers(q.to(2,-16,1),"Gloss:azul",("linen","shell","wine"),31)
    kit.bottle(q.to(1,63,1))
    kit.fruit(q.to(0,104,1))
    kit.plate(q.to(-1,-93,1),16)
    for i in range(6):
        sign=(-1,1)[i%2]
        y=-716+(i//2)*94
        kit.chair(P(m,-830+sign*(76+8*(i%3)),y,2,180*(sign>0)+i*3-6),WOOD,FABRIC if i%2 else WEAVE)
        if i not in (1,4):
            kit.plate(P(m,-830+26*sign,y,80.2),11,"Gloss:chalk","Gloss:azul")
            kit.mug(P(m,-830+21*sign,y-19,80.2),"Gloss:chalk")
            if not m.level:
                q.box("Gloss:steel",17*sign,y+636,1,29*sign if sign>0 else -5,y+638,1.9)
    kit.pile(P(m,-1107,-734,94),3,18)
    kit.jar(P(m,-1111,-775,94),"Gloss:pine",31,8)
    picture(m,"R",-1140,-792,184,157,91,3)
    picture(m,"L",-520,-846,179,128,78,1)
    kit.basket(P(m,-607,-257,2),19,32,CLOTH)
    plant(m,-1073,-957,4,43,122)
    kit.papers(P(m,-658,-742,4.2,-4),2)


def kitchen(m):
    # Window-height sill over the sink. Burner, racks and deep wall cupboards flank the sink.
    top=kit.worktop(kit.Room(m,3602,2102,336,3,136).s[1],950,546,96,63,WOOD,STONE,True,True)
    for i in range(4):
        kit.jar(top.to(12,-34+i*18),("Gloss:chalk","Gloss:clay")[i%2],16+i*2,6)
    kit.plate(top.to(36,-32))
    kit.mug(top.to(43,27))
    kit.bottle(top.to(17,-216))
    kit.pot(top.to(25,232),"Gloss:steel",15,19)
    for x in (-1055,-610):
        s=kit.Side(m,(x-70,1030,x+70,1030),"F")
        kit.tiles(s,5,96,135,169,16)
        kit.cupboard(s,70,168,122,75,35,WOOD)
    west=kit.Side(m,(-1140,597,-1140,977),"R")
    kit.tiles(west,0,96,349,173,16)
    kit.hangers(west,174,187,269,["pan","cloth:wine","ladle","pan","cloth:navy","pan"])
    p=P(m,-1096,775,4)
    place_prop(p,"Table",(1,2.1,1.19))
    kit.kettle(p.to(13,79,90.44))
    kit.fruit(p.to(14,-18,90.44))
    kit.basket(p.to(0,-95,88.44),19,27,CLOTH)
    table=P(m,-816,625,4)
    place_prop(table,"Table")
    kit.chair(table.to(3,-100,-2,89),WOOD,FABRIC)
    kit.chair(table.to(79,20,-2,170),WOOD,WEAVE)
    kit.plate(table.to(-8,23,76))
    kit.mug(table.to(19,31,76),"Gloss:chalk")
    kit.bottle(table.to(23,-42,76),"Gloss:pine")
    kit.papers(table.to(5,-16,76.1,13),2)
    kit.jar(P(m,-566,246,189),"Gloss:chalk",24,9)
    kit.papers(P(m,-898,343,4.2,21),2)


def reception(m):
    rug(m,813,-643,4,371,412)
    sofa(m,827,-387,4,-90)
    sofa(m,680,-599,4,0)
    tea(m,837,-607,6,0)
    kit.lamp(P(m,623,-918,4),163,CLOTH,BRASS,24,False)
    kit.pile(P(m,1107,-909,94),4,5)
    plant(m,1053,-260,4,4,91)
    kit.carton(P(m,593,-224,4),54,42,38)
    kit.papers(P(m,880,-723,6.1),2)
    # The partners met beside a standing lamp. A low stone fireplace backs onto the garage axis.
    desk(m,1461,-965,4,90,True)
    picture(m,"L",1780,-910,176,132,88,1)
    sofa(m,1468,-282,4,-90,WEAVE)
    tea(m,1481,-452,4,90)
    kit.lamp(P(m,1640,-281,4),151,WEAVE,BRASS,21,False)
    fireplace(P(m,1750,-596,4,180))
    kit.basket(P(m,1709,-384,2),21,31,CLOTH)
    plant(m,1248,-924,4,6)
    # At the back of the house the family keep their records and an upright piano.
    rug(m,836,603,4,403,411,FABRIC)
    sofa(m,776,818,4,-90,WEAVE)
    tea(m,812,638,6,90)
    sofa(m,1017,593,4,180)
    kit.papers(P(m,702,535,6.2),3)
    kit.lamp(P(m,586,777,4),152,CLOTH,BRASS,22,False)
    piano(P(m,557,287,4))
    plant(m,677,944,4,29)
    kit.radio(P(m,1103,783,94,180),"Flat:walnut")
    library(P(m,1758,577,4,180))
    desk(m,1467,933,4,-90)
    kit.carton(P(m,1225,959,4),66,64,42)
    kit.carton(P(m,1228,962,46,-7),55,56,28,solid=False)
    kit.carton(P(m,1270,250,4),59,46,43)
    kit.papers(P(m,1568,489,4.3,17),3)
    kit.pile(P(m,1206,679,134),4,12)
    kit.lamp(P(m,1685,281,4),133,FABRIC,BRASS,22,False)
    plant(m,1705,919,4,34)


def fireplace(p):
    p.box(STONE,-30,-90,0,32,90,146)
    p.box(DARK,31,-58,11,34,58,102)
    p.box(STONE,34,-101,0,77,101,12)
    p.box(WOOD,-30,-100,144,42,100,153,True)
    p.solid(-28,-94,0,74,94,151)
    for s in (-1,1):
        p.box(STONE,32,68*s-10,0,39,68*s+10,143)
    for i in range(4):
        q=p.to(51,0,12+i*7,(-1)**i*8)
        q.box(WOOD,-7,-37,0,7,37,8)
    kit.jar(p.to(12,61,153),"Gloss:pine",32,11)
    kit.jar(p.to(23,39,153),"Gloss:chalk",25,7)
    kit.pile(p.to(10,-53,153),5,7)


def piano(p):
    p.box(WOOD,-31,-74,0,15,74,124)
    p.box(WOOD,-31,-76,124,21,76,129,True)
    p.box(kit.DARK,14,-72,65,39,72,72,True)
    p.box("Flat:paper",15,-66,72,38,66,74)
    p.box(LEDGE,14,-45,79,21,45,82,True)
    p.solid(-31,-75,0,38,75,128)
    for sign in (-1,1):
        p.box(WOOD,20,69*sign-3,0,34,69*sign+3,72)
    if p.mid:
        for i in range(52):
            y=(i-26)*2.53
            if i%7 not in (2,6):
                p.box(DARK,15,y-1,74,29,y+.5,75)
            p.box(DARK,29,y,74,38,y+.3,74.3)
    kit.pile(p.to(0,-49,129),3,8)
    kit.stool(p.to(89,0,-2),52,WEAVE,WOOD)


def bedroom(m,x,y,yaw,wide=True):
    p=P(m,x,y,364,yaw)
    place_prop(p,"Bed",(1,1.58 if wide else 1,1))
    if wide:
        for j in (-26,24):
            kit.cushion(p.to(-67,j,43,j/3),CLOTH if j<0 else WEAVE,39)
    kit.shoes(p.to(61,109 if wide else 75,-2,83),DARK)
    kit.pile(p.to(27,8,43.8,17),2,x,24)
    kit.papers(p.to(118,12,.2,-8),2)


def upper(m):
    bedroom(m,-1267,-625,180)
    picture(m,"L",-1160,-625,546,139,92,3)
    rug(m,-1475,-621,364,203,383,FABRIC)
    desk(m,-1463,-975,364,90)
    plant(m,-1240,-244,364,11)
    kit.lamp(P(m,-1183,-748,416),42,CLOTH,BRASS,14,False)
    kit.pile(P(m,-1186,-505,416),3,1,21)
    kit.carton(P(m,-1741,-923,574),51,71,33,solid=False)
    kit.radio(P(m,-1752,-247,454),"Flat:petrol")
    kit.basket(P(m,-1690,-388,362),22,42,WEAVE)
    # Twin beds and a shared study desk.
    bedroom(m,-1032,-755,0,False)
    bedroom(m,-1032,-382,0,False)
    kit.lamp(P(m,-1111,-570,416),38,WEAVE,BRASS,12,False)
    picture(m,"R",-1140,-750,529,103,71,1)
    picture(m,"R",-1140,-382,528,98,73,3)
    desk(m,-823,-958,364,90)
    kit.carton(P(m,-580,-631,364),57,43,36)
    kit.basket(P(m,-592,-447,362),22,42,CLOTH)
    rug(m,-810,-540,364,192,406,WEAVE)
    # Dressing salon is open to the master suite through a 2.6 m doorway.
    picture(m,"L",1140,-706,544,112,92,4)
    kit.hangers(kit.Side(m,(520,-569,520,-248),"R"),152,530,178,
                ["coat:navy","bag:leather","coat:ink","hat:oakdark"])
    sofa(m,830,-942,364,90)
    kit.shoes(P(m,709,-436,362),kit.WOOD)
    kit.carton(P(m,1094,-907,364),72,61,58)
    kit.carton(P(m,1091,-903,422,-11),64,57,38,solid=False)
    kit.pile(P(m,1109,-675,454),3,20)
    rug(m,825,-560,364,212,341)
    plant(m,611,-241,364,27)
    # Principal room
    bedroom(m,1268,-688,0)
    picture(m,"R",1160,-688,542,131,85,3)
    kit.lamp(P(m,1187,-815,416),42,CLOTH,BRASS,14,False)
    kit.pile(P(m,1187,-555,416),2,3,22)
    kit.flowers(P(m,1751,-298,454),"Gloss:pine",("linen","shell","salmon"),32)
    rug(m,1493,-646,364,209,452,FABRIC)
    place_prop(P(m,1729,-625,364,180),"Table",(1,1,.72))
    kit.telly(P(m,1742,-624,418.72,180),97)
    kit.radio(P(m,1713,-582,418.72,180),"Flat:sage")
    kit.papers(P(m,1534,-353,364.1),3)
    plant(m,1704,-911,364,28,126)
    # Rear bedroom and laundry bathroom.
    bedroom(m,-1267,621,180)
    kit.lamp(P(m,-1185,759,416),41,CLOTH,BRASS,13,False)
    picture(m,"L",-1160,624,554,167,119,1)
    desk(m,-1470,972,364,-90)
    rug(m,-1454,612,364,151,391)
    plant(m,-1688,277,364,19)
    kit.basket(P(m,-1697,498,362),24,43,CLOTH)
    kit.radio(P(m,-1747,911,454),"Flat:navy")
    bath(m)
    sofa(m,759,904,364,-90,WEAVE)
    tea(m,743,715,364,90)
    library(P(m,541,534,364))
    kit.lamp(P(m,884,482,364),162,WEAVE,BRASS,24,False)
    kit.basket(P(m,667,398,362),24,34,FABRIC)
    kit.papers(P(m,876,609,364.2),2)
    plant(m,591,253,364,26)
    picture(m,"L",1140,812,559,97,80,3)


def bath(m):
    m.poly(STONE,(-1140,150,364.3),(-520,150,364.3),(-520,1030,364.3),(-1140,1030,364.3))
    for side,x in (("R",-1140),("L",-520)):
        wall=kit.Side(m,(x,150,x,1030),side)
        kit.tiles(wall,0,364,880,524,24,"Gloss:chalk","Gloss:azul")
    # Porcelain tub with rolled rim, supply taps and overflow.
    p=P(m,-1021,721,364)
    p.box("Gloss:chalk",-53,-111,0,53,111,59,c=9)
    p.box("Gloss:shell",-45,-101,59,45,101,59.7,c=8)
    p.box("Gloss:grey",-38,-91,59.7,38,91,60.1,c=8)
    p.solid(-53,-111,0,53,111,59)
    for y in (-20,20):
        p.rod("Gloss:steel",(-50,y,59),(-50,y,74),2.6)
        p.rod("Gloss:steel",(-50,y,74),(-38,y,74),2.1)
    p.rod("Gloss:steel",(-111,94,87),(-72,94,87),1.7)
    q=P(m,-570,674,364,180)
    q.box(WOOD,-47,-118,6,33,118,84)
    q.box(STONE,-49,-120,84,38,120,90,True)
    q.solid(-48,-120,0,38,120,90)
    for y in (-59,59):
        q.cyl("Gloss:chalk",0,y,90,100,20,26,n=16)
        q.cyl("Gloss:shell",0,y,100,100.3,21,n=16)
        q.rod("Gloss:steel",(-30,y,90),(-30,y,114),1.8)
        q.rod("Gloss:steel",(-30,y,114),(-18,y,113),1.7)
        q.box(DARK,-47,y-41,130,-43,y+41,227)
        q.box("Gloss:steel",-43,y-38,133,-42,y+38,224)
    for i in range(3):
        q.box(CLOTH if i!=1 else WEAVE,0,-15,90+5*i,24,15,95+5*i,c=2)
    kit.jar(q.to(6,102,90),"Gloss:pine",18)
    kit.basket(P(m,-594,922,362),31,56,WEAVE)
    kit.mat(P(m,-824,677,362),WEAVE,142,88)
    kit.stool(P(m,-1042,447,362),46,WEAVE,WOOD)
    # Footed lavatory in the alcove, with a ceramic cistern and wall lever.
    t=P(m,-1089,261,364)
    t.box("Gloss:chalk",-48,-23,10,-29,23,81,c=2)
    t.cyl("Gloss:chalk",0,0,0,39,17,25,n=12)
    t.cyl(CLOTH,0,0,39,43,26,n=12)
    t.solid(-48,-24,0,25,24,80)


def office(m):
    desk(m,1499,882,364,-90,True)
    kit.lamp(P(m,1658,874,364),141,CLOTH,BRASS,18,False)
    kit.pile(P(m,1203,762,494),3,4)
    kit.carton(P(m,1252,217,364),58,47,45)
    kit.carton(P(m,1252,218,409,4),52,44,32,solid=False)
    picture(m,"L",1780,276,573,104,69,1)
    kit.papers(P(m,1640,690,364.1),4)
    kit.chair(P(m,1478,562,362,97),WOOD,FABRIC)
    plant(m,1681,624,364,57,116)
    kit.pile(P(m,1738,290,512),4,18,34)



def generate(level):
    m=kit.Mesh(level)
    m.faces=Faces()
    for part in (slab,walls,stairs,shell_trim,lights,entry,cellar,garage,dining,kitchen,reception,upper,office):
        part(m)
    return m


def build(name="Interior"):
    assert name=="Interior"
    return [generate(i).faces for i in range(3)]


def solids(name="Interior"):
    assert name=="Interior"
    return generate(0).boxes


if __name__=="__main__":
    for i,faces in enumerate(build()):
        for key in faces:
            assert slot(key) in MATERIALS,key
            assert len(list(corners(faces,key)))==len(faces[key])//6
        print("LOD",i,"triangles",sum(map(len,faces.values()))//18, "slots",sorted(set(map(slot,faces))))
    print("Collision boxes",len(solids()))
