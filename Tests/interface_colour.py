"""The interface has no yellow or gold. Focus, choice, objective and progress are white. No game needed."""
import colorsys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Source/Pryors"
FOLDERS = ("UI", "Gameplay/Modes", "Gameplay/Plantation")
# Real light, real materials and rarity. Each line says why it may stay.
ALLOWED = {
    ("PryorsFieldInventoryUI.cpp", "Paint(0xffb52e)"): "rarity of the closed hotbar",
    ("PryorsFieldInventoryUI.cpp", "Rarities[]"): "rarity of an item card",
    ("PryorsGuildEmblem.cpp", "Colors[ColorCount]"): "emblem colour the player picks",
    ("PryorsNametags.cpp", 'TEXT("Gold")'): "name colour the player picks",
    ("PryorsStudio.cpp", "Lamp("): "lamp of the photo studio",
    ("PryorsCollectionRoom.inl", ""): "objects and lamps of the workbench",
    ("PryorsCave.cpp", ""): "lamps of the basement",
    ("PryorsWardrobeSet.cpp", "Box("): "lamp of the wardrobe",
    ("PryorsGuildCabinet.cpp", ""): "wood and paper of the cabinet",
    ("PryorsShelf.cpp", "Burn[]"): "burnt paper",
    ("PryorsTradeUI.cpp", "PryorsPaper::RGB(0xFFB52E)"): "Legendary item rarity in the shop",
    ("PryorsPremiumStore.cpp", "constexpr uint32"): "samples of weapon finishes",
    ("PryorsArc.cpp", "ECue::Gunfire"): "approved gunfire arc for deaf players",
    ("PryorsPlantationFloor.cpp", "Amber("): "lamps on the machines",
    ("PryorsPlantationFloor.cpp", "Warm("): "lamps of the room",
}
NUMBER = r"\s*(\d*\.?\d+)f?\s*"
COLOURS = re.compile(r"Color(?:\s+\w+)?\s*[({]" + ",".join([NUMBER] * 3))
NAMED = re.compile(r"\w*Color\w*\s*\w*\(" + ",".join([NUMBER] * 3))
HEX = re.compile(r"0x([0-9A-Fa-f]{6})(?![0-9A-Fa-f])")


def yellow(rgb):
    hue, saturation, value = colorsys.rgb_to_hsv(*rgb)
    return 28 <= hue * 360 <= 68 and saturation > .5 and value > .55


def colours(line):
    for code in HEX.findall(line):
        yield [int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    for found in (*COLOURS.finditer(line), *NAMED.finditer(line)):
        rgb = [float(x) for x in found.groups()]
        yield [min(1, x / 255) for x in rgb] if max(rgb) > 4 else [min(1, x) for x in rgb]


def allowed(name, line):
    return any(name == file and mark in line for file, mark in ALLOWED)


def main():
    assert yellow((1, .75, .1)) and not yellow((1, 1, 1)) and not yellow((.89, .86, .82))
    errors = []
    for folder in FOLDERS:
        for path in sorted((SOURCE / folder).rglob("*")):
            if path.suffix not in (".cpp", ".h", ".inl"):
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if (any(map(yellow, colours(line))) or "Color::Yellow" in line) and not allowed(path.name, line):
                    errors.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()[:140]}")
    if errors:
        raise SystemExit("Yellow in the interface. Use white (Docs/Identity/README.md, Colour):\n" + "\n".join(errors))
    print("PASS no yellow in the interface")


if __name__ == "__main__":
    main()
