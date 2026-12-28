"""Loot of the TestZone town: every kind is real and has a picture, every set fits, and no rarity depends on luck.

python Tests/town_loot.py
Prints the sets of PryorsTownLootRules.h with Tests/TownLoot.cpp and compares them with the sizes, rarities and stacks
in PryorsFieldGrid.cpp, the pieces in PryorsTestTownPlan.inl and the pictures in Content. Add --list to see every set.
"""
import re
import subprocess
import sys
import tempfile
from collections import Counter
from loot_reveal import ROOT, SHELVES, compiler

SOURCE = ROOT / "Source/Pryors"
RANKS = {"Uncommon": 1, "Epic": 3, "Legendary": 4, "Mythic": 5}
EVERY = set(RANKS.values())
WEAPONS = range(32, 41)
CASH_MACHINE = 13
# Kinds with a model of their own on a board (PryorsLootGesture::Model) that fit in one hand.
ON_BOARDS = {18, 19, 20, 21, 67, 70, 71, 72, 75, 112, 113, 114, 119}


def read(path):
    return (SOURCE / path).read_text(encoding="utf-8-sig")


def game():
    """Kind: (width, height, rarity, stack), read from the game."""
    grid, trade, tier = (read(p) for p in ("Gameplay/PryorsFieldGrid.cpp", "Gameplay/PryorsTradeRules.h", "Gameplay/Heists/TierTwo.h"))
    # Rows with a width of zero left the game.
    rows = re.findall(r'\{TEXT\("[^"]*"\),([\w:]+),(\d),(\d)\}', grid.split("TradeTraits[]={")[1].split("};")[0])
    assert len(rows) == 22, len(rows)
    stack = re.search(r"return (Id==Cocaine.*?);", trade)[1]
    assert stack == "Id==Cocaine ? 10 : Id==Pills ? 6 : Id==Plate || TrialKit(Id) ? 5 : Id==MedicKit || Id==RepairKit ? 3 : 1"
    stacks = {18: 10, 21: 6, 19: 5, 22: 5, 23: 5, 17: 3, 13: 3}
    out = {i: (int(w), int(h), RANKS.get(r.split("::")[-1]) if "::" in r else int(r), stacks.get(i, 1))
           for i, (r, w, h) in enumerate(rows) if int(w)}
    for kind in (22, 23):
        out[kind] = (1, 1, 4, stacks[kind])
    for kind, w, h, r in re.findall(r'\{(\d+), HEIST_TEXT\("[^"]+"\),\s*\d+, (\d), (\d), (\d)\}', tier):
        out[int(kind)] = (int(w), int(h), int(r), 1)
    names = {"Silk": 64, "Watch": 65, "Cash": 67, "Terminal": 139, "Firewall": 140, "GateAlarm": 141}
    for case, r, w, h in re.findall(r'case (\w+): return \{TEXT\("[^"]*"\),(\d),(\d),(\d)\};', grid):
        kind = names.get(case) or (int(case) if case.isdigit() else None)
        if kind:
            out[kind] = (int(w), int(h), int(r), {67: 25000, 100: 5, 140: 5}.get(kind, 1))
    for i, size in enumerate(re.findall(r'\{TEXT\("[^"]+"\),(\d+)(?:,\d+)?\}', grid.split("Ammunition[]={")[1].split("};")[0])):
        out[80 + i] = (1, 1, 1, int(size))
    for i in range(3):
        out[85 + i] = (1, 1, 3 + i, 1)
    for kind in (70, 71, 72, 75):
        out[kind] = (1, 1, 3, 5)
    return out


def picture(kind, rarity, designs):
    """The texture the inventory loads for this item (PictureFor in PryorsFieldInventoryInput.cpp)."""
    field = "Art/HUD/Inventory"
    if kind in WEAPONS:
        return f"{field}/Weapons/V3Adaptive/T_Weapon_{designs[kind - 32]}_{rarity}"
    if kind in range(80, 85):
        return "Equipment/Ammo/Icons2D/T_Ammo_" + ("Pistol", "SMG", "Rifle", "Sniper", "Shotgun")[kind - 80]
    if kind in (70, 71, 72, 75):
        return "Caldera/Icons2D/T_Grenade_" + {70: "Mist", 71: "Tremor", 72: "Glare", 75: "Kelp"}[kind]
    if kind in range(85, 88):
        return f"{field}/Pouch/T_Pouch"
    if kind == 67:
        return f"{field}/Cash/T_Cash_25k"
    if kind in range(1, 6):
        return "Equipment/Duffel/T_Duffel_Icon2D"
    if kind in range(7, 11):
        return "Equipment/Vest/T_Vest"
    return {21: "Equipment/Pills/Icons2D/T_Supply_Painkillers", 17: "Equipment/MedicKit/Icons2D/V3Adaptive/T_Supply_MedicKit",
            19: "Equipment/ArmorPlate/V3Adaptive/T_Field_19", 13: "Equipment/RepairKit/HD/T_Field_13"}.get(kind, f"{field}/T_Field_{kind}")


def fits(sizes):
    """PryorsFieldGrid::FirstFit: 6 by 5 cells, in the order of the list."""
    taken = set()
    for w, h in sizes:
        for cell in range(30):
            x, y = cell % 6, cell // 6
            area = {(x + i, y + j) for i in range(w) for j in range(h)}
            if x + w <= 6 and y + h <= 5 and not area & taken:
                taken |= area
                break
        else:
            return False
    return True


def sets():
    with tempfile.TemporaryDirectory(prefix="town-loot-", dir=ROOT / "output") as folder:
        command = (compiler() + f'cl.exe /nologo /std:c++20 /utf-8 /W4 /EHsc "{ROOT / "Tests/TownLoot.cpp"}" '
                   f'/Fo"{folder}\\\\" /Fe"{folder}\\town.exe" >nul && "{folder}\\town.exe"')
        run = subprocess.run(command, shell=True, capture_output=True, text=True)
    assert not run.returncode, run.stdout + run.stderr
    out = {}
    for line in run.stdout.splitlines():
        model, turn, kind, low, high, rarity = map(int, line.split())
        out.setdefault(model, {}).setdefault(turn, []).append((kind, low, high, rarity))
    return {model: [turns[i] for i in range(len(turns))] for model, turns in out.items()}


if __name__ == "__main__":
    table, items = sets(), game()
    designs = re.findall(r'^        \{TEXT\("(\w+)"\),TEXT\("[^"]+"\),TEXT\(', read("Gameplay/Equipment/PryorsWeaponDesigns.h"), re.M)
    # Trial weapons stay out of the loot.
    designs = designs[:int(re.search(r"StandardCount=(\d+);", read("Gameplay/Equipment/PryorsWeaponDesigns.h"))[1])]
    assert designs == ["MK4A", "PX9S", "R880", "AWX", "KA47", "MX7", "GR12", "VX9", "DesertHawk"], designs
    grades = dict(enumerate((1, 4, 3, 4, 3, 3, 1, 4, 4), 32))
    content = ROOT / "Content/Pryors"

    def rank(pick):
        return pick[3] if pick[0] in WEAPONS else items[pick[0]][2]

    pictures = set()
    for model, turns in table.items():
        for turn, picks in enumerate(turns):
            where = f"model {model} set {turn}"
            for kind, low, high, rarity in picks:
                assert kind in WEAPONS or kind in items, f"{where}: kind {kind} does not exist"
                if kind in WEAPONS:
                    assert rarity in EVERY and grades[kind] == rarity and low == high == 1, f"{where}: weapon {kind} rarity {rarity}"
                else:
                    assert not rarity and 1 <= low <= high <= items[kind][3], f"{where}: kind {kind} amount {low} to {high}"
                if model in SHELVES:
                    assert kind in ON_BOARDS, f"{where}: kind {kind} has no model for a board"
                pictures.add(picture(kind, rarity, designs))
            assert fits([(2, 1) if k in WEAPONS else items[k][:2] for k, *_ in picks]), f"{where} does not fit"
    for path in sorted(pictures):
        assert (content / f"{path}.uasset").is_file(), f"no picture {path}"

    # Shelves, the cash machine and the gold cart have no climb worth watching or hold one thing only.
    reels = {m: t for m, t in table.items() if m not in SHELVES | {CASH_MACHINE, 25}}
    for model, turns in reels.items():
        seen = {rank(p) for picks in turns for p in picks}
        # Gun cabinets and crates exclude the two Mythic TestZone-only designs.
        expected = EVERY - {5} if model in (20, 21) else EVERY
        assert seen == expected, (model, seen, expected)
        assert all(len(picks) > 1 for picks in turns), f"model {model} has a set with one item"
    # The first house: nightstand, wardrobe, kitchen cabinet and fridge.
    assert {rank(p) for m in (1, 2, 3, 4) for p in table[m][0]} == EVERY

    # The real town. Pieces that open need a table, twins start apart and every visit shows the four rarities.
    plan = [int(m) for m in re.findall(r"^TOWN_PIECE\((\d+),", read("Visuals/PryorsTestTownPlan.inl"), re.M)]
    opens = [m for m in plan if m < 24 or m == 25]
    assert set(opens) <= set(table), f"no loot for models {set(opens) - set(table)}"
    twin, first = Counter(), []
    for model in opens:
        first.append((model, twin[model]))
        twin[model] += 1
    kinds = set()
    for visit in range(4):
        shown = Counter(rank(p) for m, t in first if m in reels for p in table[m][(t + visit) % len(table[m])])
        assert set(shown) == EVERY, f"visit {visit} lacks {EVERY - set(shown)}"
        kinds |= {p[0] for m, t in first for p in table[m][(t + visit) % len(table[m])]}
        print(f"Visit {visit + 1}: " + ", ".join(f"{name} {shown[r]}" for name, r in RANKS.items()))
    if "--list" in sys.argv:
        for model, turns in table.items():
            for turn, picks in enumerate(turns):
                print(model, turn, [(k, low, high, rank((k, low, high, r))) for k, low, high, r in picks])
    print(f"Town loot: {len(opens)} pieces, {len(kinds)} kinds, {sum(map(len, table.values()))} sets, all fit")
