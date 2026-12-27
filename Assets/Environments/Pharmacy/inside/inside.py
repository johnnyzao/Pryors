"""PRYORS pharmacy shop fittings. Run inside.build() once per clean scene.

Coordinates are local metres, +Y from the street into the store. Only the assets
created by this file are touched. Dynamic meshes are for the Blender study only.
"""
import json
import math
import random
from pathlib import Path
from collections import defaultdict

import bpy
from mathutils import Vector, Matrix
from surfaces import mat, span

HERE = Path(__file__).resolve().parent
ENV = HERE.parents[3] / "Assets/Environments"
INTERIORS = ENV / "Interiors"
ATLAS = json.loads((ENV / "Shared/SteelProps/regions.json").read_text())
FIXTURES = json.loads((HERE / "fixtures.json").read_text())
FAMILIES = {36:"Counter",17:"PharmacyCabinet",18:"NursingCart",15:"FilingCabinet",
            9:"CashRegister",10:"ShopShelf"}
MATS = {}
COUNTS = defaultdict(int)
MODELS = {}
RNG = random.Random(12272026)
MATERIALS = {"M_SteelProps", "M_ShopFurniture"}
R = math.radians


def tube():
    m = bpy.data.materials.get("Pharmacy_tube")
    if m is None:
        m = bpy.data.materials.new("Pharmacy_tube")
        m.use_nodes = True
        color = (1.0, .882, .695, 1)
        m.diffuse_color = color
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = color
        bs.inputs["Emission Color"].default_value = color
        bs.inputs["Emission Strength"].default_value = 4.0
        bs.inputs["Roughness"].default_value = .37
    return m


def add_object(name, mesh, location, angle, dynamic):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler.z = angle
    obj["shop_fitting"] = True
    if dynamic:
        obj["dynamic"] = True
    return obj


def import_models():
    """Extract correct glTF part matrices. Keep one shared 1024 sheet per family."""
    for family in (*dict.fromkeys(FAMILIES.values()), "ShelfGoods"):
        path = INTERIORS / family / "final" / f"SM_{family}_LOD0.glb"
        before = set(bpy.data.objects)
        before_mats, before_maps = set(bpy.data.materials), set(bpy.data.images)
        assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
        models = MODELS[family] = {}
        for ob in set(bpy.data.objects) - before:
            assert ob.type == "MESH", ob.name
            name = ob.name.split("_")[2]
            mesh = ob.data
            for i, current in enumerate(mesh.materials):
                key = current.name.split(".")[0]
                assert key in MATERIALS, key
                if key not in MATS:
                    MATS[key] = current
                mesh.materials[i] = mat("glass") if name.startswith("Glass") else MATS[key]
            if family != "ShelfGoods" or name == "Carton":
                models[name] = (mesh, ob.location.copy())
            bpy.data.objects.remove(ob, do_unlink=True)
            if name not in models and not mesh.users:
                bpy.data.meshes.remove(mesh)
        for group, before in [(bpy.data.materials,before_mats),(bpy.data.images,before_maps)]:
            for datablock in set(group) - before:
                if datablock.users == 0:
                    group.remove(datablock)
    assert MATERIALS.issubset(MATS)
    MATS["tube"] = tube()


class Group:
    """One local construction frame per fitting. Batch faces by material."""
    def __init__(self, name, x=0, y=0, z=0, angle=0, dynamic=False):
        self.name = name
        self.origin = Vector((x,y,z))
        self.angle = R(angle)
        self.dynamic = dynamic
        self.batch = defaultdict(list)

    def face(self, code, points, uv=None, vertical=False):
        count = len(points)
        if code.startswith("@"):
            key = "M_SteelProps"
            x, y, w, h = ATLAS[code[1:]]
            if uv is None:
                uv = ((0,0),(1,0),(1,1),(0,1))
            uv = [((x+1+u*(w-2))/1024, 1-(y+h-1-v*(h-2))/1024) for u,v in uv]
        else:
            key = code
            if uv is None:
                p,q,s = map(Vector,(points[0],points[1],points[-1]))
                a,b = (q-p).length, (s-p).length
                du,dv = (1.,1.) if code=="tube" else span(code)
                off, up = RNG.random(), RNG.random()
                if vertical:
                    uv = [(off+v*b/du,up+u*a/dv) for u,v in ((0,1),(1,1),(1,0),(0,0))]
                else:
                    uv = [(off+u*a/du,up+v*b/dv) for u,v in ((0,0),(1,0),(1,1),(0,1))]
        assert len(uv)==count
        self.batch[key].append((points,uv))

    def box(self, code, low, high, faces="fklrtb", vertical=False):
        """Front faces -Y, local +X to the right, staff side +Y."""
        x,y,z = low
        X,Y,Z = high
        assert x<X and y<Y and z<Z, (self.name, low, high)
        table = {
            "f": [(x,y,z),(X,y,z),(X,y,Z),(x,y,Z)],
            "k": [(X,Y,z),(x,Y,z),(x,Y,Z),(X,Y,Z)],
            "l": [(x,Y,z),(x,y,z),(x,y,Z),(x,Y,Z)],
            "r": [(X,y,z),(X,Y,z),(X,Y,Z),(X,y,Z)],
            "t": [(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],
            "b": [(x,Y,z),(X,Y,z),(X,y,z),(x,y,z)],
        }
        for f in faces:
            self.face(code,table[f],vertical=vertical and f not in "bt")

    def finish(self):
        parts = []
        for key, group in self.batch.items():
            vertices, faces, coords = [],[],[]
            for poly,uv in group:
                faces.append(tuple(range(len(vertices),len(vertices)+len(poly))))
                vertices.extend(poly)
                coords.extend(uv)
            mesh = bpy.data.meshes.new(f"{self.name} {key}")
            mesh.from_pydata(vertices,[],faces)
            mesh.update()
            m = MATS[key] if key in MATS else mat(key)
            mesh.materials.append(m)
            layer = mesh.uv_layers.new(name="UVMap")
            layer.data.foreach_set("uv",[v for pair in coords for v in pair])
            ob = add_object(mesh.name,mesh,self.origin,self.angle,self.dynamic)
            parts.append(ob)
        return parts


def label_pulls(g,x,y,z,w):
    """Folded, dark enamel pulls and light inserts. One centimetre clear of panel."""
    g.box("iron",(x-w,y-.020,z-.016),(x+w,y,z+.016),"flrtb")
    g.box("@label",(x-w+.007,y-.0206,z-.008),(x+w-.007,y-.020,z+.010),"f")


def drawers(g,width,depth,base,top,nx,nz):
    """Inset faces, dark narrow seams, timber/metal edges and floor kick."""
    w=width/2
    g.box("green",(-w+.024,-depth/2+.033,base),(w-.024,depth/2-.012,base+.073),"fklr")
    g.box("@p_sage",(-w,-depth/2+.027,base+.073),(w,depth/2,top-.021),"f")
    g.box("paint",(-w,-depth/2,top-.023),(w,depth/2,top),"fklrt")
    g.box("paint",(-w,-depth/2,base+.073),(w,depth/2,base+.094),"fklrb")
    for x in (-w,w-.023):
        g.box("paint",(x,-depth/2,base+.094),(x+.023,depth/2,top-.023),"flr")
    g.box("paint",(-w+.023,depth/2-.025,base+.094),(w-.023,depth/2,top-.023),"k")
    dx, dz=(width-.046)/nx, (top-base-.117)/nz
    y=-depth/2+.003
    for ix in range(nx):
        x=(ix+.5-nx*.5)*dx
        for iz in range(nz):
            z=base+.094+iz*dz
            g.box("paint",(x-dx/2+.002,y,z+.002),(x+dx/2-.002,y+.024,z+dz-.002),"flrbt")
            label_pulls(g,x,y,z+dz*.60,min(.054,.14*dx))


# All stock artwork is unlettered. Reuse label bands from the same shelf atlas.
ACCENTS = ["@p_navy","@p_sage","@p_mint","@p_grey","@amber","@l_blue","@l_red"]
def carton(g,x,y,z,w,d,h,batch):
    """No overlaid coplanar faces. Short runs of bands share the same atlas."""
    a,b=x-w/2,x+w/2
    f,k=y-d/2,y+d/2
    if batch % 8 == 0:
        mesh,_ = MODELS["ShelfGoods"]["Carton"]
        # The source mesh sits among nine other products in one lineup.
        atlas = mesh.uv_layers.active.data
        for p in mesh.polygons:
            points=[]
            coords=[]
            for loop in p.loop_indices:
                px,py,pz = mesh.vertices[mesh.loops[loop].vertex_index].co
                points.append((x-(py+.21)*w/.06,y+px*d/.06,z+pz*h/.11))
                coords.append(tuple(atlas[loop].uv))
            g.batch["M_SteelProps"].append((points,coords))
        COUNTS["approved cartons"] += 1
        return
    accent=ACCENTS[batch%len(ACCENTS)]
    paper = "@p_white" if batch%4 else "@p_cream"
    g.box(paper,(a,f,z),(b,k,z+h),"klrt")
    lo=(.1,.17,.67,.47)[batch%4]
    hi=lo+(.11,.18,.20)[batch%3]
    for bottom,top,layer in [(0,lo,paper),(lo,hi,accent),(hi,1,paper)]:
        g.face(layer,[(a,f,z+h*bottom),(b,f,z+h*bottom),(b,f,z+h*top),(a,f,z+h*top)])
    # Printed panel on the white stock. Labels use shapes from the local atlas.
    front=f-.001
    u0=.38 if lo<.35 else .13
    u1=u0+.18
    g.face("@l_blue" if batch%2 else "@l_green",[(a+w*.08,front,z+h*u0),(a+w*.58,front,z+h*u0),
        (a+w*.58,front,z+h*u1),(a+w*.08,front,z+h*u1)])
    COUNTS["banded cartons"] += 1


def bottle(g,x,y,z,h):
    """Amber dispensary bottle. Hard profile, label, narrow neck and black cap."""
    n=8
    rr=h*.224
    rings=[(rr,0),(rr,.21*h),(rr,.62*h),(rr,.72*h),(rr*.50,.83*h),(rr*.55,h)]
    def point(r,i,lev):
        a=math.tau*i/n
        return (x+r*math.cos(a),y+r*math.sin(a),z+lev)
    for (r,bt),(s,tp),code in zip(rings,rings[1:],["@bbottle","@l_brown","@bbottle","@bbottle","@black"]):
        for i in range(n):
            g.face(code,[point(r,i,bt),point(r,i+1,bt),point(s,i+1,tp),point(s,i,tp)],
                [((i%4)/4,0),((i%4+1)/4,0),((i%4+1)/4,1),((i%4)/4,1)])
    # Blender cannot write tangent frames on faces with more than four sides.
    for i in range(1,n-1):
        ids=(0,i,i+1)
        g.face("@black",[point(rings[-1][0],k,h) for k in ids],
            [(.5+.47*math.cos(math.tau*k/n),.5+.47*math.sin(math.tau*k/n)) for k in ids])
    COUNTS["bottles"] += 1


def row(g,left,right,front,z,level=0,spare=.08):
    """Leave gaps between runs of the same size, with a few differing setbacks."""
    x=left+RNG.uniform(.012,.036)
    remaining=right-x
    while remaining>.092:
        use_bottle = RNG.random()<.095
        batch=RNG.randrange(1,36)
        w,h,d=RNG.choice([(.115,.095,.064),(.076,.144,.065),(.128,.152,.074),(.094,.082,.054),
                          (.089,.185,.07),(.118,.126,.065),(.084,.159,.067),(.16,.086,.073)])
        if use_bottle:
            w,h,d=.079,.155,.078
        gap=RNG.uniform(.005,.011)
        count=min(RNG.randint(2,4),int(remaining/(w+gap)))
        if not count: break
        for _ in range(count):
            cx=x+w/2
            y=front+d/2+RNG.uniform(.008,spare)
            if use_bottle:
                bottle(g,cx,y,z,h)
            else:
                carton(g,cx,y,z,w,d,h,batch)
            x+=w+gap
            assert cx-w/2>=left and cx+w/2<=right, "Shelf overlap"
        x+=RNG.uniform(.022,.079)
        remaining=right-x


def rack(g,width,depth,heights,bays,back=True,receiving=False):
    """Full-depth sides, separate shelf nosings, packed in bays."""
    w,d=width/2,depth/2
    cols=(width-.028)/bays
    base,crown=heights[0],heights[-1]
    if back:
        g.box("@p_sage",(-w+.028,d-.024,base),(w-.028,d-.003,crown-.025),"f")
        g.box("paint",(-w+.028,d-.024,base),(w-.028,d-.003,crown-.025),"k")
    for i in range(bays+1):
        x=-w+i*cols
        for z0,z1 in zip(heights,heights[1:]):
            g.box("paint",(x,-d,z0),(x+.028,d,z1-.025),"flrk")
    for i,z in enumerate(heights):
        g.box("paint",(-w,-d-.008,z-.025),(w,d,z),"fklrtb")
        if i==len(heights)-1: break
        for j in range(bays):
            x=-w+j*cols+.028
            if receiving and i==0 and (j%2==0):
                for v in (0,1):
                    crate(g,x+.246+v*.45,-.025,z,.406,.32,.231,False)
            elif g.name=="Dispensary" and i==1 and j==0:
                for v in (0,1): crate(g,x+.203+v*.403,.04,z,.381,.283,.265,False)
            else:
                row(g,x,x+cols-.028,-d+.005,z,i)

def crate(g,x,y,z,w,d,h,opened=False):
    """Folded paper cartons with seams and narrow packing tape."""
    a,b=x-w/2,x+w/2
    f,k=y-d/2,y+d/2
    if not opened:
        g.box("@card",(a,f,z),(b,k,z+h),"flrkt")
        g.box("@p_cream",(a+.002,y-.018,z+h),(b-.002,y+.018,z+h+.001),"t")
        g.box("@p_cream",(x-.048,f-.001,z+h*.50),(x+.048,f,z+h*.50+.043),"f")
        COUNTS["closed shipping boxes"]+=1
        return
    g.box("@card",(a+.004,f+.004,z+.008),(b-.004,k-.004,z+h*.46),"t")
    for F,K in ((f,f+.004),(k-.004,k)):
        g.box("@card",(a,F,z),(b,K,z+h),"fkt")
    for A,B in ((a,a+.004),(b-.004,b)):
        g.box("@card",(A,f+.004,z),(B,k-.004,z+h),"lrt")
    def flap(points):
        normal=(Vector(points[1])-Vector(points[0])).cross(Vector(points[2])-Vector(points[0])).normalized()
        far=[Vector(p)-normal*.003 for p in points]
        g.face("@card",points)
        g.face("@card",far[::-1])
        for i in range(1,4):
            k=(i+1)%4
            g.face("@card",[points[k],points[i],far[i],far[k]])
    for A,u in ((a,-.091),(b,.092)):
        p=[(A,f,z+h),(A,k,z+h),(A+u,k,z+h+.115),(A+u,f,z+h+.115)]
        flap(p)
    for F,u,q in ((f,-.076,.046),(k,.074,.109)):
        p=[(a,F,z+h),(b,F,z+h),(b,F+u,z+h+q),(a,F+u,z+h+q)]
        flap(p)
    for i in range(4):
        carton(g,a+w*(i+.5)/4,y,z+h*.46,w/4-.016,.082,.14+.016*(i%2),11+i)
    COUNTS["open shipping boxes"]+=1


def display_bays():
    # The customer-facing side of these shelves opens towards the glazing.
    left=Group("Delivery display",-2.78,-3.59)
    left.box("green",(-1.207,-.582,0),(1.207,.193,.094),"fklr")
    left.box("paint",(-1.215,-.605,.094),(1.215,.214,.566),"fklr")
    left.box("wood",(-1.23,-.62,.566),(1.23,.23,.60))
    for x in (-1.10,-.014,1.072):
        left.box("paint",(x,-.151 if abs(x)<.1 else -.23,.60),(x+.028,.225,1.085),"fklr")
    rack(left,2.2,.46,[1.11,1.415,1.727,2.06],2,False)
    crate(left,-.795,-.275,.60,.451,.356,.396)
    crate(left,-.154,-.386,.60,.505,.297,.222,True)
    crate(left,.356,-.412,.60,.23,.215,.127)
    crate(left,.787,-.22,.60,.392,.375,.327)
    left.finish()
    right=Group("Front display",2.78,-3.59)
    right.box("green",(-1.20,-.586,0),(1.20,.163,.083),"fklr")
    right.box("paint",(-1.214,-.600,.083),(1.214,.196,.559),"fklr")
    right.box("wood",(-1.23,-.62,.559),(1.23,.23,.593))
    drawers(right,2.19,.46,.593,1.02,6,3)
    rack(right,2.2,.46,[1.045,1.32,1.60,1.89],2,False)
    right.finish()


def fixed_casework():
    g=Group("Dispensary",0,3.995)
    drawers(g,3.48,.55,0,1.786,8,5)
    rack(g,3.48,.49,[1.811,2.145,2.52],4)
    g.finish()
    for sign, label in ((-1,"West"),(1,"East")):
        g=Group(label+" wall",sign*4.01,-.45,0,-sign*90)
        g.box("green",(-2.141,-.211,0),(2.141,.225,.101),"fklr")
        rack(g,4.32,.50,[.126,.473,.835,1.209,1.574,1.941,2.34],4,True,True)
        g.finish()


def bag(g,x,y,z):
    a,b=x-.098,x+.098
    f,k=y-.068,y+.068
    g.box("@card",(a,f,z),(b,k,z+.281),"fklr")
    g.box("@card",(a+.001,f+.001,z),(b-.001,k-.001,z+.008),"t")
    for v in (f+.002,k-.002):
        g.box("@card",(a+.002,v,z+.054),(b-.002,v+.001,z+.28),"fkt")
        for side in (-1,1):
            X=x+side*.047
            g.box("@card",(X-.006,v,z+.28),(X+.006,v+.004,z+.353),"fklr")
        g.box("@card",(x-.053,v,z+.353),(x+.053,v+.004,z+.365))
    for X in (a+.002,b-.003):
        g.box("@card",(X,f+.002,z+.054),(X+.001,k-.002,z+.279),"lrt")


def counter():
    for s in (-1,1):
        wing=Group(("Left" if s<0 else "Right")+" service",s*1.38,1.18)
        wing.box("iron",(-.44,-.290,0),(.44,.286,.088),"fklr")
        wing.box("wood",(-.458,-.304,.088),(.458,.304,1.007),"fklr",True)
        wing.box("wood",(-.48,-.34,1.007),(.48,.34,1.05))
        for z in (.118,.537):
            wing.box("wood",(-.444,.304,z),(.444,.316,z+.401),"klrtb")
            wing.box("iron",(-.082,.316,z+.332),(.082,.336,z+.347),"klrtb")
        wing.finish()
        # The outer return ties the applied cladding back to the main desk.
        gusset=Group("Counter return",s*1.825,1.18)
        gusset.box("wood",(-.018,-.35,.122),(.018,-.304,.904),"lrtb",True)
        gusset.finish()
    # Sub-centimetre relief / joints stay in the shared dressed board maps.
    g=Group("Counter front",0,1.18)
    g.box("wood",(-1.844,-.373,.122),(1.844,-.35,.904),"klrtb",True)
    code="boards"
    g.face(code,[(-1.844,-.373,.122),(1.844,-.373,.122),(1.844,-.373,.904),(-1.844,-.373,.904)],
           [(0,0),(3.688/1.2,0),(3.688/1.2,1),(0,1)])
    for x in (-1.846,-1.34,1.284,1.79):
        g.box("wood",(x,-.379,.12),(x+.056,-.373,.906),"flr",True)
    g.box("@walnut",(-1.85,-.38,0),(1.85,-.349,.122),"flrtk")
    g.box("wood",(-1.851,-.38,.904),(1.851,-.35,1.017),"flrkb")
    g.box("wood",(-1.86,-.38,1.017),(1.86,-.34,1.05),"flrtb")
    g.finish()
    g=Group("Service desk extras")
    # Customer-facing display beside the register. No invented numbers or ads.
    x,y,z=-1.021,1.121,1.05
    g.box("iron",(x-.070,y-.062,z),(x+.070,y+.07,z+.017),"fklrt")
    g.box("iron",(x-.014,y-.014,z+.017),(x+.014,y+.014,z+.266),"fklr")
    g.box("iron",(x-.104,y-.027,z+.266),(x+.104,y+.027,z+.368))
    g.box("@screen",(x-.088,y-.0277,z+.285),(x+.088,y-.027,z+.350),"f")
    bag(g,1.143,1.143,z)
    carton(g,1.413,1.19,z,.171,.118,.098,11)
    carton(g,1.413,1.19,z+.098,.164,.113,.077,7)
    carton(g,1.652,1.21,z,.128,.108,.073,4)
    g.finish()


def ceiling_lights():
    """Surface-mount fluorescent strips with conduit between lamp centres."""
    for x in (-2.60,0,2.60):
        board=Group(f"Conduit {x:g}",x)
        board.box("steel",(-.012,-4.29,3.167),(.012,4.29,3.194),"flrkb")
        for y in (-3.46,-.74,.74,3.46):
            board.box("iron",(-.024,y-.014,3.157),(.024,y+.014,3.20),"flrkb")
        for y in (-1.98,1.98):
            board.box("paint",(-.115,y-.092,3.134),(.115,y+.092,3.200),"fklr")
        board.finish()
    fixture=Group("Twin batten")
    fixture.box("steel",(-.746,-.123,.041),(.746,.123,.094))
    fixture.box("paint",(-.728,-.115,.035),(.728,.115,.041),"fklrb")
    for x in (-.733,.698):
        fixture.box("steel",(x,-.118,-.012),(x+.035,.118,.041),"fklrb")
    for y in (-.066,.066):
        rad=.021
        for sign in (-1,1):
            x0,x1=sorted((sign*.698,sign*.679))
            fixture.box("paint",(x0,y-.027,-.022),(x1,y+.027,.035),"fklrb")
        for i in range(8):
            a=math.tau*i/8
            b=math.tau*(i+1)/8
            fixture.face("tube",[(xx,y+rad*math.cos(v),rad*math.sin(v))
                              for xx,v in ((-.679,a),(-.679,b),(.679,b),(.679,a))])
    parts=fixture.finish()
    for ob in parts:
        for i,(x,y) in enumerate([(x,y) for x in (-2.60,0,2.60) for y in (-1.98,1.98)]):
            copy=ob if i==0 else add_object("Twin batten",ob.data,(x,y,3.04),0,False)
            copy.location=(x,y,3.04)


def dynamic_props():
    groups=[]
    for i, placement in enumerate(FIXTURES):
        model=placement["model"]
        family=FAMILIES[model]
        loc=Vector((placement["x"],placement["y"],placement["z"]))
        yaw=-placement["yaw"]
        rot=Matrix.Rotation(R(yaw),3,"Z")
        current={}
        for part,(mesh,offset) in MODELS[family].items():
            obj=add_object(f"Usable {family} {i} {part}",mesh,loc+rot@offset,R(yaw),True)
            obj["model"]=model
            obj["fixture"]=i
            current[part]=obj
        # The follow relationship keeps the original door hinge pivots intact.
        for side in ("Right","Left"):
            if f"Glass{side}" in current:
                child=current[f"Glass{side}"]
                parent=current[f"Door{side}"]
                child.parent=parent
                delta=MODELS[family][f"Glass{side}"][1]-MODELS[family][f"Door{side}"][1]
                child.location=delta
                child.rotation_euler.z=0
        groups.append(tuple(current.values()))
        g=Group("Offline stock "+str(i),*loc,yaw-90,True)
        if model==17:
            for z in (.05,.374,.694,1.014,1.334):
                row(g,-.458,.458,-.114,z,spare=.052)
        if model==10:
            for z in (.11,.38,.743,1.107,1.471):
                row(g,-.51,.51,-.196,z,spare=.075)
        if model==18:
            for x in (-.17,-.07): bottle(g,x,.023,.926,.135)
            carton(g,.154,.018,.926,.126,.118,.114,12)
        for obj in g.finish():
            obj["model"]=model
            obj["fixture"]=i
            obj["offline_stock"]=True
    return groups


def build():
    """Build only the furniture and fittings. Never clear or save the host scene."""
    MATS.clear()
    MODELS.clear()
    COUNTS.clear()
    RNG.seed(12272026)
    before=set(bpy.data.objects)
    import_models()
    groups=dynamic_props()
    fixed_casework()
    display_bays()
    counter()
    ceiling_lights()
    bpy.context.view_layer.update()
    created=list(set(bpy.data.objects)-before)
    assert len(groups)==len(FIXTURES)==7
    assert {ob.data for ob in created if ob.get("dynamic")}.isdisjoint(
           {ob.data for ob in created if not ob.get("dynamic")})
    print("Pharmacy stock",dict(COUNTS))
    return created

