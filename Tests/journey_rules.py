"""Build the value-only rules with MSVC, without starting an Unreal process."""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import journey_profile

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent


def porto_items(dest, ranks, source):
    """Derive expected persistent IDs, stock rules and labels independently from the design sheet."""
    with (ROOT / "Docs/PortoLoot.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    kinds = {row["Ref"]: kind for kind, row in enumerate(rows, 188)}
    assert len(rows) == len(kinds) == 60
    sources = {"House01": 1, "House02": 2, "House03": 3, "House06": 6, "Street01": 101, "Street07": 107, **kinds}
    book = (source / "Core/PryorsPortuguese.inl").read_text(encoding="utf-8-sig")
    translations = set(re.findall(r'^\{TEXT\("([^"]+)"\),TEXT\("[^"]+"\)\},$', book, re.M))
    expected = []
    for row in rows:
        destination = row["Destination"] if row["Use"] == "Unlock" else ""
        assert row["Name"] in translations and (not destination or destination in translations), row["Ref"]
        lead = kinds[row["Destination"]] if row["Use"] == "Lead" else 0
        fields = [kinds[row["Ref"]], row["Ref"], row["Name"], ranks[row["Rank"]], int(row["Width"]),
                  int(row["Height"]), int(row["BaseCr"]), sources[row["Source"]], int(row["ChancePct"]),
                  destination, lead]
        expected.append("{" + ",".join(json.dumps(value, ensure_ascii=False) for value in fields) + "},")
    (dest / "PortoItems.inl").write_text("\n".join(expected), encoding="utf-8")


def prepare(dest, source, overlay, live_current=False):
    def read(rel):
        path = overlay / rel if overlay and (overlay / rel).is_file() else source / rel
        return path.read_text(encoding="utf-8-sig")

    def write(name, data):
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        (dest / name).write_text(data, encoding="utf-8")

    write("PryorsNotes.h", read("Gameplay/PryorsNotes.h"))
    write("PryorsWeaponPrices.h",read("Gameplay/PryorsWeaponPrices.h"))
    # Only the visual labels depend on actors. Take design order from the game.
    equipment = "Gameplay/Equipment/Pryors"
    designs = read(equipment + "WeaponDesigns.h").split("Designs[]={", 1)[1].split("};", 1)[0]
    names = re.findall(r'\{\s*TEXT\("[^"]+"\),\s*TEXT\("([^"]+)"\)', designs)
    assert names, "Missing weapon definitions"
    pistol = re.search(r"inline constexpr bool IsPistol\(int32 \w+\)\s*\{[^{}]+\}",
                       read(equipment + "WeaponDesigns.h"))
    standard = re.search(r"inline constexpr int32 StandardCount=\d+;", read(equipment + "WeaponDesigns.h"))
    trial = re.search(r"inline constexpr bool IsTrial\(int32 \w+\)\s*\{[^{}]+\}", read(equipment + "WeaponDesigns.h"))
    write("PryorsWeaponDesigns.h", '#pragma once\nnamespace WeaponDesigns { struct Design {const char* Name;};'
          ' inline constexpr Design Designs[]={' + ",".join('{"'+n+'"}' for n in names)
          + '}; constexpr int Count=std::size(Designs); '
          + standard[0] + ' ' + trial[0] + ' '
          + (pistol[0] if pistol else '') + ' }')
    header = read(equipment + "Caldera.h")
    kinds = header[header.index("enum EKind"):header.index("const TCHAR* Label")]
    write("PryorsCaldera.h", "#pragma once\nnamespace Caldera {" + kinds +
          ' inline const char* Label(int){return "";} }')
    write("PryorsTrade.h", '#pragma once\n#include "PryorsTradeRules.h"\n'
          'namespace PryorsTrade { inline const char* ItemName(int){return "";} }')
    write("PryorsFieldGrid.generated.h", "")
    write("PryorsPortoItems.h", read("Gameplay/PryorsPortoItems.h"))
    for header in ("PryorsPortoFinds.h", "PryorsTownLootRules.h"):
        write(header, read("Gameplay/Modes/Simulation/" + header))
    # Field sale rules need the price-list IDs but no actors or replicated desks.
    for module, namespace, keys in (("Modes/PryorsArena", "PryorsArena", ("BuyerPriceList",)),
                                    ("PryorsPortoSales", "PryorsPortoSales", ("Inventory", "CargoKind"))):
        header = read("Gameplay/" + module + ".h")
        ids = [re.search(r"constexpr (?:int32|uint8) " + key + r"=[^;]+;", header)[0] for key in keys]
        write(namespace + ".h", "#pragma once\nnamespace " + namespace + " {" + " ".join(ids) + "}\n")
    # AdvanceDuty is the only city rule that does not require the actor types.
    city = read("Gameplay/PryorsCity.h")
    duty = re.search(r"constexpr int32 AdvanceDuty\(.*?\n    \}", city, re.S)
    if duty:
        write("Duty.h", "namespace PryorsCity {\n" + duty[0] + "\n}")
    if not overlay:
        # Keep the actual local travel decisions. Only Go depends on a live UWorld.
        travel = read("Core/PryorsTravel.cpp")
        allowed = travel[travel.index("bool PryorsTravel::Allowed"):travel.index("bool PryorsTravel::Go")]
        house = travel[travel.index("PryorsTravel::EPlace PryorsTravel::Start"):]
        write("LocalTravel.cpp", '#include "PryorsTravel.h"\n#include "PryorsProfile.h"\n#include "PryorsNotes.h"\n' + allowed + house)
        if live_current:
            for name in ("Gameplay/PryorsCity.h", "Gameplay/PryorsHouseRules.h", "Gameplay/PryorsEvolution.h", "Gameplay/PryorsHomeStore.h",
                         "Gameplay/PryorsHomeStore.cpp"):
                write(Path(name).name, read(name))
        if (source / "Gameplay/Modes/Home/PryorsStorage.h").is_file():
            write("Modes/Home/PryorsStorage.h", read("Gameplay/Modes/Home/PryorsStorage.h"))
    if 'Heists/' in read("Gameplay/PryorsFieldGrid.h") + read("Gameplay/PryorsFieldGrid.cpp"):
        for name in ("Gameplay/Heists/Events/EventRules.h", "Gameplay/Heists/TierTwo.h",
                     "Gameplay/Heists/TierOne.h", "Gameplay/Heists/HouseRules.h",
                     "Gameplay/Heists/HeistContracts.h", "Gameplay/Heists/HeistCapacity.h"):
            write(Path(name).relative_to("Gameplay").as_posix(), read(name))
    if not overlay or '#include "PryorsFpsRules.h"' in read("Core/PryorsProfile.cpp"):
        fps = read(equipment + "FpsRules.h")
        write("PryorsFpsRules.h", '#pragma once\n#include "CoreMinimal.h"\n' +
              fps[fps.index("namespace PryorsFps"):fps.index("enum class ETrigger")] + "}\n")
    for name in ("Gameplay/PryorsTradeRules.h", "Gameplay/PryorsRoles.h", "Core/PryorsTravel.h"):
        write(Path(name).name, read(name))
    for module in ("Gameplay/PryorsFieldGrid", "Core/PryorsProfile", "Gameplay/PryorsShops"):
        for suffix in (".h", ".cpp"):
            write(Path(module).name + suffix, read(module + suffix))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Source/Pryors directory under review")
    parser.add_argument("--overlay", type=Path, help="Explicit alternative source tree for pending contracts")
    parser.add_argument("--current", action="store_true", help="Check only the current game rules")
    police = parser.add_mutually_exclusive_group()
    police.add_argument("--original", dest="original", action="store_true", help="Fixed arrest payment and no police quota (default)")
    police.add_argument("--quota", dest="original", action="store_false", help="Check the separate 20 percent and limited seats specification")
    parser.set_defaults(original=True)
    parser.add_argument("--disk", action="store_true", help="Run the standalone Windows persistence regression only")
    args = parser.parse_args()
    if args.current and (args.overlay or args.disk):
        parser.error("--current cannot be combined with --overlay or --disk")
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    source = (args.source or ROOT / "Source/Pryors").resolve()
    profile = Path("Core/PryorsProfile.cpp")
    if args.disk:
        path = args.overlay / profile if args.overlay and (args.overlay / profile).is_file() else source / profile
        if "FProfileDisk" not in path.read_text(encoding="utf-8-sig"):
            print(f"INCOMPLETE: {path} does not implement FProfileDisk. No disk test was executed.")
            return 3
    planned_storage = source / "Gameplay/Modes/Home/PryorsStorage.h"
    live_current = args.current or (not args.overlay and not args.disk and not planned_storage.is_file())
    with tempfile.TemporaryDirectory(dir=output, prefix="journey-") as tmp:
        dest = Path(tmp)
        prepare(dest, source, args.overlay, live_current)
        if live_current:
            # Compile the approved migration against the real item definitions and save conversion.
            for header in ("PryorsPlantationRules.h", "PryorsPlantationApi.h"):
                shutil.copy(source / "Gameplay/Plantation" / header, dest)
            ranks = {"Uncommon": 1, "Epic": 3, "Legendary": 4, "Mythic": 5}
            porto_items(dest, ranks, source)
            legacy = {"Common": 0, "Rare": 2, "Covert": 4}
            with (ROOT / "Docs/RarityInventory.csv").open(encoding="utf-8") as file:
                rows = list(csv.reader(file))[1:]
            assert len(rows) == len({tuple(row[:3]) for row in rows}) == 84
            checks = []
            for group, old, number, name, details, target in rows:
                kind = int(number)
                if group == "Field" and kind == 1:
                    checks.append("CHECK(!Valid(T::Duffel1));")
                    continue
                expression = {"Field": f"Describe({kind}).Rarity",
                              "Plantation": f"PryorsPlantation::ShapeOf({kind}).Rarity",
                              "Weapon": f"ClampRarity({kind}-WeaponBase,{legacy[old]})"}[group]
                checks.append(f"CHECK({expression}=={ranks[target]});")
            (dest / "RarityChecks.inl").write_text("\n".join(checks), encoding="utf-8")
        test_file = "ProfileDisk.cpp" if args.disk else "Current.cpp" if live_current else "Journey.cpp"
        for file in ("CoreMinimal.h", test_file):
            shutil.copy(TESTS / "Journey" / file, dest)
        cmd = "cl.exe /nologo /I. /std:c++20 /utf-8 /EHsc /W4 /DPRYORS_PROFILE_RULES_ONLY /DMAX_uint8=255 /Fe:journey.exe *.cpp"
        table_cash = "int32 TableCash" in (dest / "PryorsProfile.h").read_text(encoding="utf-8")
        if args.disk:
            for name in ("HAL/FileManager.h", "HAL/PlatformFileManager.h", "Misc/FileHelper.h",
                         "Misc/Paths.h", "Windows/WindowsHWrapper.h"):
                (dest / name).parent.mkdir(exist_ok=True)
                (dest / name).touch()
            cmd = "cl.exe /nologo /I. /std:c++20 /utf-8 /EHsc /W4 /DMAX_uint8=255 /Fe:journey.exe ProfileDisk.cpp PryorsFieldGrid.cpp PryorsShops.cpp"
        if table_cash:
            cmd += " /DJOURNEY_TABLE_CASH"
        if args.original:
            cmd += " /DORIGINAL_POLICE"
        if args.overlay:
            cmd += " /DCONTRACT_ONLY"
        if not shutil.which("cl.exe"):
            finder = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
            vs = subprocess.check_output([finder, "-latest", "-products", "*", "-requires",
                                          "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                                          "-property", "installationPath"], text=True).strip()
            cmd = f'call "{vs}\\VC\\Auxiliary\\Build\\vcvars64.bat" && {cmd}'
        subprocess.run(cmd, shell=True, cwd=dest, check=True)
        profiles = []
        if not live_current and not args.overlay and not args.disk:
            samples = [dict(credits=200000, house=True, bica=True),
                       dict(rifle=True, pills=2, plates=1), dict(rifle=True, utility=True),
                       dict(bag=1, vest=7, rifle=True, plates=4, pills=2, credits=7301,
                            house=True, stash=(journey_profile.Item(7, 13, 33, rarity=1),), in_bay=True)]
            samples += [dict(bag=i, vest=max(7,i+5), plates=5) for i in range(1, 6)]
            samples += [dict(duty=1798, rifle=True), dict(bag=1, plates=3, pills=2)]
            if table_cash:
                samples += [dict(house=True, table_cash=2659, bica=owned) for owned in (True, False)]
            samples.append(dict(tools=(100, 101, 106), personal=True, drill_uses=2))
            for i, sample in enumerate(samples):
                name = str(i)
                journey_profile.seed(dest, name, **sample)
                profile = journey_profile.read(dest, name)
                assert profile.credits == sample.get("credits", 10000)
                assert profile.table_cash == sample.get("table_cash", 0)
                profiles.append(journey_profile.path(dest, name))
        result = subprocess.run([dest / "journey.exe", *profiles], cwd=dest).returncode
        if result:
            return result
        if live_current and not args.current:
            print(f"INCOMPLETE: current rules passed. Full Journey requires {planned_storage} and the planned profile and travel implementation.")
            return 3
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
