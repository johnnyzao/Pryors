"""Blender background audit for shop furniture clearance. Does not write any game files."""
from pathlib import Path
from collections import Counter, defaultdict, deque
import math
import itertools
import sys
import json
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True
import inside as shop
PLAN=shop.FIXTURES
F=shop.FLOOR
PIECES={0:"DrawerChest",9:"CashRegister",10:"ShopShelf",11:"GlassCase",
        15:"FilingCabinet",17:"PharmacyCabinet",18:"NursingCart",36:"Counter"}
SLIDE={0:.3264,9:.272,15:.45,18:.36}

def footprints():
    """Bounds and pivots from the real project meshes, still in Blender coordinates."""
    result={}
    for model,name in PIECES.items():
        p=shop.ROOT / "Assets/Environments/Interiors" / name / "final" / f"SM_{name}_LOD0.glb"
        old=set(bpy.data.objects)
        assert bpy.ops.import_scene.gltf(filepath=str(p))=={"FINISHED"}
        data={}
        for ob in set(bpy.data.objects)-old:
            key=ob.name.split("_")[2]
            data[key]=(ob.matrix_world.copy(),[Vector(p) for p in ob.bound_box])
            bpy.data.objects.remove(ob,do_unlink=True)
        result[model]=data
    return result


def bounds(v):
    return [round(f(p[k] for p in v),5) for f in (min,max) for k in range(3)]


def overlap(a,b):
    return min(min(a[k+3],b[k+3])-max(a[k],b[k]) for k in range(3))>.0005


def gap(a,b):
    return math.hypot(*(max(a[k]-b[k+3],b[k]-a[k+3],0) for k in (0,1)))


def transform(p):
    moves=Matrix.Translation((p["x"],p["y"],p["z"]))
    return moves @ Matrix.Rotation(math.radians(-p["yaw"]),4,"Z")


def all_parts(model,asset,stage=0):
    for part,(matrix,corners) in asset.items():
        shift=Matrix.Identity(4)
        if model==17 and part.startswith(("Glass","Door")):
            right=part.endswith("Right")
            pivot=asset["DoorRight" if right else "DoorLeft"][0]
            shift=pivot @ Matrix.Rotation((1 if right else -1)*stage*math.pi/2,4,"Z") @ pivot.inverted()
        if part.startswith("Drawer") and model in SLIDE:
            shift=Matrix.Translation((-SLIDE[model]*stage,0,0))
        for v in corners:
            yield shift @ matrix @ v


def find_routes(obstacles,fitted,step=.10):
    """Flood from both open leaves. Test a swept 90 cm footprint at every use position."""
    padded=.45+.5*step
    xlo,xhi=-14.8+padded,14.8-padded
    ylo,yhi=-13.30+padded,13.3-padded
    walls=obstacles+[[-1.98,-13.4,0,-1.82,-11.52,2.76],[1.82,-13.4,0,1.98,-11.52,2.76]]
    mask=set()
    for a,b,z,c,d,h in walls:
        if z>1.92: continue
        for ix in range(math.floor((a-padded)/step),math.ceil((c+padded)/step)+1):
            for iy in range(math.floor((b-padded)/step),math.ceil((d+padded)/step)+1):
                if math.hypot(max(a-step*ix,step*ix-c,0),max(b-step*iy,step*iy-d,0))<padded:
                    mask.add((ix,iy))
    start=(0,round(-12.6/step))
    seen={start}
    q=deque([start])
    while q:
        i,j=q.popleft()
        for k,l in [(i+1,j),(i-1,j),(i,j-1),(i,j+1)]:
            if xlo<=k*step<=xhi and ylo<=l*step<=yhi and (k,l) not in mask and (k,l) not in seen:
                seen.add((k,l))
                q.append((k,l))
    targets=[]
    for p,b in zip(PLAN,fitted):
        theta=math.radians(p["yaw"])
        dx,dy=-math.cos(theta),math.sin(theta)
        depth=abs(dx)*(b[3]-b[0])+abs(dy)*(b[4]-b[1])
        reach=depth*.5+(.95 if p["model"] in (0,9,15,17,18) else .74)
        goal=(round((p["x"]+dx*reach)/step),round((p["y"]+dy*reach)/step))
        assert goal in seen,(goal,p)
        targets.append([round(xx*step,3) for xx in goal])
    return targets


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fixed=shop.build()
    objects=list(bpy.context.scene.objects)
    assert not any(o.get("dynamic") or o.get("offline") for o in objects)
    meshes={ob.data for ob in objects}
    for mesh in meshes:
        assert mesh.uv_layers.active and not mesh.validate(),mesh.name
        mesh.calc_tangents()
        assert all(t.tangent.length>.95 for t in mesh.loops),mesh.name
        mesh.free_tangents()
    triangles=sum(len(p.vertices)-2 for ob in objects for p in ob.data.polygons)
    stock=footprints()
    assert len(PLAN)==len(shop.ZONES)
    placed=[]
    for p in PLAN:
        model=p["model"]
        b=bounds([transform(p)@v for v in all_parts(model,stock[model])])
        assert all(abs(q)<=14.70 for q in (b[0],b[3])) and all(abs(q)<=13.20 for q in (b[1],b[4])),(p,b)
        assert b[0]>=2.2 or b[3]<=-2.2,b
        assert abs(b[2]-(F+1.05 if model==9 else F))<.001,(model,b)
        placed.append(b)
    solids=placed+fixed
    for i,j in itertools.combinations(range(len(solids)),2):
        assert not overlap(solids[i],solids[j]),(i,j,solids[i],solids[j])
    counts=Counter(p["model"] for p in PLAN)
    assert counts[9]==counts[36]
    for i,p in enumerate(PLAN):
        if p["model"]!=36: continue
        b,t=placed[i],placed[i+1]
        assert PLAN[i+1]["model"]==9 and t[2]==b[5]
        assert b[0]<t[0] and b[3]>t[3] and b[1]<t[1] and b[4]>t[4]
        assert t[3]<p["x"]-.16
    opening=0
    for n in range(1,11):
        test=[]
        for i,p in enumerate(PLAN):
            model=p["model"]
            if model in SLIDE or model==17:
                opening+=1
                test.append(bounds([transform(p)@v for v in all_parts(model,stock[model],n/10)]))
            else:
                test.append(placed[i])
        for i,j in itertools.combinations(range(len(solids)),2):
            a,b=(test[k] if k<len(test) else solids[k] for k in (i,j))
            assert not overlap(a,b),(n,i,j,a,b)
    # An aisle separates independent banks. Adjacent modules within one bank touch.
    zones=shop.ZONES
    aisles=[(gap(placed[i],placed[j]),i,j) for i,j in itertools.combinations(range(len(PLAN)),2)
            if zones[i]!=zones[j]]
    minimum,i,j=min(aisles)
    assert minimum>=2.4,(minimum,i,j,zones[i],zones[j])
    targets=find_routes(solids,placed)
    report=dict(count=len(PLAN),counts=counts,real_mesh_bounds=placed,positions=targets,
                fixtures_reachable=len(targets),opening_samples=opening,partitions=fixed,
                clear_width=min(min(abs(b[0]),abs(b[3])) for b in solids)*2,
                closest_zones=[zones[i],zones[j]],min_spacing=round(minimum,4),
                static_triangles=triangles,unique_meshes=len(meshes),objects=len(objects),
                lights=len(shop.LIGHTS),materials=sorted({ob.active_material.name for ob in objects}))
    (HERE/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print("INTERIOR PASS",{k:v for k,v in report.items() if k not in ("real_mesh_bounds","positions")})

if __name__=="__main__":
    main()

