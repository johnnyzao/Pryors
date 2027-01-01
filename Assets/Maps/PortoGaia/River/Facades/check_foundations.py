"""Verify the painted shells against the street triangles. Run with desktop Python."""
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as geo

CITY = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(CITY / "StreetLinks"), str(CITY / "Districts")]
import plan_links
import skyline


def minimum(ground, footprint):
    # A plane takes its minimum at a vertex of the clipped triangle. Include
    # street breaks and kerbs between the building corners, even on long sheds.
    ids = ground.index.query(footprint, predicate="intersects")
    pieces = geo.intersection(ground.index.geometries[ids], footprint)
    points, owners = geo.get_coordinates(pieces, return_index=True)
    triangles = ground.tri[ids[owners]]
    a, b, c = triangles.transpose(1, 0, 2)
    n = np.cross(b-a, c-a)
    valid = abs(n[:, 2]) > 1e-8
    a, n = a[valid], n[valid]
    return min(a[:, 2] - ((points[valid]-a[:, :2])*n[:, :2]).sum(axis=1)/n[:, 2])


def rectangle(x, y, angle, half_width, back, front):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return geo.Polygon([(x+u*c-v*s, y+u*s+v*c) for u, v in
                        [(-half_width, back), (half_width, back),
                         (half_width, front), (-half_width, front)]])


def main():
    ground = plan_links.Ground()
    kit = skyline.facades
    reserved = json.loads((CITY / "River/game.json").read_bytes())["reserved"]
    lots = kit.active_lots({int(k.split("/")[0]) for k in kit.DOORS}, reserved)
    lots -= skyline.PROTECTED.union(skyline.plan.outlines())
    cellars = {i for i in lots if "cellar" in skyline.plan.LOTS[i]["name"].lower()}
    assert cellars == {6, *range(42, 50), 51}
    piers = 0
    for i in sorted(lots):
        row = skyline.plan.LOTS[i]
        assert not row["accessible"] and not row["interior"]
        items = list(skyline._pieces(i, row["floors"]))
        wall, = [p for _, k, p in items if k in skyline.WALLS]
        stone, = [p for _, k, p in items if k == "Stone_granite"]
        x, y, z, angle, w, d, h = wall
        edge = rectangle(x, y, angle, w/2, -d/2, d/2).boundary
        assert z-h/2 < minimum(ground, edge), ("Wall gap", i)
        edge = rectangle(x, y, angle, stone[4]/2, -stone[5]/2, stone[5]/2).boundary
        assert stone[2]+stone[6]/2 < minimum(ground, edge), ("Visible band", i)
        for _, name, (x, y, foot, angle, sx, sy, sz) in items:
            if name != "Pier":
                continue
            piers += 1
            assert i in cellars and sx == sy == 1
            grade = minimum(ground, rectangle(x, y, angle, .32, -.05, .32))
            assert .074 < grade-foot < .076, ("Pier foot", i, foot, grade)
            assert abs(foot+sz*6.98-row["base"]-6.98) < .001
    assert len(lots) == 467 and piers == 118
    assert lots == kit.PAINTED and cellars == set(kit.CELLARS)
    for _, key, lot, _, pose in skyline._records(skyline.select()):
        if key == "Stone_granite":
            assert pose[2]+pose[6]/2 < skyline.plan.LOTS[lot]["low"], lot
    print("PASS", len(lots), "painted shells,", len(cellars), "cellars,", piers, "feet")


if __name__ == "__main__":
    main()
