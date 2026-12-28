"""Frozen R-38 model source reader. Use Python -B and NumPy. No Blender or project checkout required."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import numpy as np

BASE = Path(__file__).resolve().parent
ASSETS = {"": ["body", "cylinder"], "_Fixed": ["body"], "_Piece": ["cylinder"]}
COUNTS = ((6020, 2492), (3120, 1148), (964, 380), (476, 92))


def read_level(level, part=None):
    """Return original per-corner positions in Blender cm, normals and packed UVs, with face tags."""
    if level not in range(4) or part not in (None, "body", "cylinder"):
        raise ValueError("Unknown level or mesh")
    with np.load(BASE / "levels.npz", allow_pickle=False) as data:
        obj = data[f"obj{level}"]
        use = slice(None) if part is None else obj == part
        return {key: data[f"{key}{level}"][use] for key in ("p", "n", "uv", "chart", "obj", "part")}


def check(directory=BASE):
    manifest = json.loads((directory / "SHA256.json").read_text(encoding="utf-8"))
    if len(manifest) != 25:
        raise ValueError("Expected 25 frozen files")
    for rel, expected in manifest.items():
        path = (directory / rel).resolve()
        if not path.is_relative_to(directory) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen file mismatch in {rel}")
    atlas = json.loads((directory / "uv.json").read_text())
    if atlas["assets"] != ASSETS or len(atlas["charts"]) != 48:
        raise ValueError("Wrong mesh split or atlas")
    print("Verified 25 SHA-256 digests and 48 charts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", type=Path, help="New empty working location ending in R38")
    args = parser.parse_args()
    check()
    for level, counts in enumerate(COUNTS):
        data = read_level(level)
        actual = tuple(int(np.count_nonzero(data["obj"] == name)) for name in ASSETS[""])
        if actual != counts or len(data["obj"]) != sum(counts):
            raise ValueError(f"Wrong split at level {level}")
        if not all(np.isfinite(data[key]).all() for key in ("p", "n", "uv")):
            raise ValueError("Non-finite corner attribute")
        if data["uv"].min() < 0 or data["uv"].max() > 1:
            raise ValueError("UV outside the atlas")
        print(f"L{level}  body {counts[0]}  cylinder {counts[1]}  total {sum(counts)}")
    if args.copy:
        dst = args.copy.resolve()
        if dst.name != "R38" or dst.exists() or dst.is_relative_to(BASE.parent) or "Assets" in dst.parts:
            raise ValueError("Choose a new R38 folder outside the archive")
        shutil.copytree(BASE, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        check(dst)
        print(f"Working copy at {dst}")


if __name__ == "__main__":
    main()
