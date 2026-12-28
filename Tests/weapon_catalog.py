"""Check weapon IDs, public names, prices and links to the Unreal packages."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Source/Pryors"
CONTENT = ROOT / "Content/Pryors"
# Order is persisted in profiles and replicated by design index.
MODELS = [
    ("MK4-A", 3), ("PX9-S", 0),
    ("R-880", 0), ("AWX", 4),
    ("KA-47", 3), ("MX7", 0),
    ("GR-12", 0), ("VX-9", 0),
    ("Desert Hawk", 0),
]
# TestZone trials follow the persisted designs: ID, public name, capacity and the design that lends its rules.
TRIALS = [
    ("R38", "R-38", 6, "Desert Hawk"), ("T45", "T-45", 50, "MX7"),
    ("LB6", "LB-6", 60, "MK4-A"), ("G200", "G-200", 200, "KA-47"),
]
CAPACITY = [30, 12, 6, 5, 30, 32, 12, 32, 7]
CARDS = "Art/HUD/Inventory/Weapons/V3Adaptive"


def read(path):
    return (SOURCE / path).read_text(encoding="utf-8-sig")


def body(source, start):
    """Text of one function or table, up to the closing brace at its own indentation."""
    before, after = source.split(start, 1)
    line = before.rsplit("\n", 1)[-1]
    indent = line[:len(line) - len(line.lstrip())]
    return re.split(rf"\n{indent}\}};?\n", after, maxsplit=1)[0]


def check_trials(designs, rows, prices, translations):
    first = len(MODELS)
    names = [model[0] for model in MODELS]
    shipyard = read("Gameplay/Equipment/PryorsWeaponDesigns.h")
    assert re.search(r"StandardCount=(\d+);", shipyard)[1] == str(first)
    assert rows[first:] == [trial[:2] for trial in TRIALS], rows[first:]

    rules = read("Gameplay/Equipment/PryorsFpsRules.h")
    sizes = re.search(r"Magazines\[\]=\{([^}]+)\}", rules)[1]
    assert [int(n) for n in sizes.split(",")] == CAPACITY + [trial[2] for trial in TRIALS], sizes
    # Cadence and calibre of a trial are those of the design that lends its rules.
    patterns = re.findall(r"\{(ETrigger::\w+,[^{}]+)\}", body(rules, "Patterns[]={"))
    grid = read("Gameplay/PryorsFieldGrid.cpp")
    calibres = [c.strip() for c in re.search(r"Calibres\[\]=\{([^}]+)\}", grid)[1].split(",")]
    for table in (patterns, calibres):
        assert len(table) == first + len(TRIALS), table
        for offset, trial in enumerate(TRIALS):
            assert table[first + offset] == table[names.index(trial[3])], (trial[1], table)

    # No rarity and no price, in the shops or when sold.
    unranked = "if (WeaponDesigns::IsTrial(Design)) return Unranked;"
    for name in ("LowestRarity", "ClampRarity"):
        assert unranked in body(grid, f"uint8 PryorsFieldGrid::{name}("), name
    assert "IsTrialWeapon(Kind)" in body(grid, "int32 PryorsFieldGrid::FencePrice("), "sale price"
    shops = read("Gameplay/PryorsShops.cpp")
    assert "Design>=WeaponDesigns::StandardCount" in body(shops, "int32 WeaponPrice(")
    assert "Design<WeaponDesigns::StandardCount" in body(shops, "PryorsShops::Catalogue(")
    # Saved profiles and the home storage refuse them.
    assert "IsTrialWeapon(Item.Kind)" in read("Core/PryorsProfile.cpp")
    assert "IsTrialWeapon(Kind)" in read("Gameplay/PryorsHomeStore.cpp")

    for model_id, name, _, _ in TRIALS:
        assert name not in prices, name
        assert f'{{TEXT("{name}"),' not in translations, name
        mesh = f"Equipment/Weapons/{model_id}/SM_{model_id}"
        assert f'"/Game/Pryors/{mesh}"' in designs, mesh
        for part in ("", "_Fixed", "_Piece"):
            assert (CONTENT / f"{mesh}{part}.uasset").is_file(), mesh + part
        ranked = list((CONTENT / CARDS).glob(f"T_Weapon_{model_id}_[0-9].uasset"))
        assert not ranked, ranked
    missing = [i for i, *_ in TRIALS if not (CONTENT / CARDS / f"T_Weapon_{i}_Trial.uasset").is_file()]
    assert not missing, f"no neutral inventory card for {missing}"


def main():
    designs = read("Gameplay/Equipment/PryorsWeaponDesigns.h").split("Designs[]={", 1)[1].split("};", 1)[0]
    rows = re.findall(r'\{TEXT\("([^"]+)"\),TEXT\("([^"]+)"\)', designs)
    prices = re.findall(r'\{TEXT\("([^"]+)"\),\{[0-9,]+\}\}', read("Gameplay/PryorsShops.cpp"))
    translations = read("Core/PryorsPortuguese.inl")
    assert len(rows) == len(MODELS) + len(TRIALS)
    assert sorted(prices) == sorted(model[0] for model in MODELS)
    cards = 0
    for row, (name, minimum) in zip(rows, MODELS):
        model_id = re.sub("[- ]", "", name)
        assert row == (model_id, name), row
        assert f'{{TEXT("{name}"),' not in translations, name
        assert (CONTENT / f"Art/HUD/Hotbar/V3Adaptive/T_Hotbar_{model_id}.uasset").is_file(), name
        for rarity in range(minimum, 6):
            path = CONTENT / CARDS / f"T_Weapon_{model_id}_{rarity}.uasset"
            assert path.is_file(), path
            cards += 1
    for package in re.findall(r'"/Game/Pryors/([^"]+)"', designs):
        assert (CONTENT / (package + ".uasset")).is_file(), package
    cosmetics = re.findall(r'\{\d+, TEXT\("[^"]+"\), TEXT\("([^"]+)"\)', read("Commerce/PryorsLocalCommerce.cpp"))
    assert cosmetics[:6] == [MODELS[i][0] for i in (0, 3, 8, 4, 5, 2)], cosmetics
    check_trials(designs, rows, prices, translations)
    print(f"PASS {len(MODELS)} models and {len(TRIALS)} trials, {cards} cards, 6 finishes, all referenced packages")


if __name__ == "__main__":
    main()
