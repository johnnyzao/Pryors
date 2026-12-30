"""Fittings anchored to the existing market shells. All dimensions in local cm."""
from math import cos, sin, pi, tau

IRON, STEEL, SAGE, CLOTH = 'Iron', 'Fittings', 'GreenCanvas', 'Canvas'
ENAMEL, STONE, BASE = 'Enamel', 'Granite', 'Plinth'
SIDES = (-1, 1)


def awning(g, x, y, z, side, width, reach, fall, cloth, mount):
    """Cassette, taut cloth, pressed bound edges, tension arms and a scalloped skirt."""
    box, bar = g.box, g.bar
    half = width/2
    toe = y+side*reach
    bar(IRON, (x-half-3,y,z-4), (x+half+3,y,z-4), 6, 8)
    for s in SIDES:
        u = x+s*(half-6)
        inner = y-side*mount
        box(IRON, u, inner, z-27, 8, 8, 66)
        bar(STEEL, (u,inner,z-4), (u,y,z-4), 3)
        bar(IRON, (u,inner,z-53), (u,toe,z-fall-4), 2)
        bar(STEEL, (u-4,inner,z-53), (u+4,inner,z-53), 3.6)
        bar(IRON, (u,inner,z-53), (u,y+side*reach*.35,z-5-fall*.35), 2.5)
    # Tilt both faces through the three sections of the sag, keeping the soffit.
    def panel(a, b, key):
        g.loft(key, [[(xx, y+side*reach*t, z-fall*t-sag-h)
                     for xx, h in ((a,0), (b,0), (b,1.35), (a,1.35))]
                    for t, sag in ((0,0), (.35,3.8), (.74,2.4), (1,0))])
    panel(x-half+6, x+half-6, cloth)
    border = CLOTH if cloth == SAGE else SAGE
    for s in SIDES:
        panel(*sorted((x+s*(half-6), x+s*half)), border)
    bar(STEEL, (x-half-1,toe,z-fall-3), (x+half+1,toe,z-fall-3), 2.4)
    scallops = round(width/41)
    edge = []
    for i in range(4*scallops+1):
        u = x-half+width*i/(4*scallops)
        edge.append(((u,z-fall), (u,z-fall-14-4.5*sin((i%4)*pi/4))))
    g.band(cloth, toe+side*1.1, 2.2, edge)


def lantern(g, x, y, z, side):
    """Fixed opal lantern above a pier. No new light or emissive material."""
    box, bar = g.box, g.bar
    front = y+side*31
    box(IRON, x, y, z+7, 13, 7, 46, 1.4)
    bar(IRON, (x,y,z+22), (x,front,z+22), 3.5)
    bar(STEEL, (x,y,z-5), (x,y+side*19,z+22), 1.8)
    bar(IRON, (x,front,z+16), (x,front,z+24), 4.4)
    def ring(h, radius):
        return [(x+radius*cos(i*tau/8), front+radius*sin(i*tau/8), z+h) for i in range(8)]
    g.loft(IRON, [ring(11,17), ring(14,17), ring(19,6)])
    g.loft(ENAMEL, [ring(-15,8.5), ring(12,13)])
    g.loft(IRON, [ring(-21,4), ring(-16,11), ring(-13,11)])
    for i in range(0,8,2):
        bar(IRON, ring(-14,9)[i], ring(12,14)[i], 1.25, 4)


def bolhao_portal(g, side):
    box, bar, arch = g.box, g.bar, g.arch
    y = side*951
    # The arc follows the outside of the existing opening. Nothing below the
    # impost projects into the door. The upper gallery is open behind it.
    arch(IRON, 0, y, 277, 219, 4.5, 9, 0, pi, 32)
    arch(STONE, 0, side*950, 277, 245, 9, 14, 0, pi, 32)
    for j in range(1,12):
        if j == 6:
            continue
        a = j*pi/12
        arch(BASE, 0, side*949, 277, 224, 21, 6, a-.008, a+.008, 1)
    for sign in SIDES:
        x = sign*241
        box(STONE, x, side*950, 275, 48, 16, 15, 3)
        box(BASE, x, side*949, 262, 43, 13, 11, 1.8)
        box(IRON, sign*224, side*949, 132, 6, 6, 247)
        for z in (38, 129, 226):
            box(STEEL, sign*225, side*952, z, 9, 4, 9)
        lantern(g, sign*283, side*957, 308, side)
        for x in (283, 347):
            for d in (-10, 0, 10):
                bar(STONE, (sign*x+d,side*956,125), (sign*x+d,side*956,655), 2, 5)
    for key, width, high, depth in ((BASE,34,73,18), (STONE,26,63,26)):
        g.loft(key, [[(u*width*factor, v, h) for u, v in
                      ((-1,side*944),(1,side*944),(1,side*(944+depth)),(-1,side*(944+depth)))]
                     for factor, h in ((.64, 472), (1, 472+high))])
    # Cast rosette in the blank masonry cartouche, with moulded stone returns.
    for z in (565, 630):
        box(STONE, 0, side*944, z, 459, 11, 7, 1.2)
    for s in SIDES:
        box(STONE, s*226, side*944, 597.5, 7, 11, 58)
        box(STONE, s*132, side*942, 597.5, 154, 11, 13, 1.5)
        for x in (62, 207):
            bar(BASE, (x*s,side*944,598), (x*s,side*951,598), 9, 8)
    arch(BASE, 0, side*945, 598, 23, 8, 18, 0, tau, 16)
    for i in range(8):
        x, z = 13*cos(i*pi/4), 598+13*sin(i*pi/4)
        bar(STONE, (x,side*939,z), (x,side*951,z), 6, 6)
    bar(BASE, (0,side*938,598), (0,side*955,598), 8, 8)


def gallery(g, side):
    """Cast spandrels spring from the existing iron columns, clear of the stair landings."""
    box, bar = g.box, g.bar
    y = side*625
    for x in (-1070, -720, -360, 360, 720, 1070):
        for z, r, h in ((66,13,6), (276,11,8), (311,16,6)):
            bar(STEEL if z == 276 else IRON, (x,side*635,z), (x,side*635,z+h), r, 8)
        for s in SIDES:
            # Sit just forward of the original diagonal brace.
            g.arch(IRON, x+s*91, y, 241, 80, 5, 5,
                   pi/2 if s == 1 else 0, pi if s == 1 else pi/2, 7)
            bar(IRON, (x+s*7,y,245), (x+s*7,y,320), 4)
            bar(IRON, (x+s*11,y,246), (x+s*6,side*635,246), 3)
            g.arch(IRON, x+s*29, y, 302, 11, 3, 5, 0, tau, 9)
    box(IRON, 0, y, 330, 2160, 15, 9)
    box(STEEL, 0, side*607, 354, 2160, 5, 5)
    # Capitals at roof level, outside the usable width of the gallery.
    for x in (-1278, -960, -640, -320, 0, 320, 640, 960, 1278):
        bar(IRON, (x,side*619,605), (x,side*619,618), 11)
        box(IRON, x, side*619, 682, 30, 25, 14, 2)
        for s in SIDES:
            bar(IRON, (x,side*619,650), (x+s*45,side*619,688), 2.4, 5)
            if abs(x+s*114) < 1285:
                g.arch(IRON, x+s*114, side*614, 580, 105, 5, 6,
                       pi/2 if s == 1 else 0, pi if s == 1 else pi/2, 6)
    box(IRON, 0, side*611, 693, 2570, 12, 12)


def bolhao_island(g, x, s, index):
    y = s*270
    box, bar = g.box, g.bar
    # The balance and hanging braids face the cross aisle. The longer
    # valance faces away from them. The worktop, stock and till stay visible.
    mat = CLOTH if index in (0, 3, 5, 6) else SAGE
    for t in SIDES:
        v = y+t*83
        drop = (21 if s == t else 11) + (index%3)*2
        g.band(mat, v, 2, [((x-151+302*i/32, 262),
                             (x-151+302*i/32, 259-drop-3*sin((i%4)*pi/4))) for i in range(33)])
        bar(IRON, (x-152,v,258), (x+152,v,258), 2.6)
        # Bumper below the existing ledge, attached by the two flanking eyes.
        bar(STEEL, (x-141,y+t*82,71), (x+141,y+t*82,71), 2)
        for dx in (-136,-44,44,136):
            box(IRON, x+dx, y+t*79, 68, 5, 8, 10)
        # Recessed refrigeration grille in the ceramic frontage.
        offset = 77 if (index+t) % 3 else -77
        box(IRON, x+offset, y+t*78.5, 44, 80, 2, 25)
        for j in range(4):
            box(STEEL, x+offset, y+t*80, 35+j*6, 74, 2, 2.4)
        for u in (-143, 143):
            bar(IRON, (x+u,y+t*72,221), (x+u*.80,y+t*72,250), 2, 5)
            bar(STEEL, (x+u,y+t*72,125), (x+u,y+t*72,138), 3.5)
    # Integrated translucent-looking porcelain diffuser and gasket under the canopy.
    box(IRON, x, y, 254, 145, 22, 6)
    box(ENAMEL, x, y, 250, 140, 16, 3)


def bolhao(outside, inside):
    for side in SIDES:
        outside.group(f'Portal {side}', side)
        bolhao_portal(outside, side)
        inside.group(f'Gallery {side}', side+12)
        gallery(inside, side)
        for direction in SIDES:
            for j in range(2):
                k = j+2*(direction > 0)+4*(side > 0)
                x = direction*(557.5+406*j)
                outside.group(f'Double shopfront {k}', k+4)
                fabric = SAGE if direction*side > 0 else CLOTH
                reach = (97, 88, 59, 82, 103, 106, 92, 63)[k]
                awning(outside, x, side*962, 331, side, 351, reach, 24+reach*.16, fabric, 14)
                for u in (x-101.5, x+101.5):
                    # Lower sash grip and fixed slatted ventilator in each masonry base.
                    outside.box(IRON, u, side*946, 41, 106, 7, 32, 1)
                    for h in (32, 41, 50):
                        outside.box(BASE, u, side*950, h, 99, 3, 4)
                    outside.box(IRON, u, side*945, 144, 135, 5, 6)
                    outside.box(STEEL, u, side*947, 144, 12, 4, 11)
                    outside.box(IRON, u+5*direction, side*950, 146, 16, 3, 3)
        for j, x in enumerate((-890,-380,380,890)):
            index = j+4*(side > 0)
            inside.group(f'Fresh counter {index}', index+1)
            bolhao_island(inside, x, side, index)


def beira_gate(g, side):
    box, bar = g.box, g.bar
    y = -550 if side < 0 else 650
    # The existing lintel and panes stay put. Carry the circular window grille
    # over the entrance, departing from it only at the two folded door stops.
    for i in range(-2,3):
        x = i*72
        g.arch(IRON, x, y+side*8, 323, 23, 3.5, 8, 0, tau, 12)
        for z in (297, 349):
            box(IRON, x, y+side*7, z, 7, 9, 8)
        for t in SIDES:
            bar(STEEL, (x+t*17,y+side*10,306), (x-t*17,y+side*10,340), 1.65, 5)
    for s in SIDES:
        x = s*231
        lantern(g, x, y+side*35, 271, side)
        box(STONE, x, y+side*34, 69, 51, 10, 13, 2)
        box(STONE, x, y+side*34, 385, 53, 12, 12, 2)
        box(BASE, s*205, y+side*32, 180, 9, 8, 356)
        for k in (0,1,2):
            box(IRON, s*(203+7*k), y+side*(36+k%2*4), 147, 4, 8, 253)
        for k in (47, 147, 251):
            box(STEEL, s*210, y+side*44, k, 19, 5, 5)
        # Diagonal braces for the projecting hood, entirely on the jambs.
        bar(IRON, (s*208,y+side*32,311), (s*208,y+side*65,357), 3)
    box(IRON, 0, y+side*44, 356, 435, 47, 6)
    box(STEEL, 0, y+side*67, 358, 441, 7, 7, 1)


def west_gate(g):
    """The west stair is open. The eastern glazed door remains visually distinct."""
    box, bar = g.box, g.bar
    for s in SIDES:
        box(BASE, -1830, s*149, 158, 16, 23, 316, 3)
        for z, height in ((29,58), (75,12), (282,12), (302,16)):
            box(STONE, -1835, s*149, z, 22, 32, height, 2)
        bar(IRON, (-1838,s*148,255), (-1894,s*148,316), 3.2)
        bar(IRON, (-1838,s*148,274), (-1878,s*148,316), 2)
        box(IRON, -1837, s*149, 257, 9, 13, 49)
    box(IRON, -1853, 0, 318, 81, 336, 7)
    box(STEEL, -1895, 0, 319, 6, 341, 10, 1.2)
    for i in range(-4,5):
        box(IRON, -1854, i*37, 311, 76, 5, 8)
    box(STONE, -1831, 0, 348, 28, 335, 17, 3)
    for a,b in ((-507,-179),(186,594)):
        # Fixed rail behind the stepped hoods on the two closed side bays.
        for z in (142, 252, 310):
            box(IRON, -1834, (a+b)/2, z, 7, b-a+5, 6)
        box(STONE, -1833, (a+b)/2, 320, 16, b-a+18, 12, 2)
        for y in range(a+30, b-15, 46):
            for sign in SIDES:
                bar(IRON, (-1835,y+sign*21,253), (-1835,y-sign*21,309), 1.65, 5)


def bar_fit(g, x, index):
    box, bar = g.box, g.bar
    # A wipeable edge, two distinct access covers and a short low kick rail.
    # Stay under the lips of the UCX counter at local Y 357..451.
    box(IRON, x, 361, 93, 390, 5, 8)
    bar(STEEL, (x-193,359,97), (x+193,359,97), 2.5)
    for s in SIDES:
        box(IRON, x+s*190, 362, 55, 6, 5, 87)
        cx = x+s*116
        box(IRON, cx, 362, 52, 91, 4, 53)
        box(STEEL, cx, 359.8, 52, 85, 2.5, 48)
        if (s > 0) == (index % 2 == 0):
            for h in (39,46,53,60,67):
                box(IRON, cx, 358, h, 75, 2.5, 3)
        else:
            box(STEEL, cx, 357.5, 67, 27, 4, 5)
        box(STEEL, x+s*54, 362, 20, 6, 8, 10)
    bar(STEEL, (x-60,359,20), (x+60,359,20), 2.5)
    # Back-bar steel bottle stops. The actual bottle rows are at Y 600.
    for t in (-173, 173):
        box(IRON, x+t, 579, 166, 5, 7, 138)
    for h in (125,169,212):
        bar(IRON, (x-174,579,h), (x+174,579,h), 1.65)
    # Drink service at three bays, a clear work surface at the other three.
    # The existing kitchen equipment is centred within 56 cm of X 0.
    if index in (0, 2, 5):
        u = x + (106 if index == 0 else -106)
        box(STEEL, u, 397, 107, 67, 38, 3, 1.1)
        for j in range(6):
            box(IRON, u-24+j*9.6, 400, 108.7, 5, 24, 1.2)
        bar(STEEL, (u,382,107), (u,382,152), 6, 10)
        bar(IRON, (u-24,382,151), (u+24,382,151), 5, 8)
        for t in (-14, 14):
            bar(STEEL, (u+t,382,151), (u+t,400,151), 3)
            bar(STEEL, (u+t,399,152), (u+t,400,143), 2.2)
            bar(IRON, (u+t,393,151), (u+t,396,163), 2.5)
    # Shallow extraction fascia, clear of the existing overhead lighting.
    box(IRON, x, 451, 225, 273, 17, 34)
    for z in (215,223,231):
        box(STEEL, x, 441, z, 258, 3, 3)
    for sign in SIDES:
        box(IRON, x+sign*72, 440, 224, 6, 5, 29)
        bar(IRON, (x+sign*182,380,206), (x+sign*144,380,244), 2.7)


def fruit_fit(g, x, index):
    box, bar = g.box, g.bar
    # Match the local fruit stands after their 90-degree turn. Do not cover
    # the produce: the central supports occupy the dividing boards.
    for u in (-198, 0, 198):
        box(IRON, x+u, -432, 160, 4, 6, 165)
        box(STEEL, x+u, -432, 97, 6, 8, 12)
        bar(IRON, (x+u,-432,201), (x+u,-388,242), 2)
    for u in (-100, 100):
        for dx in (-94, 94):
            box(IRON, x+u+dx, -371, 35, 6, 3.5, 62)
        box(STEEL, x+u, -370, 66, 197, 3, 3)
    # Retracted shade under the outer edge, well behind the numbered face.
    cloth = SAGE if index in (1, 2, 5) else CLOTH
    bar(cloth, (x-192,-454,236), (x+192,-454,236), 6.5, 8)
    for u in (-176, -63, 63, 176):
        box(IRON, x+u, -454, 235, 6, 16, 15)


def beira_rio(outside, inside):
    box = outside.box
    for side in SIDES:
        outside.group(f'Pediment entrance {side}', side)
        beira_gate(outside, side)
        for s in SIDES:
            for j in range(5):
                x = s*(378+316*j)
                k = j+5*(s > 0)+10*(side > 0)
                if side < 0 or j in (0,2,4):
                    # Pier sockets avoid the downpipes at abs(X) 540 and 1740.
                    outside.group(f'Terrace bay {k}', k+7)
                    depth = (207,224,184,212,162)[j] if side < 0 else (118,0,85,0,109)[j]
                    fabric = CLOTH if side < 0 else SAGE
                    centre, width = (x+s*12,269) if j == 0 else (x,293)
                    awning(outside, centre, -585 if side < 0 else 685, 308, side,
                           width, depth, 24+depth*.095, fabric, 14)
                if side > 0:
                    continue
                outside.group(f'Quay course {k}', k+25)
                # Retaining wall with small framed air bricks and granite sill returns.
                box(STONE, x, -871, -10, 315, 11, 12, 2)
                box(BASE, x, -872, -79, 136, 8, 43)
                box(IRON, x, -877, -79, 121, 5, 29)
                for pos in (-45,-23,0,23,45):
                    box(BASE, x+pos, -880, -79, 4, 5, 30)
                box(STONE, x, -877, -100, 149, 14, 7, 2)
    outside.group('West stair canopy', 40)
    west_gate(outside)
    for index, x in enumerate((-1410, -1000, -590, 590, 1000, 1410)):
        inside.group(f'Service bar {index}', index+1)
        bar_fit(inside, x, index)
        inside.group(f'Produce frame {index}', index+7)
        fruit_fit(inside, x, index)
