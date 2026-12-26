"""Check the drawn skins of a car against the files the game reads: python -B Tests/car_skin.py tartan [--sheet FILE.png]

Every corner of every level has its place, the far levels show the same drawing as the full car, the finish survives its packing, and the
C++ table, the textures and the materials name the same skins. --sheet draws the car from the game files, one row for each level.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools/Atelier/CarBody"))
from fvc import read  # noqa: E402
from skin import FLEET, INSIDE, LEVELS, MARK, NONE, STEPS, dots, pack  # noqa: E402

DIFFERENT = {"LOD1": .06, "LOD2": .10, "LOD3": .14}  # share of the painted skin that may show another colour
VIEWS = dict(left=(-1, 0), right=(1, 0), front=(0, 1), rear=(0, -1), top=None, corner=(-.75, .66), back=(.75, -.66))


def levels(car):
    """The levels of the car, with the lid and the wing when they are drawn on."""
    files = [list(places(car + bay)) for bay in ("", "Bay") if not bay or (FLEET / f"{car}{bay}.fvs").exists()]
    drawn = np.load(ROOT / f"Assets/Vehicles/{car.capitalize()}/Skins/layout.npz")
    lid = np.char.startswith(drawn["part"].astype(str), "Bay.") & (drawn["zone"] == 0)
    assert len(files) == 1 + lid.any(), "the lid is drawn on, but its places are missing"
    for own in zip(*files):
        yield own[0][0], *(np.concatenate([o[i] for o in own]) for i in (1, 2, 3))


def places(car):
    data = (FLEET / f"{car}.fvs").read_bytes()
    assert data[:4] == b"FVS1" and struct.unpack_from("<I", data, 4)[0] == len(LEVELS), "header"
    at = 8
    for level in LEVELS:
        parts = read(FLEET / f"{car}{level}.fvc")
        corners = sum(len(v) for _, s in parts.values() for _, v in s)
        assert struct.unpack_from("<I", data, at)[0] == corners, (level, "corners")
        place = np.frombuffer(data, "<u2", corners * 2, at + 4).reshape(-1, 3, 2)
        at += 4 + corners * 4
        v = np.vstack([np.c_[s[:, :3] + pivot, s[:, 3:8]] for pivot, own in parts.values() for _, s in own]).reshape(-1, 3, 8).astype(float)
        slot = np.concatenate([[k] * (len(s) // 3) for _, own in parts.values() for k, s in own])
        yield level, v, slot, place
    assert at == len(data), "loose bytes"


def seen(v, place, skin, base, own):
    """Colour at points inside each face, as M_CarSkin gives it before light."""
    code = place[:, 0, 0]
    pick = lambda img, uv: img[(uv[..., 1] * img.shape[0]).astype(int).clip(0, img.shape[0] - 1), (uv[..., 0] * img.shape[1]).astype(int).clip(0, img.shape[1] - 1)]
    out = pick(base, dots(v[..., 6:8])).astype(float)
    sheet = code <= STEPS
    out[sheet] = pick(skin, dots(place[sheet] / STEPS))
    for zone, key in ((1, "trim"), (2, "cabin")):
        out[code == MARK[zone]] = [int(own[key][i:i + 2], 16) for i in (1, 3, 5)]
    return out, sheet


def draw(v, place, slot, skin, base, own, way, size=(560, 300)):
    p = v[..., :3]
    if way is None:
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
    else:
        a = np.array([way[1], way[0]], float)  # the side the eye stands on
        x, y, z = p[..., 0] * a[1] - p[..., 1] * a[0], -p[..., 2] + .35 * (p[..., :2] @ a) * (abs(a) < .99).all(), p[..., :2] @ a + .35 * p[..., 2] * (abs(a) < .99).all()
    s = 1.18
    sx, sy = x * s + size[0] / 2, (y - (0 if way is None else -72)) * s + size[1] / 2
    pic, depth = np.full((size[1], size[0], 3), 120, "u1"), np.full((size[1], size[0]), -1e9)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    # the game hides the back of a face
    look = v[..., 3:6].mean(1)
    front = look[:, 2] > 0 if way is None else look[:, :2] @ a + .35 * look[:, 2] * (abs(a) < .99).all() > 0
    glass = np.isin(slot, ("window", "glass"))
    for f in range(len(p)):
        x0, x1, y0, y1 = int(max(sx[f].min(), 0)), int(min(sx[f].max() + 1, size[0] - 1)), int(max(sy[f].min(), 0)), int(min(sy[f].max() + 1, size[1] - 1))
        if not front[f] or x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        d = (sy[f, 1] - sy[f, 2]) * (sx[f, 0] - sx[f, 2]) + (sx[f, 2] - sx[f, 1]) * (sy[f, 0] - sy[f, 2])
        if abs(d) < 1e-9:
            continue
        a = ((sy[f, 1] - sy[f, 2]) * (gx - sx[f, 2]) + (sx[f, 2] - sx[f, 1]) * (gy - sy[f, 2])) / d
        b = ((sy[f, 2] - sy[f, 0]) * (gx - sx[f, 2]) + (sx[f, 0] - sx[f, 2]) * (gy - sy[f, 2])) / d
        w = np.stack([a, b, 1 - a - b], -1)
        box = depth[y0:y1 + 1, x0:x1 + 1]
        at = w @ z[f]
        own_ = (w.min(-1) >= -1e-6) & (at > box)
        if not own_.any():
            continue
        code = place[f, 0, 0]
        if glass[f]:
            colour = np.array([38, 46, 54.])
        elif code <= STEPS:
            q = (w[own_] @ (place[f] / STEPS) * len(skin)).astype(int).clip(0, len(skin) - 1)
            colour = skin[q[:, 1], q[:, 0]].astype(float)
        elif code in (MARK[1], MARK[2]):
            key = own["trim" if code == MARK[1] else "cabin"]
            colour = np.array([int(key[i:i + 2], 16) for i in (1, 3, 5)], float)
        else:
            q = (w[own_] @ v[f, :, 6:8] * len(base)).astype(int).clip(0, len(base) - 1)
            colour = base[q[:, 1], q[:, 0]].astype(float)
        box[own_] = at[own_]
        pic[y0:y1 + 1, x0:x1 + 1][own_] = colour * (.6 + .4 * abs(n[f, 2] * .6 + n[f, 0] * .3 + n[f, 1] * .5))
    return pic


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("car")
    a.add_argument("--sheet", type=Path)
    a = a.parse_args()
    name, folder = a.car.capitalize(), ROOT / f"Assets/Vehicles/{a.car.capitalize()}/Skins"
    base = np.asarray(Image.open(ROOT / f"Assets/Vehicles/{name}/Atlas/T_{name}_Base.png"))[..., :3]
    source = (ROOT / "Source/Pryors/Gameplay/Vehicles/PryorsPlayableFleet.cpp").read_text("utf8")
    table = re.findall(r'\{TEXT\("([^"]+)"\),TEXT\("(\w+)"\),(\w+)Variant\}', source)
    skins = {p.stem: json.loads(p.read_text("utf8")) for p in folder.glob("*.json")}
    assert skins and {(s["name"], k) for k, s in skins.items()} == {(n, k) for n, k, v in table if v == name}, table
    cars = list(levels(a.car))
    for level, v, slot, place in cars:
        mark = place[:, :, 0]
        assert ((mark <= STEPS).all(1) | (mark == mark[:, :1]).all(1)).all() and set(np.unique(mark[mark > STEPS])) <= set(MARK.values()), level
        assert (mark[slot != "paint"] == MARK[NONE]).all(), (level, "only paint wears a skin")
    for key, own in skins.items():
        img = Image.open(folder / f"T_Skin_{key}.png")
        assert img.mode == "RGBA" and img.width == img.height <= 2048 and img.width & (img.width - 1) == 0, img.size
        full = np.asarray(img)
        small = np.asarray(img.convert("RGB").resize((img.width // 8,) * 2, Image.BOX))  # a level sees a patch, not a texel
        whole = None
        for level, v, slot, place in cars:
            colour, sheet = seen(v, place, small, base, own)
            paint = slot == "paint"
            p, c = dots(v[..., :3])[paint].reshape(-1, 3), colour[paint].reshape(-1, 3)
            n = np.repeat(v[paint, :, 3:6].mean(1) * 6, len(INSIDE), 0)
            area = np.linalg.norm(np.cross(v[paint, 1, :3] - v[paint, 0, :3], v[paint, 2, :3] - v[paint, 0, :3]), axis=1)
            if whole is None:
                whole = cKDTree(np.c_[p, n]), c
                print(f"{key} on {a.car}: LOD0 {sheet.sum()} faces drawn")
                continue
            near = whole[0].query(np.c_[p, n], k=4)[1]
            off = abs(whole[1][near] - c[:, None]).max(2).min(1).reshape(len(area), -1) > 60
            share = (off.mean(1) * area).sum() / area.sum()
            print(f"{key} {level}: {sheet.sum()} faces drawn, {share:.1%} of the paint shows another colour than the full car")
            assert share < DIFFERENT[level], (key, level, share)
        # what the material reads back: steel stays metal, paint keeps its roughness
        rough, metal = np.meshgrid(np.linspace(.13, .86, 40), [0., .55, 1.])
        alpha = np.round(pack(rough, metal) * 255) / 255
        np.testing.assert_allclose(np.clip(1 - alpha / .3, 0, 1), metal, atol=.02)
        np.testing.assert_allclose((.13 + .73 * (alpha - .3) / .7)[0], rough[0], atol=.01)
        if a.sheet:
            rows = [np.hstack([draw(v, place, slot, full[..., :3], base, own, way) for way in VIEWS.values()]) for _, v, slot, place in cars]
            a.sheet.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(np.vstack(rows)).save(a.sheet)
    print("PASS", a.car, "skins", ", ".join(skins))


if __name__ == "__main__":
    main()
