"""Check the full Guindais reservation in metres before placing the wall.

Run with uv run Tests/porto16_clearance.py. Native traces still check terrain
and individual props, which are absent from the street layout.
"""
# /// script
# dependencies = ["shapely>=2.1"]
# ///
import json
from math import hypot
from pathlib import Path

from shapely import LineString, Polygon


def check(layout):
    stairs = next(r for r in layout["roads"] if r["name"] == "Escadas dos Guindais")
    if stairs["p"][-2:] != [[99, -318], [209, -396]] or stairs["w"] != 6:
        raise ValueError("Guindais stair alignment changed. Survey the wall again.")

    def point(station, offset):
        length = hypot(110, 78)
        return (99 + (110 * station - 78 * offset) / length,
                -318 - (78 * station + 110 * offset) / length)

    wall = Polygon([point(27, 4.5), point(27, 8.5), point(53, 8.5), point(53, 4.5)])
    for group in ("roads", "access", "buildings", "squares"):
        gaps = []
        for index, item in enumerate(layout[group]):
            if group in ("roads", "access"):
                gap = wall.distance(LineString(item["p"])) - item["w"] / 2
            else:
                gap = wall.distance(Polygon(item["p"]))
            label = f"{group}[{index}] {item['name']}"
            if gap <= 0 or (item is stairs and gap < 1.5 - 1e-6):
                raise ValueError(f"{label} violates the reservation ({gap:.3f} m)")
            gaps.append((gap, label))
        gap, label = min(gaps)
        print(f"Nearest {label}: {gap:.3f} m")


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "Assets/Maps/PortoGaia/River/layout.json"
    check(json.loads(path.read_text(encoding="utf-8")))
