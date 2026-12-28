"""PRYORS T-45. Read the approved Blender mesh data without rebuilding or repacking it.

Use model(level, variant) on a copy of Base to obtain frozen triangles by object.
Positions are local game centimetres. Each row has three ordered corners.
Running this module checks the two frozen inputs and prints the four triangle counts.
"""
from pathlib import Path
import hashlib
import json

import numpy as np


BASE = Path(__file__).resolve().parent
FROZEN = {
    "uv.json": "8350a6ef8e2d536d7dc511044b87cdf9b9f2168ca48857b087583149dc8308c1",
    "levels.npz": "424b370b19e5e6db37d0d3d5a08da02bc3b474d603458849a7c4a07d8f848afb",
}
ASSETS = {"": ["body", "mag"], "_Fixed": ["body"], "_Piece": ["mag"]}


def layout():
    """Return original names, chart placement, zones and part metadata."""
    for name, digest in FROZEN.items():
        if hashlib.sha256((BASE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"T-45 frozen source mismatch in {name}")
    data = json.loads((BASE / "uv.json").read_text(encoding="utf-8"))
    if data["assets"] != ASSETS:
        raise ValueError("T-45 object split changed")
    return data


def model(level=0, variant=""):
    """Read each object's ordered positions, corner normals, UVs and face labels."""
    if level not in range(4) or variant not in ASSETS:
        raise ValueError("Expected L0 to L3 and a whole, _Fixed or _Piece variant")
    names = np.asarray(layout()["names"])
    result = {}
    with np.load(BASE / "levels.npz", allow_pickle=False) as data:
        objects = data[f"obj{level}"]
        for name in ASSETS[variant]:
            use = objects == name
            faces = {k: data[f"{k}{level}"][use] for k in ("p", "n", "uv", "chart", "part")}
            faces["name"] = names[faces["part"]]
            for array in faces.values():
                array.setflags(write=False)
            result[f"T45_{name}_L{level}"] = faces
    return result


if __name__ == "__main__":
    for index in range(4):
        counts = {name: len(m["p"]) for name, m in model(index).items()}
        print(f"L{index}  {sum(counts.values())} triangles  {counts}")
