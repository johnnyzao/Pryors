"""Drawn skins of the cars.

python -B Tools/Atelier/CarBody/skin.py mesh tartan [--layout FILE]     second UV of every level: Content/Pryors/Fleet/<car>.fvs, and <car>Bay.fvs if the lid or the wing is drawn on
python -B Tools/Atelier/CarBody/skin.py texture breakout tartan FOLDER  colour and finish of one skin in one texture

The layout says where each piece of the car lies on the skin sheet. It belongs to the car and stays the same for all its skins: a new
layout needs every skin of that car drawn again. --layout brings one in from the drawing tools, without it the archived one is used.
FOLDER holds <skin>.png (colour), <skin>-acabamento.png (red roughness, green metal) and skins.json (trim and cabin colours).
"""
import argparse
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from fvc import read

ROOT = Path(__file__).resolve().parents[3]
FLEET = ROOT / "Content/Pryors/Fleet"
LEVELS = ["", "LOD1", "LOD2", "LOD3"]
SHEET, TRIM, CABIN, NONE = range(4)
STEPS = 65000  # of the sheet. The marks above it are not places on it
MARK = {TRIM: 65534, CABIN: 65533, NONE: 65535}
ZONES = dict(corpo=SHEET, segunda=SHEET, jantes=SHEET, friso=TRIM, interior=CABIN)
INSIDE = np.array([(i, j) for i in range(5) for j in range(5 - i)]) / 4 * .94 + .02


def dots(corners, grid=INSIDE):
    """Points inside each face: (faces, points, axes)."""
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    return a[:, None] + grid[None, :, :1] * (b - a)[:, None] + grid[None, :, 1:] * (c - a)[:, None]


def mesh(car, layout):
    keep = ROOT / f"Assets/Vehicles/{car.capitalize()}/Skins/layout.npz"
    if layout:
        d = np.load(layout)
        keep.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(keep, p=d["p"], n=d["n"], uv0=d["uv0"], uv=d["uv"], part=d["part"].astype("S12"), label=d["label"].astype("S10"),
                            zone=np.array([ZONES.get(str(z), NONE) for z in d["zone"]], "u1"))
    d = np.load(keep)
    p, n, uv0, uv, zone = (d[k].astype(float) if d[k].dtype.kind == "f" else d[k] for k in ("p", "n", "uv0", "uv", "zone"))
    part, label = d["part"].astype(str), d["label"].astype(str)
    drawn = uv0.min((1, 2)) >= 0
    # what a place of the atlas is: the same in every level, because they share it
    finish = cKDTree(dots(uv0[drawn]).reshape(-1, 2))
    kind = np.repeat(zone[drawn], len(INSIDE))
    # where a piece of skin lies on the sheet: a flat projection for each piece, found from the full car
    groups, maps = np.array([f"{l}/{q}" if l == "roda" else l for l, q in zip(label, part)]), {}
    for g in np.unique(groups[zone == SHEET]):
        f = groups == g
        x = np.c_[p[f].reshape(-1, 3), np.ones(f.sum() * 3)]
        maps[g], *_ = np.linalg.lstsq(x, uv[f].reshape(-1, 2), rcond=None)
        assert abs(x @ maps[g] - uv[f].reshape(-1, 2)).max() < 2e-5, g
    trees = {}
    for q in np.unique(part[zone == SHEET]):
        f = np.flatnonzero((part == q) & (zone == SHEET))
        # the side a face looks to counts, so that a sheet seen from behind does not lend its place
        trees[q] = cKDTree(np.c_[dots(p[f]).reshape(-1, 3), np.repeat(n[f] * 6, len(INSIDE), 0)]), np.repeat(f, len(INSIDE))
    for bay in ("", "Bay"):
        if not bay or any(q.startswith("Bay.") for q in trees):
            places(car, bay, finish, kind, trees, groups, maps)
    print("full car       sheet", *[f"{(zone == k).sum()} {t}" for k, t in enumerate(("", "trim", "cabin"))][:3])


def places(car, bay, finish, kind, trees, groups, maps):
    """One .fvs: the four levels in the order of PryorsFleetMeshes::LoadSkin. The parts of the bay are called Bay.<part> in the layout."""
    blob = bytearray(b"FVS1" + struct.pack("<I", len(LEVELS)))
    for name in (bay + level for level in LEVELS):
        out, count, worst = [], np.zeros(4, int), 0.
        for q, (pivot, sections) in read(FLEET / f"{car}{name}.fvc").items():
            q = f"Bay.{q}" if bay else q
            for slot, v in sections:
                v = v.reshape(-1, 3, 8).astype(float)
                code = np.full(len(v), NONE)
                if slot == "paint":
                    votes = kind[finish.query(dots(v[..., 6:8], INSIDE).reshape(-1, 2))[1]].reshape(len(v), -1)
                    code = np.array([(votes == k).sum(1) for k in range(4)]).argmax(0)
                if (code == SHEET).any() and q not in trees:
                    code[code == SHEET] = NONE
                place = np.empty((len(v), 3, 2), "u2")
                place[...] = np.array([MARK.get(k, 0) for k in code])[:, None, None]
                f = np.flatnonzero(code == SHEET)
                if len(f):
                    at, look = v[f, :, :3] + pivot, v[f, :, 3:6].mean(1)
                    look /= np.maximum(np.linalg.norm(look, axis=1, keepdims=True), 1e-9)
                    tree, home = trees[q]
                    away, near = tree.query(np.c_[dots(at).reshape(-1, 3), np.repeat(look * 6, len(INSIDE), 0)])
                    worst = max(worst, np.percentile(away, 99))
                    seen = groups[home[near]].reshape(len(f), -1)
                    for k, face in enumerate(f):
                        names, votes = np.unique(seen[k], return_counts=True)
                        place[face] = (np.clip(np.c_[at[k], np.ones(3)] @ maps[names[votes.argmax()]], 0, 1) * STEPS).round()
                out.append(place.reshape(-1, 2))
                count += np.bincount(code, minlength=4)
        out = np.concatenate(out)
        blob += struct.pack("<I", len(out)) + out.astype("<u2").tobytes()
        print(f"{car + name:14} sheet {count[SHEET]:6} trim {count[TRIM]:4} cabin {count[CABIN]:5} other {count[NONE]:6}   off the full car {worst:.1f}")
    (FLEET / f"{car}{bay}.fvs").write_bytes(blob)
    print("written", f"{car}{bay}.fvs", len(blob) // 1024, "KB")


def pack(rough, metal):
    """Roughness and metal in one number, read back by M_CarSkin in Assets/Vehicles/Surface/atlas_material.py: 0 steel, .3 wet, 1 matt. From steel to paint it passes by wet, never by matt metal."""
    paint = .3 + .7 * np.clip((rough - .13) / .73, 0, 1)
    return np.where(metal > .02, .3 * (1 - np.clip(metal, 0, 1)), paint)


def texture(skin, car, folder):
    colour = Image.open(folder / f"{skin}.png").convert("RGB")
    finish = np.asarray(Image.open(folder / f"{skin}-acabamento.png").convert("RGB")) / 255
    assert colour.size == finish.shape[1::-1] and colour.width <= 2048, "a skin is one square of up to 2048"
    alpha = Image.fromarray((pack(finish[..., 0], finish[..., 1]) * 255).round().astype("u1"))
    out = ROOT / f"Assets/Vehicles/{car.capitalize()}/Skins"
    out.mkdir(parents=True, exist_ok=True)
    Image.merge("RGBA", (*colour.split(), alpha)).save(out / f"T_Skin_{skin}.png")
    own = next(s for s in json.loads((folder / "skins.json").read_text("utf8"))["skins"] if s["id"] == skin)
    (out / f"{skin}.json").write_text(json.dumps(dict(car=car, name=own["nome"], trim=own["friso"], cabin=own["interior"]), indent=1) + "\n", "utf8")
    print("written", f"T_Skin_{skin}.png", colour.size)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    b = a.add_subparsers(dest="do", required=True)
    c = b.add_parser("mesh")
    c.add_argument("car")
    c.add_argument("--layout", type=Path)
    c = b.add_parser("texture")
    c.add_argument("skin")
    c.add_argument("car")
    c.add_argument("folder", type=Path)
    a = a.parse_args()
    mesh(a.car, a.layout) if a.do == "mesh" else texture(a.skin, a.car, a.folder)
