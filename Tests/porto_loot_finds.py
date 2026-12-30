"""Verify landmark inventory definitions, probabilities and authority diagnostics."""
from collections import Counter, defaultdict
import re

from porto_loot_plan import SIM, GAME, ROOT

# Site, rare item, regular item, successful outcomes out of 10,000.
PLAN = {f"PortoStock{site:02}": (rare, regular, odds) for site, rare, regular, odds in [
    (5, 170, 176, 400), (10, 171, 177, 800), (11, 172, 178, 300),
    (18, 173, 179, 700), (22, 174, 180, 300), (23, 169, 175, 100),
]}


def check_draws(log, active):
    draws = re.findall(r"PORTO_LOOT roll=(\w+) draw=(\d+) rare=(\d+)", log)
    assert Counter(row[0] for row in draws) == Counter(active), "Expected one server draw per active site"
    stock = defaultdict(list)
    for code, number, item in re.findall(r"PORTO_LOOT placed=(\w+) number=(\d+) kind=(\d+)", log):
        assert code in active, code
        stock[code, int(number)].append(int(item))
    tables = Counter(re.findall(r"PORTO_LOOT table=(PortoStock\d+) floor=", log))
    assert set(stock) == {(code, i+1) for code, n in tables.items() for i in range(n)}
    for (code, number), kinds in stock.items():
        assert len(kinds) == len(set(kinds)) == 3, (code, number, kinds)
    for code, roll, result in draws:
        rare, common, odds = PLAN[code]
        assert 0 <= int(roll) < 10000 and int(result) == (rare if int(roll) < odds else 0), (code, roll, result)
        actual = Counter(kind for (site, _), kinds in stock.items() if site == code
                         for kind in kinds if 169 <= kind <= 180 or kind == 187)
        expected = Counter({common: 1, rare: int(int(result) == rare)})
        if int(result) == 169:
            expected[187] = 1
            assert any(169 in kinds and 187 in kinds for kinds in stock.values())
        assert actual == expected, (code, actual)
        if code == "PortoStock10" and tables[code] == 4 and int(result):
            floor = {int(n): float(z) for z, n in re.findall(
                r"PORTO_LOOT table=PortoStock10 floor=X=\S+ Y=\S+ Z=(\S+) yaw=\S+ number=(\d+)", log)}
            assert any(rare in stock[code, n] and z >= max(floor.values())-2 for n, z in floor.items())


def check():
    header = (SIM / "PryorsPortoFinds.h").read_text("utf8")
    raw = (SIM / "PryorsPortoLandmarkLoot.inl").read_text("utf8")
    models = (SIM / "PryorsValuables.cpp").read_text("utf8")
    portuguese = (GAME.parent / "Core/PryorsPortuguese.inl").read_text("utf8")
    ids = {key: int(n) for key, n in re.findall(r"(\w+)=(1[678]\d)\b", header)}
    rows = re.findall(r'\{(\w+),(\d+),TEXT\("([^"]+)"\),(\d+),(\d+),(\d+),(\d+),(\d+)\}', header)
    assert [ids[row[0]] for row in rows] == [*range(169, 181), 187]
    assert raw.count("FMath::RandRange(0,9999)") == 1
    assert "Item.Site==Site && Roll>=0 && Roll<Item.PerTenThousand" in header
    assert "if (bStocked || World.GetNetMode()==NM_Client" in (SIM / "PryorsPortoLoot.cpp").read_text("utf8")
    for key, number, name, rank, width, height, price, odds in rows:
        site = f"PortoStock{int(number):02}"
        rare, common, threshold = PLAN[site]
        if ids[key] == 187:
            assert rank == "5" and name == "Porto European Cup 2004" and number == "23" and odds == "0"
            assert name in portuguese and "Finds::Cup2004" in raw and "case Finds::Cup2004:" in models
            continue
        assert ids[key] == (rare if int(odds) else common)
        assert int(odds) in (0, threshold) and name in portuguese
        assert int(width)*int(height) <= 2 and int(price) > 0
        assert f"case Finds::{key}:" in models
        if ids[key] == 169:
            assert name == "Porto European Cup 1987" and int(rank) == 5 and int(odds) == 100
        if int(odds):
            assert sum(roll < int(odds) for roll in range(10000)) == threshold
        else:
            plan = raw.split(f'TEXT("{site}")', 1)[1].split("}},{}", 1)[0]
            assert f"Finds::{key}" in plan and raw.count(f"Finds::{key}") == 1
    for path in re.findall(r'TEXT\("/Game/(Pryors/[^"]+)"\)', models):
        if "%" not in path and "/SM_" in path and not path.endswith("_"):
            assert (ROOT / "Content" / (path.split(".")[0]+".uasset")).is_file(), path
    for roll in (0, 99, 100, 299, 300, 399, 400, 699, 700, 799, 800, 9999):
        lines = []
        for code, (rare, common, odds) in PLAN.items():
            result = rare if roll < odds else 0
            lines += [f"PORTO_LOOT roll={code} draw={roll} rare={result}", f"PORTO_LOOT table={code} floor=X=0"]
            second = 187 if result == 169 else 115
            lines.extend(f"PORTO_LOOT placed={code} number=1 kind={i}" for i in (common, second, result or 116))
        log = "\n".join(lines)
        check_draws(log, set(PLAN))
        for bad in [log+"\n"+lines[0], log.replace("kind=176", "kind=169"),
                    log.replace("kind=175", "kind=176"), log.replace("kind=115", "kind=175")]:
            try:
                check_draws(bad, set(PLAN))
            except AssertionError:
                continue
            raise AssertionError("Rejected stock was accepted")
    print("PASS 13 persistent items, six thresholds, 60,000 outcomes and 48 invalid log samples")


if __name__ == "__main__":
    check()
