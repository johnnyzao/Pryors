"""Static and model checks for Porto's six location-specific credentials."""
from collections import Counter
import re
from itertools import product

from porto_loot_plan import SIM, GAME, ROOT
from porto_loot_finds import PLAN

KEYS = {code: 181+i for i, code in enumerate(PLAN)}
BY_ITEM = {kind: KEYS[code] for code, (rare, common, _) in PLAN.items() for kind in (rare, common)}
BY_ITEM[187] = 186


def check_keys(log, guest, active, picked):
    """Match the actual withdrawn ID to the authority placement and the remote lock caption."""
    placements = [tuple(map(int, row)) for row in re.findall(
        r"PORTO_LOOT key=(\d+) id=(\d+) house=(\d+) drawer=(\d+)", log)]
    assert len({uid for _, uid, _, _ in placements}) == len(placements), "Duplicate credential IDs"
    assert all(uid > 0 and ((home < 6 and drawer < 2) or (6 <= home < 9 and drawer == 2))
               for _, uid, home, drawer in placements)
    assert all(any(k == KEYS[code] and home < 6 for k, _, home, _ in placements) for code in active)
    assert Counter(row[0] for row in placements) == Counter({KEYS[code]: 2 for code in active}), placements
    if len({row[2] for row in placements if row[2] < 6}) == 6 and len(active) == 6:
        assert len({row[2] for row in placements[:6]}) == 6, "First round concentrated in one home"
    opened = re.findall(r"PORTO_LOOT unlocked=(\d+)", log)
    used = re.findall(r"PORTO_LOOT consumed=(\d+) remaining=0", log)
    found = [tuple(map(int, row)) for row in re.findall(
        r"PORTO_LOOT acquired=(\d+) id=(\d+) house=(\d+) drawer=(\d+) denied=1", log)]
    remote = re.findall(r"PORTO_LOOT remote_locked=(\d+)", guest)
    required = BY_ITEM.get(picked)
    assert opened == used == remote == ([str(required)] if required else []), (opened, used, remote)
    if required:
        assert len(found) == 1 and found[0] in placements and found[0][0] == required, found
    else:
        assert not found
    if picked in (169, 187):
        sibling = 187 if picked == 169 else 169
        assert log.count(f"PORTO_LOOT pair first={picked} second={sibling} full=1 shared=1") == 1
    assert "PORTO_LOOT probe failed" not in log + guest


def check():
    header = (SIM / "PryorsPortoFinds.h").read_text("utf8").split("namespace PryorsPortoKeys", 1)[1]
    portuguese = (GAME.parent / "Core/PryorsPortuguese.inl").read_text("utf8")
    keys = re.findall(r'\{(18[1-6]),(\d+),TEXT\("([^"]+)"\),TEXT\("([^"]+)"\),TEXT\("([^"]+)"\)\}', header)
    assert {f"PortoStock{int(site):02}": int(kind) for kind, site, *_ in keys} == KEYS
    assert len(keys) == 6 and all(name in portuguese for _, _, *labels in keys for name in labels)
    stock = (SIM / "PryorsPortoKeys.inl").read_text("utf8")
    for guard in ("NM_Client", "Home->SiteId>=6", "FurnitureIndex>1", ".RequiredItem",
                  "Home->LootCycle==Slot.Cycle", "AddEventLoot", "Slot.Id==Id", "Slot.Box.Get()==&Box"):
        assert guard in stock, guard
    access = (GAME / "PryorsFieldInventory.cpp").read_text("utf8")
    phase = access.split("void APryorsPlayerController::AdvanceShelf()", 1)[1].split(
        "void APryorsPlayerController::ServerFieldMove_Implementation", 1)[0]
    assert "!bShelfQuiet || !PryorsFieldGrid::Units(FieldPack,Display->RequiredKey)" in access
    steps = ["KeyIndex==INDEX_NONE", "ServerFieldMove_Implementation(", "!Find(Shelf->Stock,Id) && Find(FieldPack,Id)",
             "Remove(FieldPack,KeyId)", "Reserves->UnlockReserve(Required)"]
    assert [phase.index(step) for step in steps] == sorted(phase.index(step) for step in steps)
    assert "Reserves->ClaimKey(*Box,SourceId)" in access
    assert "PryorsPortoKeys::Find(Id)" in (ROOT / "Source/Pryors/UI/PryorsAdminTree.cpp").read_text("utf8")

    # Independent state model for every subset of open locations and non-vacant houses.
    for enabled in range(64):
        active = [key for bit, key in enumerate(KEYS.values()) if enabled & 1 << bit]
        for mask in range(64):
            homes = [i for i in range(6) if mask & 1 << i]
            placed = []
            if homes:
                for kind in active*2:
                    def score(choice):
                        h, d = choice
                        return sum(16 + int(box == d) + 1000*(key == kind)
                                   for key, home, box in placed if home == h)
                    home, drawer = min(product(homes, range(2)), key=score)
                    placed.append((kind, home, drawer))
            assert Counter(row[0] for row in placed) == Counter(active*2 if homes else [])
            assert len({h for _, h, _ in placed[:len(active)]}) == min(len(active), len(homes))
            if len(homes) >= 2:
                assert len({(k, h) for k, h, _ in placed}) == len(placed)

    # These are examples of expected host and guest diagnostics, not Unreal results.
    for picked, credential in BY_ITEM.items():
        site = next(code for code, key in KEYS.items() if key == credential)
        sibling = 187 if picked == 169 else 169
        log = (f"PORTO_LOOT key={credential} id=41 house=0 drawer=0\n"
               f"PORTO_LOOT key={credential} id=42 house=2 drawer=1\n"
               f"PORTO_LOOT acquired={credential} id=41 house=0 drawer=0 denied=1\n"
               f"PORTO_LOOT unlocked={credential}\nPORTO_LOOT consumed={credential} remaining=0\n"
               f"PORTO_LOOT pair first={picked} second={sibling} full=1 shared=1")
        remote = f"PORTO_LOOT remote_locked={credential}"
        check_keys(log, remote, [site], picked)
        route = log.replace("house=2 drawer=1", "house=7 drawer=2")
        check_keys(route, remote, [site], picked)
        for bad in [route.replace("house=7 drawer=2", "house=7 drawer=1"),
                    route.replace("house=0 drawer=0", "house=6 drawer=2"),
                    log.replace("id=42", "id=41"), log.replace("house=2", "house=9"),
                    log.replace("denied=1", "denied=0"), log.replace("remaining=0", "remaining=1"),
                    log+f"\nPORTO_LOOT unlocked={credential}"]:
            try:
                check_keys(bad, remote, [site], picked)
            except AssertionError:
                continue
            raise AssertionError("Invalid credential log accepted")
    print("PASS six credentials, 4,096 location and home subsets, 26 transfer traces, 91 invalid samples")


if __name__ == "__main__":
    check()
