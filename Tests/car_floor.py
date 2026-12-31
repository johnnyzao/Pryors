"""Look for openings in the cabin floor: blender -b --factory-startup -P Tests/car_floor.py -- adler karsen [--fleet FOLDER]

Only for the police cars, whose floor stands 21 to 24 cm high. Shoots from under the floor through the windows, with the car closed. A free way means the street shows inside the car.
"""
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools/Atelier/CarBody"))
from fvc import read  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
fleet = ROOT / "Content/Pryors/Fleet"
if "--fleet" in args:
    at = args.index("--fleet")
    fleet = Path(args[at + 1])
    del args[at:at + 2]
bad = 0
for car in args:
    parts = read(fleet / f"{car}.fvc")
    t = np.concatenate([v[:, :3].reshape(-1, 3, 3) + pivot for pivot, sections in parts.values() for slot, v in sections if slot not in ("window", "glass")]).astype(float)
    tree = BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t) * 3).reshape(-1, 3).tolist())
    open_ = {}
    for up in (25, 35, 45, 55, 65, 75):
        for turn in range(0, 360, 15):
            a, e = np.radians((turn, up))
            way = Vector((np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)))
            for x in range(-100, 111, 2):
                for y in range(-86, 87, 2):
                    if tree.ray_cast(Vector((x, y, 16.)), way)[0] is None:
                        p = Vector((x, y, 16.)) + way * (84 / way.z)
                        if -190 < p.x < 110 and abs(p.y) < 85:  # it leaves above the belt and not beside the car
                            open_[x, y] = open_.get((x, y), 0) + 1
    print("FLOOR", car, "FAIL" if open_ else "PASS", len(open_), "open places", sorted(open_.items(), key=lambda i: -i[1])[:12])
    bad += bool(open_)
print("FLOOR done", bad)
if bad:
    sys.exit(1)
