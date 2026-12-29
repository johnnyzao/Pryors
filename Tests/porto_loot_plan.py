"""Check the Porto tabletop plan independently of the editor and network tests."""
from collections import Counter, defaultdict
from itertools import combinations
from math import dist
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Source/Pryors/Gameplay"
SIM = GAME / "Modes/Simulation"


def check():
    twin = (GAME / "PryorsTwinData.h").read_text(encoding="utf8")
    city = twin.split("TwinSites[]={", 1)[1].split("};", 1)[0]
    interiors = {int(i) for i, label in re.findall(r"\{(\d+),.*?// (.+)", city) if "ATM" not in label}
    heists = (SIM / "PryorsPortoSiteLoot.inl").read_text(encoding="utf8")
    extra = (SIM / "PryorsPortoExtraLoot.inl").read_text(encoding="utf8")
    assert set(map(int, re.findall(r"Site\(&World,(\d+),", heists))) == interiors
    expected = set("K3 A1 C1 C2 D1 D2 E2 F1 F2 J2 N1 T1 T2 T3 W1 W2".split())
    assert set(re.findall(r'Add\(TEXT\("(\w+)"', extra)) == expected
    models = {
        "Phone": "Electronics/SM_Product_phone", "Medicine": "Interiors/SM_ShelfGoods_Carton",
        "Perfume": "Interiors/SM_ShelfGoods_Perfume", "Bottle": "Interiors/SM_ShelfGoods_Wine",
        "Camera": "Interiors/SM_HouseCamera", "Tobacco": "Interiors/SM_ShelfGoods_Tin",
        "MedicKit": "../Equipment/MedicKit/SM_MedicKit_Closed",
    }
    assets = ROOT / "Content/Pryors/Environments"
    for mesh in [*models.values(), "Interiors/SM_Table"]:
        assert (assets / (mesh + ".uasset")).is_file(), mesh
    sites = defaultdict(list)
    kinds = Counter()
    for line in (heists + "\n" + extra).splitlines():
        if not line.strip().startswith("Add"):
            continue
        code, coords, kind = re.search(r'TEXT\("(\w+)"\).*FVector\(([^)]+)\),\s*(\w+)\);', line).groups()
        assert kind in models, line
        kinds[kind] += 1
        sites[code].append((tuple(map(float, coords.split(","))), kind, "AddTable(" in line))
    assert len(sites) == len(interiors) + len(expected) == 35
    for code, points in sites.items():
        assert len(points) >= 3 and len({p[1] for p in points}) >= 2, code
        assert len({p[2] for p in points}) == 1, code
        for a, b in combinations(points, 2):
            assert dist(a[0], b[0]) >= 36, (code, a, b)
    print(f"PASS {len(sites)} interiors, {sum(kinds.values())} candidates, {dict(kinds)}")


if __name__ == "__main__":
    check()
