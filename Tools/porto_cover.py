"""Classify the existing Porto terrain faces without moving any vertices."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_opening

root = Path(__file__).resolve().parents[1] / "Assets/Maps/PortoGaia/River"
layout = json.loads((root / "layout.json").read_text(encoding="utf8"))
terrain = json.loads((root / "terrain.json").read_text())
layers = np.fromfile(root / "surfaces.bin", dtype=np.uint8)
vertices = np.asarray(terrain["positions"]).reshape(-1, 3)
faces = vertices[np.asarray(terrain["indices"]).reshape(-1, 3)]
centres = faces.mean(axis=1)
normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
slope = np.degrees(np.arctan2(np.hypot(normal[:, 0], normal[:, 2]), abs(normal[:, 1])))

# A metre grid is finer than the terrain. Protect squares and building aprons.
origin = np.floor(vertices[:, [0, 2]].min(axis=0)) - 10
size = np.ceil(vertices[:, [0, 2]].max(axis=0) - origin + 10).astype(int)
def footprint(polygons, border):
    image = Image.new("1", tuple(size))
    draw = ImageDraw.Draw(image)
    for polygon in polygons:
        points = [tuple(p) for p in (np.asarray(polygon) - origin).round().astype(int).tolist()]
        draw.polygon(points, fill=1)
        if border:
            draw.line(points + points[:1], fill=1, width=2 * border + 1, joint="curve")
    return np.asarray(image)

blocks = footprint(layout["blocks"], 3)
protected = footprint([p["p"] for p in layout["squares"] + layout["buildings"]], 2)
x, y = (centres[:, [0, 2]] - origin).round().astype(int).T
# Keep the waterfront paved. Outside the blocks cover the open hills as well.
green = ((slope > 14) | ~blocks[y, x]) & (centres[:, 1] > 4.5)
mask = np.zeros_like(blocks)
mask[y[green], x[green]] = True
mask = binary_opening(binary_closing(mask, iterations=4), iterations=3)
cover = (layers == 0) & mask[y, x] & ~protected[y, x] & (centres[:, 1] > 4.5)
for bank in (centres[:, 2] < 0, centres[:, 2] >= 0):
    assert (cover & bank).any() and (~cover & bank & (layers == 0)).any()
assert not cover[layers != 0].any()
cover.astype(np.uint8).tofile(root / "cover.bin")
print("Terrain stone", int(((layers == 0) & ~cover).sum()), "grass", int(cover.sum()))
