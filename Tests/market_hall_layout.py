"""Static clearance check for Market Hall. Run with python -B Tests/market_hall_layout.py.

Checks the local architecture and fixture plan, without loading Unreal. A reachable bay
is a necessary condition, not proof of targeting, replication or pickup in the game.
"""
from collections import Counter, deque
from itertools import combinations
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Assets/Environments/CornerMarket"
PLAN = ROOT / "Source/Pryors/Gameplay/Modes/Simulation/PryorsMarketPlan.h"
OUTPUT = ROOT / "output/corner-market-10/hall"
# Standing capsule radius 40 cm plus 5 cm clearance as in the other TestZone layout tests.
RADIUS, STEP = 45, 10
# Baseline quantities of loaded units and individual slot positions per unit.
BASELINE = {"Bay": (48, 64), "Cooler": (26, 64), "Window": (6, 32), "Fruit": (10, 27)}


def manifest(name):
    return json.loads((ASSETS / name / "manifest.json").read_text(encoding="utf-8-sig"))


def displays(plan):
    data = re.sub(r"//[^\n]*|/\*.*?\*/", "", plan, flags=re.S)
    array = re.search(r"\bDisplays\s*\[\s*\]\s*=\s*\{(.*?)\}\s*;", data, re.S)
    assert array, "Missing Displays[]"
    record = re.compile(r"\{\s*(\w+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\}")
    assert not record.sub("", array[1]).replace(",", "").strip(), "Unparsed fixture record"
    for model, x, y, yaw in record.findall(array[1]):
        assert model in BASELINE and int(yaw) % 90 == 0, (model, x, y, yaw)
        yield model, int(x), int(y), int(yaw)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside(box, room):
    return room[0] <= box[0] <= box[2] <= room[2] and room[1] <= box[1] <= box[3] <= room[3]


def reachable(bounds, obstacles, start):
    """Flood from the street on a 10 cm grid. Inflated rectangular corners are conservative."""
    x0, y0, x1, y1 = map(int, bounds)
    blocked = set()
    for a, b, c, d in obstacles:
        x = (int((a - RADIUS) // STEP) + 1) * STEP
        y = (int((b - RADIUS) // STEP) + 1) * STEP
        blocked.update((i, j) for i in range(x, int(c + RADIUS), STEP)
                       for j in range(y, int(d + RADIUS), STEP))
    assert start not in blocked, "Outside entry is blocked"
    visited = {start}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        for p in ((x+STEP, y), (x-STEP, y), (x, y+STEP), (x, y-STEP)):
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and p not in blocked and p not in visited:
                visited.add(p)
                queue.append(p)
    return visited


def aisles(fixtures):
    """Every occupied Bay row needs open lanes between facing displays and a crossing."""
    rows = sorted({y for name, _, y, _, _ in fixtures if name == "Bay"})
    widths = {}
    for y in rows:
        faces = sorted((box[0], box[2], yaw % 360) for model, _, _, yaw, box in fixtures
                       if model in ("Bay", "Cooler") and box[1] < y < box[3])
        gaps = [b[0]-a[1] for a, b in zip(faces, faces[1:]) if (a[2], b[2]) == (0, 180)]
        assert len(gaps) == 5 and min(gaps) >= 4*RADIUS, ("Two-way lane", y, gaps)
        widths[y] = gaps
    strips = sorted(set((box[1], box[3]) for name, _, _, _, box in fixtures if name == "Bay"))
    cross = [b[0]-a[1] for a, b in zip(strips, strips[1:]) if b[0] > a[1]]
    assert cross and max(cross) >= 4*RADIUS, ("Missing two-way cross aisle", cross)
    return widths, cross


def main():
    hall, pieces = manifest("Hall"), manifest("Displays")["pieces"]
    x0, x1, y0, y1, floor = hall["inner_floor_cm"]
    px0, px1, py0, py1, pavement = hall["pavement_cm"]
    left, right, inner, outer, sill, head = hall["entry_cm"]
    assert floor == pavement == sill == 4 and right-left >= 400 and head-sill >= 184
    assert y1 == inner and outer == py0
    assert hall["footprint_cm"] == [3600, 3000]
    walls = [(x-w/2, y-d/2, x+w/2, y+d/2) for x, y, z, w, d, h in hall["boxes"]
             if z-h/2 < floor+184 and z+h/2 > floor]
    # The glass leaves are stacked behind the front wall on either side of the door.
    walls.extend([(-340, 1457, left, inner), (right, 1457, 340, inner)])
    products = [piece["size_cm"] for name, piece in pieces.items() if name.startswith("SM_MarketGoods_")]
    assert len(products) >= 15, "Missing product geometry"
    max_width, max_depth, max_height = map(max, zip(*products))
    fixtures, targets = [], []
    counts, totals = Counter(), Counter()
    occupied = set()
    for index, (model, x, y, yaw) in enumerate(displays(PLAN.read_text(encoding="utf-8-sig"))):
        item = pieces["SM_Market" + model]
        (cx, cy, cz, width, depth, height), = item["boxes"]
        assert (cx, cy, cz) == (0, 0, height/2), ("Base pivot", model)
        assert width > 0 and depth > 0 and 0 < height < hall["clear_ceiling_cm"]-floor
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[(yaw // 90) % 4]
        a, b = (width/2, depth/2) if c else (depth/2, width/2)
        box = (x-a, y-b, x+a, y+b)
        outside = model == "Fruit" and y > outer
        room = (px0, py0, px1, py1) if outside else (x0, y0, x1, y1)
        assert inside(box, room), ("Unsupported display", index, model, box)
        assert not any(overlap(box, wall) for wall in walls), ("Wall or door", index, box)
        if model == "Window":
            assert s == -1 and any(lo <= box[0] < box[2] <= hi for lo, hi in hall["display_bays_cm"])
        fixtures.append((model, x, y, yaw, box))
        counts[model] += 1
        slots = item["slots_cm"]
        assert len(slots) == BASELINE[model][1], ("Missing slots", model, len(slots))
        totals[model] += len(slots)
        for slot, (u, v, z) in enumerate(slots):
            assert abs(u)+max_width/2 <= width/2 and abs(v)+max_depth/2 <= depth/2, (model, slot, u, v)
            assert 0 < z <= height and floor+z+max_height < hall["clear_ceiling_cm"], (model, slot, z)
            pos = (x + c*u - s*v, y + s*u + c*v, floor+z)
            assert pos not in occupied, ("Clashing slot", pos)
            occupied.add(pos)
            # Stand squarely in front of this lane, including the back row behind a front product.
            forward = width/2 + RADIUS + STEP
            target = (round((x+c*forward-s*v)/STEP)*STEP, round((y+s*forward+c*v)/STEP)*STEP)
            targets.append((index, slot, pos, target))
    for model, (minimum, _) in BASELINE.items():
        assert counts[model] >= minimum, ("Display removed", model, counts[model], minimum)
    for a, b in combinations(fixtures, 2):
        assert not overlap(a[4], b[4]), ("Overlapping displays", a, b)
    lanes, cross = aisles(fixtures)
    # Resolve the three counter bodies and both ATMs from the actual town placements.
    town = (ROOT / "Source/Pryors/Visuals/PryorsTestTown.cpp").read_text(encoding="utf-8-sig")
    furniture = [(int(m), -10600-int(x), 13200-int(y), int(z), int(yaw))
                 for m, x, y, z, yaw in re.findall(
                     r"\{(36|13|9),FVector\((-?\d+),(-?\d+),(\d+)\),(-?\d+),EStock::Default\}", town)
                 if abs(int(x)+10600) < 1800 and abs(int(y)-13200) < 1500]
    assert Counter(f[0] for f in furniture) == {36: 3, 13: 2, 9: 3}, furniture
    counters = []
    for model, x, y, z, yaw in furniture:
        if model == 9:
            assert (36, x, y-40, z-105, yaw) in furniture, ("Unsupported till", x, y)
            continue
        half = 90 if model == 36 else 36
        box = (x-34, y-half, x+34, y+half)
        assert not any(overlap(box, b) for b in walls+counters+[f[4] for f in fixtures]), box
        counters.append(box)
    visited = reachable((x0, y0, x1, py1), walls + counters + [row[4] for row in fixtures], (0, outer+70))
    assert all((x-140, y+40) in visited for m, x, y, z, yaw in furniture if m == 36)
    assert all((x+140, y) in visited for m, x, y, z, yaw in furniture if m == 13)
    assert all((0, y) in visited for y in range(inner-100, outer+70, STEP)), "Blocked entry"
    unreachable = [entry for entry in targets if entry[3] not in visited]
    assert not unreachable, ("Unavailable approach", len(unreachable), unreachable[:4])
    result = {"displays": counts, "slots": totals, "distinct_positions": len(occupied),
              "reachable_approaches": len({t[3] for t in targets}),
              "passage_diameter_cm": 2*RADIUS, "door_clearance_cm": right-left,
              "longitudinal_aisles_cm": lanes, "cross_aisles_cm": cross}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "layout.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(f"PASS Market Hall: {len(fixtures)} displays, {len(occupied)} unique slot positions, "
          f"{result['reachable_approaches']} reachable lane approaches, "
          f"narrowest long aisle {min(map(min, lanes.values()))} cm, cross aisles {cross} cm.")


if __name__ == "__main__":
    main()
