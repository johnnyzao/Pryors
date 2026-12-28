"""Verify the annex entry, stair voids and a walkable approach to every stock point."""
from collections import deque
from pathlib import Path
import math
import sys
import json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root / "Assets/Environments/HouseY"))
import HouseY
import quinta

layout = root / "Source/Pryors/Visuals/HouseYPlan.inl"
assert layout.read_text().splitlines() == list(HouseY.rows())
assert len(HouseY.CACHE)==32
models = {0:"DrawerChest",1:"Nightstand",2:"Wardrobe",3:"KitchenCabinet",4:"Fridge",
          5:"Bookcase",7:"SmallSafe",14:"Locker",15:"FilingCabinet",16:"Desk"}
sizes = {i: json.loads((quinta.lib.FURNITURE / name / "boxes.json").read_text())["size"]
         for i,name in models.items()}
# Unreal culls the backs of the sash panels. Each side needs inward-facing glass at every LOD.
for level in range(3):
    panes = quinta.generate("Quinta",level).faces["Glass:sky"]
    normals = set(zip(panes[3::6],panes[4::6],panes[5::6]))
    assert len(panes) == 59*36 and normals == {(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)}
obstacles = [(part, box) for part in HouseY.MESHES for box in quinta.solids(part)]
targets = []


def hit(a,b):
    return min(min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3))>1.0


def near(x,y,z,r=36):
    return (x-r,y-r,z+3,x+r,y+r,z+183)


errors = []
for i,(model,x,y,z,yaw) in enumerate(HouseY.CACHE):
    w,d,h=sizes[model]
    dx,dy=round(math.cos(math.radians(yaw))),round(math.sin(math.radians(yaw)))
    a,b=(d/2,w/2) if dx else (w/2,d/2)
    box=x-a,y-b,z,x+a,y+b,z+h
    for part,other in obstacles:
        if hit(box,other):
            errors.append(f"{models[model]} {i} {box} overlaps {part} {other}")
    obstacles.append((f"{models[model]} {i}",box))
    targets.append((x+dx*(d/2+77),y+dy*(d/2+77),z))

for i,(x,y,z) in enumerate(targets):
    for part,other in obstacles:
        if hit(near(x,y,z),other):
            errors.append(f"{i} obstructed at {x},{y},{z} by {part} {other}")

for x in (0,1820):
    for i in range(25):
        y,z=-44+i*32,20+i*16
        for part,other in obstacles:
            if other[5]<=z+20:
                continue
            if hit(near(x,y,z),other):
                errors.append(f"stair {x},{y},{z} obstructed by {part} {other}")
# Check that a player can leave each landing and reach the furniture without clipping a corner.
for z,start in ((4,(0,-440)),(404,(0,860))):
    blocked=set()
    for part,(x,y,lo,u,v,hi) in obstacles:
        if hi<=z+3 or lo>z+182:
            continue
        for a in range(math.ceil((x-36)/20),math.floor((u+36)/20)+1):
            for b in range(math.ceil((y-36)/20),math.floor((v+36)/20)+1):
                blocked.add((a*20,b*20))
    if z==404:
        blocked.update((a,b) for a in range(-520,521,20) for b in range(-300,741,20))
        blocked.update((a,b) for a in range(1660,1981,20) for b in range(-60,741,20))
    todo=deque([start])
    seen=set()
    while todo:
        a,b=todo.popleft()
        if (a,b) in blocked or (a,b) in seen or abs(a)>1980 or not -1080<=b<=960:
            continue
        seen.add((a,b))
        todo.extend(((a-20,b),(a+20,b),(a,b+20),(a,b-20)))
    for i,(x,y,base) in enumerate(targets+[(0,-178,4),(1820,-287,4),(1810,858,404),(0,-686,404)]):
        if base==z and not any(math.hypot(u-x,v-y)<45 for u,v in seen):
            errors.append(f"unreachable {i} {x} {y} {base}")
    print("floor",z,"clear samples",len(seen))
assert not errors,"\n"+"\n".join(errors)
print("PASS House Y. 32 interactive fixtures, two 25-step flights, continuous gallery and balcony.")
