"""Architectural fit-out only, in local Blender metres. Live fixtures come from fixtures.json."""
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "Pryors.uproject").is_file())
sys.path.insert(0,str(ROOT / "Assets/Environments/Pharmacy/surfaces"))
from surfaces import mat, span

FLOOR = .024
FIXTURES = json.loads((HERE / "fixtures.json").read_text())
LIGHTS = json.loads((HERE / "lights.json").read_text())
ZONES = json.loads((HERE / "zones.json").read_text())
PARTITIONS = [[-9.78,8.03,FLOOR,-2.36,8.27,1.965],[2.36,8.03,FLOOR,9.78,8.27,1.965]]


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


class Fit:
    """Faces grouped by material and distance, so one detail can fall away cleanly."""
    def __init__(self,name):
        self.name=name
        self.faces=defaultdict(list)

    def poly(self,material,points,lod=1,uv=None):
        p0,p1,p2=(Vector(p) for p in points[:3])
        if uv is None:
            normal=(p1-p0).cross(p2-p0)
            axis=max(range(3),key=lambda j: abs(normal[j]))
            a,b=((1,2),(0,2),(0,1))[axis]
            w,h=(1.0,1.0) if material=="tube" else span(material)
            uv=[(p[a]/w,p[b]/h) for p in points]
        assert len(points)==len(uv)
        self.faces[material,lod].append((points,uv))

    def box(self,m,x,y,z,w,d,h,lod=1,faces="fklrtb"):
        # Coordinates at the centre, front -Y, unfolded using the physical material pitch.
        assert min(w,d,h)>0
        verts=[(x+u*w*.5,y+v*d*.5,z+s*h*.5) for s in (-1,1)
               for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        table={"b":(3,2,1,0),"t":(4,5,6,7),"f":(0,1,5,4),
               "r":(1,2,6,5),"k":(2,3,7,6),"l":(3,0,4,7)}
        for side in faces:
            self.poly(m,[verts[i] for i in table[side]],lod)

    def make(self):
        objects=[]
        for (m,lod),pairs in self.faces.items():
            vertices,faces,coords=[],[],[]
            for poly,uvs in pairs:
                faces.append(tuple(range(len(vertices),len(vertices)+len(poly))))
                vertices.extend(poly)
                coords.extend(uvs)
            mesh=bpy.data.meshes.new(f"{self.name} {m} {lod}")
            mesh.from_pydata(vertices,[],faces)
            mesh.update()
            mesh.materials.append(tube() if m=="tube" else mat(m))
            uv=mesh.uv_layers.new(name="UVMap")
            uv.data.foreach_set("uv",[x for pair in coords for x in pair])
            obj=bpy.data.objects.new(mesh.name,mesh)
            obj["shop_fitting"]=True
            obj["lod"]=lod
            bpy.context.scene.collection.objects.link(obj)
            objects.append(obj)
        return objects


def wall_trim():
    # Keep the front glazing and all door hardware clear.
    for sign in (-1,1):
        g=Fit(("West" if sign<0 else "East")+" wall trim")
        g.box("wood",14.772*sign,.10,1.007,.056,26.35,.097,1)
        g.box("paint",14.755*sign,.10,3.519,.09,26.35,.218,2)
        g.box("green",14.735*sign,.10,3.415,.136,26.35,.035,1)
        for y in (-10,-5,0,5,10):
            # Flush ventilation grilles are architectural details, never containers.
            g.box("paint",14.774*sign,y,2.867,.052,1.084,.336,1)
            g.box("iron",14.741*sign,y,2.867,.014,.991,.252,1)
            for k in range(5):
                g.box("steel",14.724*sign,y,2.767+k*.050,.022,.973,.024,0,"flrkb")
        g.make()
    g=Fit("Stock wall trim")
    g.box("wood",0,13.272,1.007,29.46,.056,.097)
    g.box("paint",0,13.255,3.519,29.42,.09,.218,2)
    g.box("green",0,13.235,3.415,29.31,.136,.035)
    g.make()


def partitions():
    """Two independent stock partitions with a timber cap, no false cupboard fronts."""
    for x0,y0,z0,x1,y1,h in PARTITIONS:
        g=Fit("Stock partition")
        x,y=(x0+x1)/2,(y0+y1)/2
        w=x1-x0
        g.box("plaster",x,y,(.166+1.904)/2,w-.13,.15,1.904-.166,2,"fk")
        g.box("green",x,y,.095,w-.02,.222,.142,2,"flrkt")
        g.box("wood",x,y,1.9345,w,.24,.061,2)
        for side in (-1,1):
            g.box("green",x+side*(w/2-.038),y,1.035,.069,.209,1.738,2,"fklr")
            g.box("wood",x,y+side*.09,1.007,w-.145,.031,.097,1)
            for k in range(1,5):
                g.box("paint",x0+(w/5)*k,y+.078*side,1.478,.021,.006,.835,0,"flrk")
        g.make()


def joinery():
    """Flush fixed facing to the counter fronts. Tills, merchandise and the bodies remain live."""
    for direction in (-1,1):
        fronts=[p for p in FIXTURES if p["model"]==36 and p["x"]*direction>0]
        if not fronts: continue
        x0=min(f["x"] for f in fronts)-.899
        x1=max(f["x"] for f in fronts)+.899
        mid,w=(x1+x0)/2,x1-x0
        y=fronts[0]["y"]-.341
        g=Fit("Service apron")
        g.box("wood",mid,y-.010,FLOOR+.51,w,.020,.78,2,"lrk")
        g.poly("boards",[(x0,y-.02,FLOOR+.12),(x1,y-.02,FLOOR+.12),
                         (x1,y-.02,FLOOR+.9),(x0,y-.02,FLOOR+.9)],2,
                        [(0,0),(w/1.2,0),(w/1.2,1),(0,1)])
        g.box("green",mid,y-.015,FLOOR+.06,w,.030,.12,2,"flrkt")
        g.box("wood",mid,y-.016,FLOOR+.975,w,.032,.15,2)
        for i in range(len(fronts)+1):
            xi=x0+.028+(w-.056)*i/len(fronts)
            g.box("wood",xi,y-.029,FLOOR+.51,.056,.018,.78,1,"flr")
        g.make()


def ceiling_runs():
    g=Fit("Beam and ceiling joint")
    for y in (-7.5,-2.5,2.5,7.5):
        g.box("paint",0,y,3.797,29.41,.295,.406,2,"fklrb")
        g.box("paint",0,y,3.977,29.407,.453,.046,1,"fklrb")
        g.box("green",0,y,3.603,29.404,.326,.032,1,"fklrb")
    for x in (-9,-3,3,9):
        for y in (-10, -5,0,5,10):
            g.box("paint",x,y,3.98,.048,4.55,.040,1,"fklrb")
    g.make()
    g=Fit("Surface cable")
    for x in sorted({v[0] for v in LIGHTS}):
        for y in sorted({v[1] for v in LIGHTS}):
            g.box("steel",x,y,3.979,.031,4.705,.042,1,"flrkb")
            for step in (-1.48,1.48):
                g.box("iron",x,y+step,3.974,.058,.031,.052,0,"flrkb")
            g.box("paint",x,y,3.947,.19,.171,.106,1,"flrk")
    g.make()
    # Real-scale paired diffusers and end sockets share data across all ceiling runs.
    g=Fit("Twin tube")
    g.box("steel",0,0,.0675,1.905,.26,.053,1)
    g.box("paint",0,0,.038,1.856,.24,.006,0,"fklrb")
    for s in (-1,1):
        g.box("steel",s*.915,0,.013,.043,.245,.056,0,"flrkb")
    for y in (-.066,.066):
        for s in (-1,1):
            g.box("paint",s*.881,y,.0065,.025,.054,.057,0,"flrkb")
        for i in range(6):
            a=math.tau*i/6
            b=math.tau*(i+1)/6
            pts=[(x,y+.021*math.cos(v),.021*math.sin(v))
                 for x,v in ((-.8685,a),(-.8685,b),(.8685,b),(.8685,a))]
            g.poly("tube",pts,1,[(0,0),(0,1),(1,1),(1,0)])
    for base in g.make():
        for i,(x,y,z) in enumerate(LIGHTS):
            obj=base if not i else base.copy()
            if i: bpy.context.scene.collection.objects.link(obj)
            obj.location=(x,y,z+.15)


def build():
    """Return solid min/max boxes. The caller adds collisions of interactive actors."""
    wall_trim()
    partitions()
    joinery()
    ceiling_runs()
    bpy.context.view_layer.update()
    return [bounds[:] for bounds in PARTITIONS]

