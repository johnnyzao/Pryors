"""Offline checks for shared residential plans. No Unreal process required."""
import math
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Assets.Environments.Homes.Brick import generate_fhome

VIS = ROOT / "Source/Pryors/Visuals"
HOMES = ROOT / "Content/Pryors/Environments/Homes"


def read(file):
    return (VIS / file).read_text(encoding="utf-8")


def check_plan(name):
    source = read("PryorsNeighbourhoodHomes.h" if name == "Ranch" else f"PryorsNeighbourhood{name}.inl")
    walls = source.replace("WallsRanch", "RanchWalls").split(f"FWall {name}Walls[]")[1].split("};")[0]
    solids = source.split(f"FSolid {name}Solids[]")[1].split("};")[0]
    meshes = source.split(f"FFixed {name}Meshes[]")[1].split("};")[0]
    refs = re.findall(r'\{\s*"([^"]+)"', meshes)
    assert refs
    for ref in refs:
        asset = ROOT / "Content" / ref[6:] if ref.startswith("/Game/") else HOMES / name / f"SM_{name}{ref}"
        assert asset.with_suffix(".uasset").is_file(), asset
    boxes = [tuple(map(float, coords.split(",") + [z, height]))
             for coords, z, height in re.findall(r"\{\{([-\d.,]+)\},([-\d.]+),([-\d.]+)\}", solids)]
    assert boxes and len(boxes) == solids.count("{{"), name
    if name == "Brick":
        assert (-9.675, -8.51, -8.325, -7.71, .7, .06) in boxes, "Table must use metres"
        assert (5.025, -18.71, 7.25, -18.07, 0, .9) in boxes
        # Probe from the same side as the use rays in PryorsHomeKitchenTest.
        for x, y, z in ((4.72, -18.13, .57), (5.36, -18.17, 1.04)):
            assert not any(a <= x <= c and b <= y + 1.04 and d >= y and low <= z <= low + high
                           for a, b, c, d, low, high in boxes), (x, y, z)
    doors = 0
    for row in walls.splitlines():
        if "false" not in row:
            continue
        x, y, u, v = map(float, row.strip()[1:].split(",")[:4])
        for at in re.findall(r"\{([-\d.]+),[-\d.]+,0,[\d.]+,false", row):
            doors += 1
            # Sweep the 40 cm capsule through the centre, 80 cm to either side.
            if u - x > v - y:
                px, py, dx, dy = float(at), (y + v) / 2, 0, .8
            else:
                px, py, dx, dy = (x + u) / 2, float(at), .8, 0
            for a, b, c, d, z, height in boxes:
                if z + height < .1 or z >= 1.84:
                    continue
                gap = math.hypot(max(a - px - dx, px - dx - c, 0), max(b - py - dy, py - dy - d, 0))
                assert gap >= .4 - 1e-6, (name, px, py, gap, a, b, c, d)
    assert doors, name
    print(name, len(refs), "meshes,", len(boxes), "solids,", doors, "openings")


def main():
    (ROOT / "output").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="home-coverage-") as directory:
        original = generate_fhome.OUT
        try:
            generate_fhome.OUT = Path(directory) / "Brick.inc"
            generate_fhome.main()
            assert generate_fhome.OUT.read_text(encoding="utf-8") == read("PryorsNeighbourhoodBrick.inl")
        finally:
            generate_fhome.OUT = original
    for name in ("First", "Second", "Third", "Ranch", "Fourth", "Brick"):
        check_plan(name)


if __name__ == "__main__":
    main()
