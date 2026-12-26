"""Inspect approved weapon skin inputs without modifying the project."""
import argparse
import hashlib
from pathlib import Path

from PIL import Image


def inspect_base(folder):
    base = folder / "Base"
    if (base / folder.name).is_dir():
        base /= folder.name
    hashes = {}
    for name in ("uv.json", "levels.npz", "final.blend", "paint.py"):
        hashes[name] = hashlib.sha256((base / name).read_bytes()).hexdigest()
    for channel in ("BaseColor", "Mask", "Zones", "ORM", "Normal", "NormalDX"):
        path = base / "textures" / f"T_{folder.name}_{channel}.png"
        with Image.open(path) as image:
            if image.size != (2048, 2048):
                raise ValueError(f"Unexpected size for {path}: {image.size}")
            image.load()
        hashes[channel] = hashlib.sha256(path.read_bytes()).hexdigest()
    print(base, hashes)


if __name__ == "__main__":
    root = Path("Assets/Equipment/Weapons")
    weapons = {p.name: p for p in root.iterdir() if (p / "Base").is_dir()}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weapon", nargs="?", choices=sorted(weapons))
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    if args.all == bool(args.weapon) or not weapons:
        parser.error("Choose one weapon or --all from the project root")
    for key in sorted(weapons) if args.all else [args.weapon]:
        inspect_base(weapons[key])
