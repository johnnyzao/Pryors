"""Check the Porto tabletop plan independently of the editor and network tests."""
from collections import Counter, defaultdict
from itertools import combinations
from math import dist, isfinite
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Source/Pryors/Gameplay"
SIM = GAME / "Modes/Simulation"
ORIGINAL = frozenset(
    "H1 Site01 H2 H3 M1 Site05 K1 K2 G1 L1 Site26 Fabric E1 Pawn Hospital J1 Warehouse Police Bank "
    "K3 A1 C1 C2 D1 D2 E2 F1 F2 J2 N1 T1 T2 T3 W1 W2".split()
)
LANDMARKS = frozenset(f"PortoStock{site:02}" for site in (5, 10, 11, 18, 22, 23))
TABLES = frozenset("Site01 Site05 Site26 Fabric Pawn Warehouse Police Bank".split())
SPREAD = frozenset({"PortoStock11", "PortoStock22", "PortoStock23"})
MARKET = "PortoStock10"


def targets(log, sites):
    """Keep the original site key for table one, then visit each additional table."""
    counts = Counter(re.findall(r"PORTO_LOOT table=(\w+) floor=", log))
    return sites | {f"{code}_{n}" for code, count in counts.items() for n in range(2, count+1)}


def check_coverage(log, require_landmarks=False, require_spread=False):
    """Verify one authority pass, including the marker-free and partial maps."""
    bays = re.findall(r"PORTO_LOOT landmark=(\w+) bays=(\d+)(?: limit=(\d+))?", log)
    active = {code for code, _, _ in bays}
    assert len(bays) == len(active) and active <= LANDMARKS, bays
    if require_landmarks or require_spread:
        assert active == LANDMARKS, f"Missing markers for {sorted(LANDMARKS - active)}"
    expected_tables = Counter({code: 1 for code in TABLES})
    for code, count, limit in bays:
        n = int(count)
        assert n >= 3, (code, n)
        # Archived builds without limit logged only one successful bay per landmark.
        assert limit or not require_spread, f"Missing spread diagnostic at {code}"
        wanted = int(limit or 1)
        if code == MARKET:
            assert wanted == 1 or wanted == n == 4, (code, n, wanted)
            assert not require_spread or wanted == 4, "Expected four tables across both market floors"
        else:
            assert wanted == (n if code in SPREAD and limit else 1), (code, n, wanted)
        expected_tables[code] = wanted
    expected = ORIGINAL | active
    rows = re.findall(r"PORTO_LOOT site=(\w+) supports=(\d+)", log)
    stock = {code: int(n) for code, n in rows}
    assert len(rows) == len(stock), "Repeated site in authority stock pass"
    assert stock.keys() == expected, sorted(expected ^ stock.keys())
    assert all(stock.values()), f"Unstocked sites: {sorted(k for k, v in stock.items() if not v)}"
    assert all(stock[code] == 3 * expected_tables[code] for code in active), stock
    totals = re.findall(r"PORTO_LOOT covered=(\d+) sites=(\d+) supports=(\d+) actual=(\d+)", log)
    checks = re.findall(r"PORTO_LOOT tables=(\d+) ids=(\d+)", log)
    assert len(totals) == len(checks) == 1, (totals, checks)
    covered, sites, supports, actual = map(int, totals[0])
    tables, ids = map(int, checks[0])
    assert covered == sites == len(expected), totals
    placed = re.findall(r"PORTO_LOOT table=(\w+) floor=", log)
    assert Counter(placed) == expected_tables and tables == len(placed), placed
    positions = defaultdict(list)
    pattern = (r"PORTO_LOOT table=(PortoStock\d+) floor=X=(\S+) Y=(\S+) Z=(\S+) "
               r"yaw=(\S+) number=(\d+) items=(\d+)")
    for code, x, y, z, yaw, number, units in re.findall(pattern, log):
        point = tuple(map(float, (x, y, z)))
        assert all(map(isfinite, (*point, float(yaw))))
        assert int(number) == len(positions[code])+1 and int(units) == 3, (code, number, units)
        assert all(dist(point, p) > 60 for p in positions[code]), (code, point)
        positions[code].append(point)
    for code, _, limit in bays:
        if limit:
            assert len(positions[code]) == expected_tables[code], (code, positions[code])
    if expected_tables[MARKET] == 4:
        low, low2, high, high2 = sorted(p[2] for p in positions[MARKET])
        assert low2-low <= 2 and high2-high <= 2 and high-low2 > 200, positions[MARKET]
    assert sum(stock.values()) == supports == actual == ids, "Missing or duplicated replicated stock"
    return expected


def check_spread():
    """Simulate authority diagnostics for legacy, partial and multi-storey levels."""
    def example(markers):
        lines = []
        total = tables = 0
        for code in sorted(ORIGINAL | markers.keys()):
            count = 1
            if code in markers:
                n, count = markers[code]
                lines.append(f"PORTO_LOOT landmark={code} bays={n} limit={count}")
            if code in TABLES or code in markers:
                for i in range(count):
                    height = 619.2 if code == MARKET and i in (1, 2) else 0
                    lines.append(f"PORTO_LOOT table={code} floor=X={i*450} Y=0 Z={height} "
                                 f"yaw=0 number={i+1} items=3")
                tables += count
            total += count*3
            lines.append(f"PORTO_LOOT site={code} supports={count*3}")
        sites = len(ORIGINAL)+len(markers)
        lines.append(f"PORTO_LOOT tables={tables} ids={total}")
        lines.append(f"PORTO_LOOT covered={sites} sites={sites} supports={total} actual={total}")
        return "\n".join(lines)

    assert check_coverage(example({})) == ORIGINAL
    assert check_coverage(example({MARKET: (4,1)})) == ORIGINAL | {MARKET}
    markers = {MARKET: (4,4), "PortoStock05": (3,1), "PortoStock11": (4,4),
               "PortoStock18": (4,1), "PortoStock22": (4,4), "PortoStock23": (3,3)}
    log = example(markers)
    sites = check_coverage(log, require_spread=True)
    visits = targets(log, sites)
    assert len(sites) == 41 and len(visits) == 52
    assert {MARKET, *(f"{MARKET}_{i}" for i in (2,3,4))} <= visits
    assert "PortoStock18_2" not in visits
    invalid = [
        example({**markers, MARKET: (4,1)}),
        example({**markers, "PortoStock18": (4,4)}),
        example({**markers, "PortoStock23": (3,1)}),
        log.replace("Z=619.2", "Z=0"),
        log.replace("Z=619.2", "Z=0", 1),
        log.replace("X=900", "X=450"),
        log.replace("number=2", "number=1"),
        log.replace("items=3", "items=2"),
        log.replace("ids=156", "ids=155"),
        log + "\n" + log,
    ]
    for i, bad in enumerate(invalid):
        try:
            check_coverage(bad, require_spread=True)
        except AssertionError:
            continue
        raise AssertionError(f"Incorrect spread accepted in sample {i}")
    print(f"PASS legacy, partial and 52-view coverage, {len(invalid)} invalid cases rejected")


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
    assert sites.keys() == ORIGINAL and len(sites) == len(interiors) + len(expected) == 35
    for code, points in sites.items():
        assert len(points) >= 3 and len({p[1] for p in points}) >= 2, code
        assert len({p[2] for p in points}) == 1, code
        for a, b in combinations(points, 2):
            assert dist(a[0], b[0]) >= 36, (code, a, b)
    assert sum(kinds.values()) == 120
    assert {code for code, points in sites.items() if points[0][2]} == TABLES
    raw = (SIM / "PryorsPortoLandmarkLoot.inl").read_text(encoding="utf8")
    references = re.findall(r'\{TEXT\("(PortoStock\d+)"\),(\d+),ELayout::(\w+)', raw)
    modes = {code: mode for code, number, mode in references if int(code[-2:]) == int(number)}
    assert len(references) == len(LANDMARKS)
    assert modes == {code: "BothFloors" if code == MARKET else "All" if code in SPREAD else "Alternatives"
                     for code in LANDMARKS}, modes
    assert "Site.Assortment" not in raw
    print(f"PASS {len(sites)} interiors, {sum(kinds.values())} candidates, {dict(kinds)}")
    print(f"PASS {len(references)} independent landmark assortments")
    check_spread()


if __name__ == "__main__":
    check()
