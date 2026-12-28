"""Adapt the original shop kit without rebuilding or modifying any of its files.
Run in Blender 4.5 from the project root. All dimensions below are centimetres.
"""
import bpy
import importlib.util
import json
from math import sin, cos, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
OUT = PROJECT / 'output/PurpleJewellerXL/Stock'
OUT.mkdir(parents=True, exist_ok=True)
(HERE / 'fbx').mkdir(exist_ok=True)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('original_goods', HERE.parent / 'Goods/Build.py')
goods = importlib.util.module_from_spec(spec)
spec.loader.exec_module(goods)
# The material has already been loaded from Goods. Redirect only the export target.
goods.D = HERE
Part, circle, rect, panel, sides = goods.Part, goods.circle, goods.rect, goods.panel, goods.sides
shift, rotate, cylinder = goods.shift, goods.rotate, goods.cylinder
CENTRES = {'SteelWatch': -27, 'PearlNecklace': -1, 'GoldBar': 25.5, 'Ring': 42, 'RingStand': 42}


def steel_watch(level):
    watch = Part(level)
    centre = shift((0, 0, 10.4)) @ rotate(65, 'X')
    watch.t = centre
    # Short rounded shoulders end at either side of the display post.
    # A gilt centre link runs between the two wider stainless steel links.
    for start, end in ((-1.72, -.44), (.44, tau - 2.27)):
        num = max(2, round((end - start) / tau * (17, 12, 9)[level]))
        for i in range(num):
            a = start + (end - start) * i / num
            b = start + (end - start) * (i + 1) / num
            def row(ang, radius):
                return [(x, radius * sin(ang), radius * cos(ang)) for x in (-1.43, -.49, .49, 1.43)]
            sections = [(a, 4.38), (a + (b-a)*.16, 4.52), (b - (b-a)*.16, 4.52), (b, 4.38)]
            if level:
                sections = [(a, 4.52), (b, 4.52)]
            edges = [row(u, r) for u, r in sections]
            for low, high in zip(edges, edges[1:]):
                for k, finish in enumerate(('silver', 'gold', 'silver')):
                    watch.face([low[k], low[k + 1], high[k + 1], high[k]], finish)
            if level < 2:
                for k in (0, 3):
                    corners = [row(a, 4.03)[k], *[p[k] for p in edges], row(b, 4.03)[k]]
                    uv = [(0., 0.), *[((u-a)/(b-a), (r-4.03)/.49) for u, r in sections], (1., 0.)]
                    if k == 3:
                        corners.reverse()
                        uv.reverse()
                    watch.face(corners, 'silver', uv)
    # Octagonal shoulders, turned two-tone bezel and the original navy dial.
    n = (16, 12, 8)[level]
    def outline(r, z, facets):
        points = circle(r, r, z, n)
        if not facets:
            return points
        # Intersect radial samples with four squared shoulders and a bevel.
        result = []
        for x, y, _ in points:
            f = min(r / max(abs(x), abs(y)), r * 1.405 / (abs(x) + abs(y)))
            result.append((x * f, y * f, z))
        return result
    profile = [(2.33, 3.78, True), (2.65, 4.07, True), (2.65, 4.74, True),
               (2.46, 4.97, True), (2.27, 4.97, False), (2.18, 5.09, False)]
    if level:
        profile = [(2.65, 3.8, True), (2.65, 4.96, True), (2.18, 5.05, False)]
    rings = [outline(*p) for p in profile]
    for i, (low, high) in enumerate(zip(rings, rings[1:])):
        sides(watch, low, high, 'gold' if i == len(rings)-2 else 'silver')
    panel(watch, rings[-1], 'dial')
    panel(watch, rings[0], 'silver', False)
    if level < 2:
        watch.t = centre @ shift((2.55, 0., 4.5)) @ rotate(90, 'Y')
        cylinder(watch, .4, 0., .62, 'gold', (10, 6)[level])
    return watch


def pearl_necklace(level):
    pendant = Part(level)
    # Keep the contact path around the original velvet form including the rear.
    _, original = goods.necklace(level)
    pendant.faces.extend(f for f in original.faces if f[1] == 'braid')
    assert len(pendant.faces) == (182, 80, 36)[level]
    # The nacre follows a pear profile. A turned gilt cup captures the narrow end.
    n = (12, 8, 8)[level]
    profile = [(7.36, .34), (7.55, .91), (8.04, 1.49), (8.84, 1.84),
               (9.52, 1.79), (10.48, 1.47), (11.79, .71), (12.02, .62)]
    profile = [profile[i] for i in ((0, 1, 2, 3, 4, 5, 6), (0, 2, 3, 5, 6), (0, 3, 6))[level]]
    pendant.t = shift((0., -8.36, 0.))
    rings = [circle(radius, radius, height, n) for height, radius in profile]
    for i, (low, high) in enumerate(zip(rings, rings[1:])):
        sides(pendant, low, high, 'pearl', True, (profile[i][0]-7.36)/4.66, (profile[i+1][0]-7.36)/4.66)
    panel(pendant, rings[0], 'pearl', False)
    cap = [(.86, 11.6, 0.), (.91, 11.85, 0.), (.56, 12.35, 0.), (.31, 12.55, .03),
           (.29, 13.11, .13), (.59, 14.34, .96)]
    if level:
        cap = [cap[i] for i in [0, 3, 5]]
    cups = [[(x, y + off, z) for x, y, z in circle(r, r, h, (6, 6, 4)[level])] for r, h, off in cap]
    for low, high in zip(cups, cups[1:]):
        sides(pendant, low, high, 'gold', True)
    panel(pendant, cups[-1], 'gold')
    return pendant


def bullion(level):
    bar = Part(level)
    # A single ingot, with the rounded lower lip and clean sloping sides of the inventory original.
    profile = [(8.86, 3.86, .32, 0.), (9., 4., .36, .13),
               (8.97, 3.97, .35, .29), (8.18, 3.17, .29, 4.24),
               (8.08, 3.07, .27, 4.41), (7.9, 2.89, .22, 4.5)]
    if level:
        profile = [(9., 4., .36, 0.), (8.18, 3.17, .29, 4.24), (7.9, 2.89, .22, 4.5)]
    if level == 2:
        rings = [[(sx * x, sy * y, z) for sx, sy in [(-1,-1), (1,-1), (1,1), (-1,1)]]
                 for x, y, z in [(9., 4., 0.), (8.05, 3.05, 4.5)]]
    else:
        rings = [goods.octagon(*row) for row in profile]
    panel(bar, rings[0], 'gold', False)
    for low, high in zip(rings, rings[1:]):
        sides(bar, low, high, 'gold', False, low[0][2]/4.5, high[0][2]/4.5, False)
    panel(bar, rings[-1], 'gold')
    return bar


def build():
    for level in range(3):
        case, ring = goods.ringbox(level)
        # Retain the bevel's rear limit on the flat distant lid.
        if level:
            for vertices, *_ in case.faces:
                for point in vertices:
                    point.y = min(point.y, 7.1255)
        stock = {'SteelWatch': steel_watch(level), 'PearlNecklace': pearl_necklace(level),
                 'GoldBar': bullion(level), 'Ring': ring, 'RingStand': case}
        models = [goods.export(part, name, level, (CENTRES[name], 0, 0)) for name, part in stock.items()]
        bpy.ops.object.select_all(action='DESELECT')
        for ob in models:
            ob.select_set(True)
            ob.name = ob.name.replace('SM_PJ_', 'SM_PJStock_')
        bpy.context.view_layer.objects.active = models[0]
        bpy.ops.export_scene.gltf(filepath=str(HERE / f'SM_PJStock_LOD{level}.glb'), use_selection=True,
                                  export_tangents=True, export_image_format='AUTO')
        for ob in models:
            ob.name = ob.name.replace('SM_PJStock_', 'SM_PJ_')
            ob.hide_render = level > 0
            ob.hide_set(level > 0)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'Stock.blend'))
    (HERE / 'fbx/geometry.json').write_text(json.dumps(goods.report, indent=2))
    bounds = []
    for name in CENTRES:
        b = goods.report['SM_PJ_' + name + '_L0']
        bounds.append([[x+p for x, p in zip(b[key], (CENTRES[name], 0, 0))] for key in ('lo', 'hi')])
    size = [round(max(b[1][i] for b in bounds)-min(b[0][i] for b in bounds), 3) for i in (1, 0, 2)]
    (HERE / 'prop.json').write_text(json.dumps(dict(id='PJStock', family=goods.FAMILY, content='PurpleJeweller/Stock',
                                                 size_cm=size, mount='counter', budget=2500), indent=2))
    print('STOCK TOTALS', [(key, info['tris']) for key, info in goods.report.items()])


if __name__ == '__main__':
    build()
