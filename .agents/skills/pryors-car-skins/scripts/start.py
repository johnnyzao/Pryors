"""Prepare the folder where the skins of one car are drawn: python -B .agents/skills/pryors-car-skins/scripts/start.py <car>

Creates output/car-skins-<car>/ with its own copy of the tools, the page and the fonts, so that two cars never share a file. Existing files
are kept. Prints the parts, materials and measures of the car, which are what zonas/<car>.json needs.
"""
from pathlib import Path
import shutil
import sys

import numpy as np

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[2]
CARS = ROOT / "Tools/Atelier/CarBody/cars"


def keep(source, target):
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def main():
    car = sys.argv[1] if len(sys.argv) == 2 else ""
    cars = sorted(p.name for p in CARS.iterdir() if (p / "look.py").exists())
    if car not in cars:
        sys.exit("cars: " + ", ".join(cars))
    out = ROOT / f"output/car-skins-{car}"
    for f in (SKILL / "scripts").glob("*.py"):
        if f.name != "start.py":
            keep(f, out / f.name)
    for f in (SKILL / "assets").rglob("*"):
        at = f.relative_to(SKILL / "assets")
        if f.is_file() and at.parts[0] not in ("fonts", "zonas") and at.name != "index.html":
            keep(f, out / at)
    if (SKILL / f"assets/zonas/{car}.json").exists():
        keep(SKILL / f"assets/zonas/{car}.json", out / f"zonas/{car}.json")
    (out / "zonas").mkdir(exist_ok=True)
    print("folder", out.relative_to(ROOT).as_posix())

    sys.dont_write_bytecode = True
    sys.path[:0] = [str(CARS / car), str(CARS.parent)]
    import game_car as G
    m, slots, parts, pivots = G.low(ROOT / f"output/{car}-light")
    slots, x = np.array(slots), m["p"]
    print("size in cm, x to the front, z up:", x.reshape(-1, 3).min(0).round(), x.reshape(-1, 3).max(0).round())
    for i, name in enumerate(parts):
        f = m["part"] == i
        if f.any():
            names, count = np.unique(slots[m["slot"][f]], return_counts=True)
            box = [f"{a:.0f}..{b:.0f}" for a, b in zip(x[f].reshape(-1, 3).min(0), x[f].reshape(-1, 3).max(0))]
            print(f"{name:12} x y z {' '.join(box):28}", " ".join(f"{a}:{b}" for a, b in sorted(zip(names.tolist(), count.tolist()), key=lambda t: -t[1])))
        else:
            print(f"{name:12} mirror of its other side")
    paint = m["part"][slots[m["slot"]] == "paint"]
    c = x[slots[m["slot"]] == "paint"]
    print("half width of the paint by x:", [[a, round(float(abs(c[(c[..., 0] > a - 10) & (c[..., 0] < a + 10)][:, 1]).max()))] for a in range(-220, 240, 40) if ((c[..., 0] > a - 10) & (c[..., 0] < a + 10)).any()])
    print("painted parts:", sorted({str(parts[i]) for i in paint}))


if __name__ == "__main__":
    main()
