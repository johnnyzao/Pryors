"""Project the installed Porto districts onto the original Paper II plate."""
import json
import math
from collections import Counter
from pathlib import Path
import runpy
import xml.etree.ElementTree as ET

PLAN = Path(__file__).resolve().parents[1] / "Assets/Maps/PortoGaia/Districts/plan.py"


def project(x, y):
    # PryorsPaperMap::Metres, relative to the centre of the sheet.
    return 1020 + y, 782 - x


def porto_plate(source):
    plan = runpy.run_path(str(PLAN))
    changes = plan["outlines"]()
    # Both previous stadium lots (215, 216) and the adjoining shells go.
    changes.update({i: [] for i in range(213, 220)})
    rx, ry = plan["STADIUM_RADII"]
    changes[213] = [plan["stadium_point"](rx * math.cos(t), ry * math.sin(t))
                    for t in (math.tau * i / 128 for i in range(128))]

    ET.register_namespace("", "http://www.w3.org/2000/svg")
    plate = ET.fromstring(source)
    # Paper II uses the same silhouette for the land fill and the three lines
    # surrounding it. Derive all four layers from the installed waterline.
    rings = json.loads((PLAN.parent/'Shore/paper_ii.json').read_bytes())
    assert len(rings)==2 and all(r[0]==r[-1] and len(r)>600 for r in rings)
    copies = Counter(p.get('d') for p in plate.findall('{*}path'))
    old, = [d for d,n in copies.items() if n==4 and len(d)>4000 and d.startswith('M842.04,')]
    outline = ''.join('M'+' '.join('%.2f,%.2f'%tuple(pt) for pt in r[:-1])+'Z' for r in rings)
    for path in plate.findall('{*}path'):
        if path.get('d')==old:
            path.set('d',outline)
    buildings = plate.find("{*}path[@fill='#716a5d']")
    paths = buildings.get("d").removesuffix("Z").split("Z")
    if len(paths) != len(plan["LOTS"]):
        raise ValueError("Paper II and Porto lot counts differ")
    for lot, points in changes.items():
        # Refuse to overwrite another lot if the underlying plate is reordered.
        original = [tuple(map(float, xy.split(","))) for xy in paths[lot][1:].split()]
        expected = [project(x, y) for x, y in plan["LOTS"][lot]["p"]]
        if len(original) != len(expected) or any(math.dist(a, b) > .01 for a, b in zip(original, expected)):
            raise ValueError(f"Paper II lot {lot} no longer matches the Porto plan")
        paths[lot] = "M" + " ".join("%.2f,%.2f" % project(x, y) for x, y in points) if points else ""
    buildings.set("d", "".join(path + "Z" for path in paths if path))

    # The outer edge goes under the street fills, so each approach stays open.
    x, y = project(*plan["JUNCTION"][:2])
    road = plate.find("{*}path[@id='r0-0']")
    border = plate.find("{*}path[@id='r1-0']")
    land = plate.find("{*}path[@fill='#b9af9d']")
    for before, radius, colour in ((road, 19.5, road.get("stroke")), (buildings, 8.66, land.get("fill"))):
        circle = ET.Element("circle", cx=str(x), cy=str(y), r=str(radius), fill=colour,
                            stroke=border.get("stroke"))
        circle.set("stroke-width", "1.5")
        plate.insert(list(plate).index(before), circle)
    # Paper II is shared by the full map and the minimap. Keep the 20 m
    # lower route under its 28 m upper neighbour and join the two new spans
    # at their street nodes, including the cut-back bank approaches.
    for layer in (1,0):
        model = plate.find("{*}path[@id='r%d-64']" % layer)
        assert float(model.get('stroke-width')) == 20+3*layer
        route = [(-485,-402)]
        for y in range(-386,417,4):
            t = max(0,min(1,(abs(y)-171.42)/(330-171.42)))
            route.append((-480-5.8*t*t*(3-2*t),y))
        route.extend([(-485.8,416),(-485,432)])
        for label,points in [('west',route),('east',[(400,-169.73),(400,169.73)])]:
            line = ET.Element(model.tag,model.attrib.copy())
            line.set('id',f'bridge-{layer}-{label}')
            line.set('d','M'+' '.join('%.2f,%.2f'%project(*q) for q in points))
            plate.insert(list(plate).index(model),line)
    return ET.tostring(plate, encoding="unicode")
