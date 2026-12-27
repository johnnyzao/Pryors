"""Check the two playable floors, the flight and the placements used by the game.

python -B Tests/cedar_layout.py
"""
from collections import deque
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Assets/Environments/CedarEstate"
VISUALS = ROOT / "Source/Pryors/Visuals"
RADIUS = 40
HEIGHT = 184
STEP = 5
NAMES = {0: "DrawerChest", 1: "Nightstand", 2: "Wardrobe", 3: "KitchenCabinet", 4: "Fridge",
         5: "Bookcase", 7: "SmallSafe", 8: "LargeSafe", 14: "Locker", 15: "FilingCabinet", 21: "WoodCrate"}


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ASSETS / file)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def check_tables(room):
    source = (VISUALS / "CedarEstatePlan.inl").read_text()
    for symbol, data in (("PIECE", room.CACHE), ("LIGHT", room.LAMPS)):
        rows = [tuple(map(float, s.split(","))) for s in re.findall(r"CEDAR_" + symbol + r"\(([^)]+)\)", source)]
        assert rows == list(data), symbol
    assert len(room.CACHE) == 46 and sum(z == 364 for _, _, _, z, _ in room.CACHE) == 24
    assert room.CACHE[0] == (5, -480, -316, 4, 0) and (8, 1734, 284, 364, 180) in room.CACHE


def fittings(room, walls):
    shapes = list(walls)
    stands = []
    for model, x, y, z, yaw in room.CACHE:
        assert yaw in (0, 180)
        size = room.FURNITURE / NAMES[model] / "boxes.json"
        width, depth, height = json.loads(size.read_text())["size"]
        box = (x-depth/2, y-width/2, z, x+depth/2, y+width/2, z+height)
        for q in shapes:
            overlap = min(min(q[i+3], box[i+3]) - max(q[i], box[i]) for i in range(3))
            assert overlap <= .01, (model, box, q)
        shapes.append(box)
        stands.append((x, y, z, 1 if yaw == 0 else -1, depth))
    return shapes, stands


def check_floor(shapes, stands, z, start):
    # Rasterise walkable slabs, then remove collision envelopes. Round outward for obstacles.
    def span(a, b):
        return range(math.ceil(a/STEP)*STEP, math.floor(b/STEP)*STEP + STEP, STEP)

    free = {(x, y) for a,b,c,d,e,f in shapes if f == z and (z == 4 or c == 340)
            for x in span(max(-1735, a), min(1735, d)) for y in span(max(-985, b), min(985, e))}
    for a,b,c,d,e,f in shapes:
        if c >= z + HEIGHT or f <= z:
            continue
        for x in span(a-RADIUS, d+RADIUS):
            margin = math.sqrt(RADIUS**2 - max(a-x, 0, x-d)**2)
            for y in span(b-margin, e+margin):
                free.discard((x,y))
    assert start in free
    visited = {start}
    queue = deque([start])
    while queue:
        x,y = queue.popleft()
        for p in ((x+STEP,y), (x-STEP,y), (x,y+STEP), (x,y-STEP)):
            if p in free and p not in visited:
                visited.add(p)
                queue.append(p)
    for x,y,base,sign,depth in stands:
        if z == base:
            assert any((round((x+sign*dx)/STEP)*STEP, round(y/STEP)*STEP) in visited
                       for dx in range(math.ceil(depth/2)+45, 141, STEP)), (x,y,z)
    route = [(0,-965),(0,45)] if z == 4 else [(0,900),(375,900),(375,0),(1460,0),(1460,285),(1585,285)]
    for (x,y),(u,v) in zip(route, route[1:]):
        assert all((a,b) in visited for a in span(x,u) for b in span(min(y,v),max(y,v))), (x,y,u,v)
    print(f"PASS floor {z} cm, {sum(s[2]==z for s in stands)} reachable fixtures")


def check_stairs(shapes):
    stairs = sorted(q for q in shapes if q[0] == -170 and q[3] == 170 and q[2] == 4)
    assert len(stairs) == 20
    for i, (_,y,_,_,end,top) in enumerate(stairs):
        assert y == 100+34*i and end == y+34 and top == 4+18*(i+1)
    upper = next(q for q in shapes if q[1] == 780 and q[2] == 340 and q[5] == 364)
    for x in (-110,0,110):
        for y in range(0,921):
            z = max([4] + [f-RADIUS+math.sqrt(RADIUS**2-dy**2) for _,b,_,_,e,f in stairs + [upper]
                           if (dy := max(0,b-y,y-e)) < RADIUS])
            for a,b,c,d,e,f in shapes:
                if f <= z or c >= z+HEIGHT or math.hypot(max(0,a-x,x-d), max(0,b-y,y-e)) > RADIUS:
                    continue
                assert (a,b,c,d,e,f) in stairs + [upper], (x,y,z,a,b,c,d,e,f)
        assert z == 364
    print("PASS 3.40 m staircase, 20 rises, 3 paths")


if __name__ == "__main__":
    room = load("cedar_estate_room", "Interior/interior.py")
    shell = load("cedar_shell", "Exterior/cedar_shell.py")
    check_tables(room)
    walls = [*room.solids(), *shell.solids("Exterior")]
    shapes, stands = fittings(room, [tuple(wall) for wall in walls])
    check_floor(shapes, stands, 4, (0,-965))
    check_floor(shapes, stands, 364, (0,900))
    check_stairs(shapes)
