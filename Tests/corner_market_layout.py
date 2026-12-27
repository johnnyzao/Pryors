"""Verify the village shop is traversable using the TestZone plan and collision sources."""
import json
import re
from collections import deque
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = root / "Source/Pryors"
shop = root / "Assets/Environments/CornerMarket"
plan = (src / "Visuals/PryorsTestTownPlan.inl").read_text(encoding="utf-8-sig")
probe = (src / "Tests/CornerMarket.inl").read_text(encoding="utf-8-sig")
sizes = re.findall(r"^\| (\d\d) \|.*?Interiors/(\w+)/",
                   (root / "Docs/Bay-Interiors-Inventory.md").read_text(encoding="utf-8"), re.M)
furniture = {int(i)-1: name for i, name in sizes}
map_x, map_y = -7500, -1100
blocks = []


def block(x, y, z, width, depth, height):
    if z - height / 2 < 200 and z + height / 2 > 4.01:
        blocks.append((x, y, width / 2, depth / 2))


for folder in ("Architecture", "Stock"):
    data = json.loads((shop / folder / "manifest.json").read_text(encoding="utf-8-sig"))
    for box in data["boxes"]:
        block(*box)

pieces = []
for line in re.findall(r"^TOWN_PIECE\((.*?)\)", plan, re.M):
    model, x, y, base, yaw = map(float, line.split(",")[:5])
    x, y = x - map_x, y - map_y
    if abs(x) > 600 or abs(y) > 450:
        continue
    name = furniture[model]
    pieces.append(name)
    item = root / "Assets/Environments/Interiors" / name / "boxes.json"
    width, depth, height = json.loads(item.read_text(encoding="utf-8-sig"))["size"]
    assert yaw % 90 == 0
    if yaw % 180 == 0:
        width, depth = depth, width
    block(x, y, base + height / 2, width, depth, height)
assert sorted(pieces) == sorted(["Counter", "CashRegister", "ATM", "ShopShelf", "ShopShelf", "Fridge"]), pieces


def clear(x, y):
    # 90 cm walking envelope, consistent with the town plan.
    return all(max(0, abs(x-a)-w)**2 + max(0, abs(y-b)-d)**2 >= 45**2 for a, b, w, d in blocks)


targets = {name: (int(x), int(y)) for name, x, y in re.findall(
    r'Arg==TEXT\("(\w+)"\)\)\s*\{ Spot=FVector\((-?\d+),(-?\d+),', probe)}
assert {"entry", "aisle", "return", "cold", "till", "atm", "fridge", "shelf", "shelf2"} <= targets.keys()
queue = deque([targets["entry"]])
visited = set()
while queue:
    x, y = queue.popleft()
    if (x, y) in visited or abs(x) > 580 or not -430 <= y <= 1100 or not clear(x, y):
        continue
    visited.add((x, y))
    queue.extend(((x+10, y), (x-10, y), (x, y+10), (x, y-10)))
for label, (a, b) in targets.items():
    assert clear(a, b) and any((x-a)**2 + (y-b)**2 <= 50 for x, y in visited), (label, a, b)
print("PASS village market. All", len(targets), "input positions connect across the 2 m doorway.")
