"""Walk the Development map collision plan, with a 90 cm player clearance, from the street to every fixture."""
from collections import Counter, deque
import json
import math
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
SHOP = ROOT / "Assets/Environments/Pharmacy/Hall"
MODELS = {0: "DrawerChest", 9: "CashRegister", 10: "ShopShelf", 11: "GlassCase",
          15: "FilingCabinet", 17: "PharmacyCabinet", 18: "NursingCart", 36: "Counter"}


def test_walk():
    src = ROOT / "Source/Pryors/Visuals"
    assert (src / "PryorsTestTownPlan.inl").read_text().count('#include "PharmacyHall.inl"') == 1
    plan = (src / "PharmacyHall.inl").read_text().splitlines()
    assert plan == list(runpy.run_path(str(SHOP / "plan.py"))["lines"]())
    assert plan.count("TOWN_MODEL(Pharmacy,SM_PharmacyHall,10000,12800,0,3000,2700,960,1)") == 1
    assert sum("EStock::Dispensary" in line for line in plan) == 88
    assert sum("TOWN_LAMP(" in line for line in plan) == 25
    boxes = [b for b in json.loads((SHOP / "boxes.json").read_text()) if b[2] < 190 and b[5] > 5]
    targets = []
    fixtures = json.loads((SHOP / "inside/fixtures.json").read_text())
    assert Counter(f["model"] for f in fixtures) == {0: 4, 9: 5, 10: 24, 11: 24, 15: 4, 17: 20, 18: 2, 36: 5}
    for fixture in fixtures:
        model, yaw = fixture["model"], fixture["yaw"]
        family = MODELS[model]
        x, y, z = (round(fixture[axis] * scale, 1) for axis, scale in zip("xyz", (-100, 100, 100)))
        assert f"TOWN_PIECE({model},{10000+x:.1f},{12800+y:.1f},{z:.1f},{yaw},EStock::Dispensary)" in plan
        dims = SHOP.parents[1] / "Interiors" / family / "boxes.json"
        width, depth, height = json.loads(dims.read_text())["size"]
        assert yaw % 90 == 0
        w, d = (depth, width) if yaw % 180 == 0 else (width, depth)
        q = [x-w/2, y-d/2, z, x+w/2, y+d/2, z+height]
        for b in boxes:
            overlap = min(min(q[t+3], b[t+3]) - max(q[t], b[t]) for t in range(3))
            assert overlap <= .5, (family, q, b)
        boxes.append(q)
        angle = math.radians(yaw)
        targets.append((family, x+math.cos(angle)*(depth/2+74), y+math.sin(angle)*(depth/2+74)))

    # Rasterise only the swept areas of the fixtures, then walk in from the review spawn.
    blocked = set()
    for a, b, _, d, e, _ in boxes:
        for x in range(math.floor((a-45)/5)*5, math.ceil(d+46), 5):
            for y in range(math.floor((b-45)/5)*5, math.ceil(e+46), 5):
                if max(a-x, 0, x-d)**2 + max(b-y, 0, y-e)**2 < 45**2:
                    blocked.add((x, y))
    queue = deque([(255, -2370)])
    seen = set(queue)
    while queue:
        a, b = queue.popleft()
        for x, y in ((a+5, b), (a-5, b), (a, b+5), (a, b-5)):
            if -1490 < x < 1490 and -2450 < y < 1340 and (x, y) not in seen and (x, y) not in blocked:
                seen.add((x, y))
                queue.append((x, y))
    for family, x, y in targets:
        assert (round(x/5)*5, round(y/5)*5) in seen, (family, x, y)
    for x in (-130, 0, 130):
        assert all((x, y) in seen for y in range(-1500, 1220, 5)), x
    for side in (-1, 1):
        for x, y in [(800, -1190), (850, -800), (820, 240), (1200, 845), (720, 1090)]:
            assert (side*x, y) in seen, (side*x, y)
    print("PASS 810 m2, entry, main aisle, both rear bays and all 88 fixtures reachable at 90 cm clearance")


if __name__ == "__main__":
    test_walk()
