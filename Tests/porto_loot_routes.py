"""Verify the Porto planning sheet and measure route access without the engine."""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STARTS = {"House01", "House02", "House03", "House06", "Street01", "Street07"}


def check():
    with (ROOT / "Docs/PortoLoot.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    records = {row["Ref"]: row for row in rows}
    keys = {ref: row for ref, row in records.items() if row["Use"] == "Unlock"}
    assert len(rows) == len(records) == len({row["Name"].casefold() for row in rows}) == 60
    assert len({key["Destination"] for key in keys.values()}) == len(keys) == 24
    paths = {}
    for ref, row in records.items():
        assert 0 < int(row["ChancePct"]) <= 100 and row["Placement"]
        assert row["Rank"] in {"Uncommon", "Epic", "Legendary", "Mythic"}
        assert min(int(row[k]) for k in ("Width", "Height")) > 0
        if ref in keys:
            assert row["Width"] == row["Height"] == "1" and row["Destination"]
            assert int(row["BaseCr"]) == 0
        else:
            assert int(row["BaseCr"]) > 0
        if row["Use"] == "Lead":
            assert keys[row["Destination"]]["Source"] == row["Source"]
        chain = [ref]
        source = row["Source"]
        while source not in STARTS:
            assert source in keys and source not in chain, (chain, source)
            chain.append(source)
            source = keys[source]["Source"]
        paths[ref] = chain

    rng = random.Random(310012)
    counts = dict.fromkeys(keys, 0)
    starts = {key: 0 for key in paths["C06"][1:]}
    for _ in range(10000):
        found = {ref for ref, row in records.items() if rng.randrange(100) < int(row["ChancePct"])}
        for ref in keys:
            counts[ref] += all(step in found for step in paths[ref])
        for key in starts:
            steps = paths["C06"][:paths["C06"].index(key)]
            starts[key] += all(step in found for step in steps)
    assert counts["C06"] <= starts["B01"] <= starts["R10"] <= starts["C01"] <= starts["C02"]
    print("PASS 60 designs, 24 distinct locks, acyclic sources and matching document leads")
    print("Reachable per 10000 stocked cycles, without spares or carried keys", counts)
    print("Archive reachable with one previously extracted key", starts)


if __name__ == "__main__":
    check()
