"""Upper apartment in villa-local centimetres. The full west landing stays open."""

from math import cos, pi, sin


def furnish(g):
    box, old, beam, face, lod = (g[name] for name in ('box', 'old', 'beam', 'face', 'lod'))
    floor, ceiling = 428, 827
    blocks, lights, extras = [], [], []
    items = [[16, 2640, 1069, floor, -90], [7, 1710, 1158, floor, 90],
             [0, 1302, 1690, floor, 0], [1, 1218, 1920, floor, 180]]

    def solid(x0, y0, x1, y1, top):
        blocks.append([x0, y0, floor, x1, y1, top])

    def home(piece, x, y, z=floor, yaw=0):
        extras.append(['SM_' + piece, x, y, z, yaw])

    # The long wall carries the reference library and the master suite storage.
    box('Plaster', 2194, 1121, 627.5, 1568, 22, 399, skip='etu')
    solid(1410, 1110, 2978, 1132, ceiling)
    box('walnut', 1410, 1121, 627.5, 8, 32, 399, skip='tu')
    for s in (-1, 1):
        for z, h, d, tag in ((437, 18, 5, 'walnut'), (718, 7, 6, 'walnut'),
                             (810, 8, 12, 'walnut'), (819, 9, 20, 'wood')):
            box(tag, 2196, 1121 + s * (11 + d / 2), z, 1562, d, h, skip='b' if s < 0 else 'f')
    # A shorter rail across the dressing area ends clear of the rear glazing.
    box('Plaster', 1260, 1845, 627.5, 22, 550, 399, skip='tu')
    solid(1249, 1570, 1271, 2120, ceiling)
    for y in (1570, 2120):
        box('walnut', 1260, y, 627.5, 32, 8, 399, skip='tu')
    for s in (-1, 1):
        for z, h, d in ((436, 16, 4), (712, 8, 6), (816, 20, 12)):
            box('walnut', 1260 + s * (11 + d / 2), 1845, z, d, 542, h, skip='w' if s > 0 else 'e')
    if lod < 2:
        old('OldSwitch', 1406, 1121, 546, 180)
        old('OldSwitch', 1260, 1566, 546, -90)
        old('OldSocket', 2430, 1110, 465, -90)
        old('OldSocket', 1780, 1132, 466, 90)

    # Spread the light over the table, reading bays and private end of the suite.
    for x, y in ((1050, 500), (1810, 525), (2600, 675), (1750, 1600), (2570, 1640)):
        old('OldLamp', x, y, ceiling, 0, (1.25, 1.25, 1.32))
        lights.append([x, y, 725, 760, 420])
        if lod < 2:
            beam('walnut', (x, y, 821), (x, y, 826.9), 35, 18)
            beam('brass', (x, y, 818), (x, y, 821), 29, 18)

    # Five book bays, a central radio and a brass sunburst around the dial.
    box('walnut', 1860, 1085, 469, 830, 50, 82, skip='but')
    box('wood', 1860, 1082, 512, 834, 56, 4, skip='b')
    box('dark', 1860, 1107, 612, 830, 6, 196, skip='btu')
    box('walnut', 1860, 1080, 714, 838, 60, 8, skip='b')
    solid(1445, 1054, 2275, 1110, 718)
    for x in (1448, 1613, 1778, 1942, 2107, 2272):
        box('walnut', x, 1079, 612, 6, 50, 196, skip='btu')
    if lod < 2:
        for i in range(10):
            x = 1491 + 82 * i
            box('wood', x, 1058, 474, 80, 4, 66, skip='b')
            box('brass', x + (-28 if i % 2 else 28), 1054.5, 492, 3, 3, 12, skip='b')
    tones = ('p_green', 'walnut', 'p_char', 'p_cream', 'p_navy', 'wood', 'p_sage')
    for col, cx in enumerate((1530.5, 1695.5, 2024.5, 2189.5)):
        for row, base in enumerate((514, 563, 612, 661)):
            if row:
                box('wood', cx, 1079, base - 2, 159, 50, 4, skip='bwe')
            seed = col * 7 + row * 3
            # Gaps break the runs of spines. Merge neighbours at street distance.
            for left, count in ((cx - 74, 6 + seed % 4), (cx + 20, 5 + seed % 3)):
                group = (1, 3, count)[lod]
                for start in range(0, count, group):
                    n = min(group, count - start)
                    h = 26 + (seed * 7 + start * 13) % 15
                    d = 21 + (seed * 3 + start * 7) % 9
                    x = left + 7.3 * (start + n * .5)
                    box(tones[(seed + start * 3) % 7], x, 1095 - d / 2, base + h / 2,
                        7.3 * n - .42, d, h, skip='bu')
                    if not lod and start % 3 == 0:
                        box('brass', x, 1094.8 - d, base + h - 6, 5.2, .4, 1.6, skip='bwetu')
    box('walnut', 1860, 1075, 532, 84, 32, 36, skip='u')
    face('K_radio', [(1820, 1058.8, 516), (1900, 1058.8, 516),
                     (1900, 1058.8, 548), (1820, 1058.8, 548)])
    if not lod:
        for x in (1826, 1894):
            beam('brass', (x, 1058.5, 522), (x, 1055, 522), 2.8, 8)
        for x in (1802, 1918):
            box('walnut', x, 1075, 528, 20, 28, 28, skip='u')
            box('grille', x, 1060.5, 528, 16, 1, 24, skip='b')
    n = (32, 20, 12)[lod]
    beam('walnut', (1860, 1104, 628), (1860, 1092, 628), 45, n)
    beam('brass', (1860, 1092, 628), (1860, 1090, 628), 42, n)
    ring = [(cos(2 * pi * i / n), sin(2 * pi * i / n)) for i in range(n)]
    face('K_clock', [(1860 + x * 39, 1089.8, 628 + z * 39) for x, z in ring], ring)
    if lod < 2:
        for i in range(24):
            a = i * pi / 12
            ends = [(1860 + r * cos(a), 1098, 628 + r * sin(a)) for r in (44, 71 if i % 2 == 0 else 57)]
            beam('brass', *ends, 1.4, 4, False)

    # The desk drawer faces the front windows. Its chair is pulled to one side.
    old('OldLaptop', 2624, 1071, 504.1, -86)
    home('HomePictureBay', 2640, 1110, 590, -90)
    home('HomePlant', 2345, 1045)
    if lod < 2:
        old('OldNotes', 2678, 1067, 503.8, -16, (.85, .85, 1))
        old('OldMug', 2588, 1081, 504, 171)
        old('OldNewsFolded', 2784, 928, floor, -13)

    def chair(x, y, angle):
        old('OldChair', x, y, floor, angle)
        solid(x - 25, y - 25, x + 25, y + 25, 517)
    chair(2760, 1020, 142)

    # Dinner for eight. Two stepped bases leave the corners free for the end chairs.
    solid(1580, 452, 1980, 588, 505)
    box('K_topwood', 1780, 520, 502, 400, 136, 6)
    box('walnut', 1780, 520, 493.5, 378, 117, 11, skip='t')
    if lod < 2:
        box('brass', 1780, 520, 499.8, 400.3, 136.3, 1.4, skip='tu')
    for x in (1664, 1896):
        box('walnut', x, 520, 431, 67, 93, 6, skip='u')
        box('wood', x, 520, 461, 49, 78, 54, skip='tu')
        if not lod:
            box('brass', x, 520, 437, 50, 79, 3, skip='tu')
    for i, x in enumerate((1650, 1780, 1910)):
        chair(x, 415 - i * 4, 84 + 5 * i)
        chair(x, 628 + i * 5, -81 - 7 * i)
    chair(1538, 518, -4)
    chair(2026, 517, 169)
    if lod < 2:
        old('OldNewsOpen', 1903, 547, 504.8, -94)
        old('OldMug', 1940, 533, 505, 14)
        old('OldMug', 1688, 555, 505, 155)
        old('OldBottle', 1787, 520, 505, 38)
        old('OldBottle', 1771, 525, 505, -32)
        for x, y in ((1648, 553), (1656, 485), (1776, 484)):
            box('K_linen', x, y, 505.21, 40, 30, .4, -.04, skip='u')
            beam('K_plate', (x, y, 505.41), (x, y, 506.5), 12, 14 if not lod else 8)

    # A pair of reading bays. The long axes of the rugs and tables follow the view.
    def reading(x, y, angle):
        home('LivingRug', x, y, floor, 90)
        home('LivingLowTable', x, y, floor + 1, 0)
        solid(x - 32, y - 60, x + 32, y + 60, 471)
        for side in (-1, 1):
            cx = x + side * 115
            home('LivingArmchair', cx, y - 8, floor + 1, (180 if side > 0 else 0) - side * angle)
            solid(cx - 40, y - 48, cx + 40, y + 32, 522)
        home('HomeFloorLamp', x - 118, y - 133)
        if lod < 2:
            old('OldNewsFolded', x, y - 14, 471, angle)
            old('OldMug', x + 3, y + 25, 471, 43)
    reading(1075, 335, 17)
    reading(2120, 1870, 9)
    home('HomePlant', 917, 110)
    home('HomePlant', 2910, 160)
    home('HomePlant', 1350, 2100)

    # A fitted window seat below the sill. The trunk front has inset timber panels.
    def window_seat(x, y, width, front):
        solid(x - width / 2, y - 32, x + width / 2, y + 32, 478)
        box('walnut', x, y, 447, width, 64, 38, skip='tu')
        for s in (-1, 1):
            dx = x + s * width / 4
            box('p_sage', dx, y, 472, width / 2 - 2, 65, 12, skip='u')
            if lod < 2:
                box('wood', dx, y + front * 33, 444, width / 2 - 9, 2, 23)
                box('brass', dx, y + front * 35, 444, 21, 2, 3)
        if lod < 2:
            old('OldNewsFolded', x - 58, y + 4, 478, 9)
    window_seat(2480, 74, 385, 1)
    window_seat(2640, 2125, 316, -1)

    # A cedar dressing screen, drawers on one side and a seat on the other.
    old('OldMirror', 1271, 1690, 540, 0, (1, 1.12, 1.3))
    old('OldMirror', 1249, 1920, 514, 180)
    home('LivingArmchair', 1085, 1745, floor, -141)
    solid(1045, 1705, 1125, 1785, 521)
    home('HomePictureBottle', 1249, 1680, 578, 180)
    if lod < 2:
        old('OldMug', 1215, 1913, 480, 92)
        old('OldNewsFolded', 1303, 1692, 518, 88)
    # The long built-in wardrobe leaves the safe door and its approach unobstructed.
    solid(1920, 1132, 2514, 1206, 706)
    box('walnut', 2217, 1169, 566, 594, 62, 276, skip='fu')
    box('wood', 2217, 1172, 705, 600, 70, 7, skip='f')
    for i in range(10):
        x = 1956 + i * 58
        box('wood' if (i // 2) % 2 else 'walnut', x, 1202, 567, 56, 4, 252, skip='f')
        if lod < 2:
            box('brass', x + (22 if i % 2 == 0 else -22), 1206, 537, 2.4, 4, 35, skip='f')
    home('HomePictureBoat', 1710, 1132, 558, 90)
    home('HomePlant', 1500, 1220)

    # Timber bed surround and paired side tables, under the side window sill line.
    old('OldBed', 2966, 1630, floor, 180, (1.12, 1.28, 1.12))
    solid(2715, 1517, 2966, 1743, 506)
    home('LivingRug', 2612, 1630)
    box('walnut', 2972, 1630, 467, 11, 445, 78, skip='eu')
    for s in (-1, 1):
        cy = 1630 + 157 * s
        solid(2908, cy - 33, 2966, cy + 33, 486)
        box('walnut', 2937, cy, 454, 58, 66, 52, skip='tu')
        box('K_topstone', 2937, cy, 483, 60, 68, 6, skip='u')
        if lod < 2:
            box('wood', 2907, cy, 457, 2, 61, 32, skip='e')
            box('brass', 2905, cy, 458, 2, 18, 3, skip='e')
            beam('brass', (2941, cy, 486), (2941, cy, 489), 12, 12)
            beam('brass', (2941, cy, 489), (2941, cy, 518), 2, 8)
            beam('K_linen', (2941, cy, 518), (2941, cy, 544), 17, 16)
    if lod < 2:
        old('OldNewsFolded', 2740, 1450, floor, -19)
        old('OldBoxShut', 2550, 1179, floor, -8)
        old('OldBoxOpen', 2630, 1196, floor, 0)

    shots = [['salon', 935, 712, 603, -10, -5],
             ['library', 2110, 370, 598, 107, -4],
             ['desk', 2550, 776, 590, 73, -12],
             ['suite', 1650, 1470, 597, 11, -5],
             ['dressing', 1850, 1910, 590, -142, -7]]
    return dict(blocks=blocks, lights=lights, items=items, extras=extras, shots=shots)


if __name__ == '__main__':
    # Emit the same geometry contract for the town assembly without loading Blender.
    import json

    def omit(*args, **kwargs):
        pass
    print(json.dumps(furnish(dict(lod=0, box=omit, old=omit, beam=omit, face=omit)), indent=2))
