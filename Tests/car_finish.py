"""Check stock car atlas imports and report paint statistics without launching Unreal.

Run python -B Tests/car_finish.py [car]. Counts include atlas padding. The material
references and import metadata describe editor assets, not rendered pixels.
"""
import argparse
import hashlib
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Content/Pryors/Art/Vehicles"
MAPS = {"Base": "RGBA", "Normal": "RGB", "Mask": "RGBA"}


def load_atlas(car):
    name = car.capitalize()
    instance = (ART / f"MI_Car_{car}.uasset").read_bytes()
    parent = "Sturm/M_CarBody" if car == "lambo" else "M_CarBody"
    if not (ART / f"{parent}.uasset").is_file() or f"/Game/Pryors/Art/Vehicles/{parent}\0".encode() not in instance:
        raise ValueError("missing M_CarBody reference")
    maps = {}
    for kind, mode in MAPS.items():
        stem = f"T_{name}_{kind}"
        source = ROOT / f"Assets/Vehicles/{name}/Atlas/{stem}.png"
        package = (ART / f"Atlas/{stem}.uasset").read_bytes()
        if f"/Game/Pryors/Art/Vehicles/Atlas/{stem}\0".encode() not in instance:
            raise ValueError(f"missing material reference to {stem}")
        # Unreal records the PNG checksum in FileMD5, sometimes more than once.
        recorded = re.findall(rb'"FileMD5"\s*:\s*"([0-9a-fA-F]{32})"', package)
        digest = hashlib.md5(source.read_bytes()).hexdigest().encode()
        if {value.lower() for value in recorded} != {digest}:
            raise ValueError(f"{stem} has missing or stale import metadata")
        with Image.open(source) as image:
            if image.mode != mode:
                raise ValueError(f"{stem} uses {image.mode}, expected {mode}")
            maps[kind] = np.asarray(image)
    if len({m.shape[:2] for m in maps.values()}) != 1:
        raise ValueError("atlas dimensions differ")
    return maps


def report(car, maps):
    paint = maps["Base"][:, :, 3] > 127
    height, width = paint.shape
    count = int(paint.sum())
    if not count:
        raise ValueError("empty paint mask")
    # These are descriptive statistics. Both uniform and varied finishes are valid.
    normal = maps["Normal"]
    flat = (normal[:, :, 0] == 128) & (normal[:, :, 1] == 128) & (normal[:, :, 2] == 255)
    flat_count = int((paint & flat).sum())
    mask = maps["Mask"][paint]
    fields = ("shade", "roughness", "metallic", "clearcoat")
    ranges = " ".join(f"{key}={channel.min()}..{channel.max()}" for key, channel in zip(fields, mask.T))
    print(f"{car:10} {width}x{height} imports={len(maps)} paint={count} flat_normals={flat_count} {ranges}")
    return count, flat_count


def main():
    # Discover installed cars independently of the files under test. Bikes have no Bay.
    cars = sorted(p.name.removesuffix("Bay.fvc") for p in (ROOT / "Content/Pryors/Fleet").glob("*Bay.fvc"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("car", nargs="?", choices=cars)
    car = parser.parse_args().car
    if not cars:
        parser.error("no installed cars found")
    selected = [car] if car else cars
    total = flat = failed = 0
    for model in selected:
        try:
            count, neutral = report(model, load_atlas(model))
            total += count
            flat += neutral
        except (OSError, ValueError) as error:
            print(f"FAIL {model} {error}")
            failed += 1
    if failed:
        raise SystemExit(f"FAIL {failed} of {len(selected)} cars")
    print(f"PASS cars={len(selected)} imports={len(selected) * len(MAPS)} paint={total} flat_normals={flat}")


if __name__ == "__main__":
    main()
