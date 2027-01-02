"""Retail shell, 24 by 25 m. Executed between the geometric helpers and export in build.py.
Wall openings remain clear even at the last LOD. All display fittings belong to inside.
"""

SHOP_SIGN = (0, -12.695, 3.55)
SHOP_LIGHTS_X = (-9.6, -4.8, 0, 4.8, 9.6)
SHOP_LIGHTS_Y = (-10, -6, -2, 2, 6, 10)
SHOP_FRONT = -12.5
SHOP_REAR = 12.5
SHOP_BAYS = ((2.25, 6.65), (7.05, 11.55))

def shop_glazing(side, index, left, right):
    """Clear low-iron glazing, aluminium perimeter, independent steel shutter and guides."""
    width = right - left
    cx = side * (left + right) * .5
    bottom = .56
    head = 3.06
    box('stone', cx, -12.407, .228, width, .214, .456)
    box('stone', cx, -12.427, .47, width + .036, .258, .052)
    box('navy', cx, -12.418, .525, width, .125, .07)
    box('navy', cx, -12.418, head, width, .128, .093)
    box('wall', cx, -12.399, 3.542, width, .198, .916)
    # Shopfront glass panes are spawned at runtime by APryorsShopGlass so they shatter and open.
    # Off-centre mullions keep the largest continuous panes over the merchandise.
    for offset in (-width*.5+.037, width*.5-.037, side*width*(.212 if index else -.224)):
        edge = abs(offset) > width*.4
        box('navy', cx+offset, -12.423, 1.81, .076 if edge else .049, .123, 2.5)
        if edge:
            box('lamp', cx+offset, -12.5, 1.81, .036, .039, 2.506, 1)
        else:
            box('steel', cx+offset, -12.488, 1.81, .018, .008, 2.5, 1)
    for z in (.563, 3.007):
        box('rubber', cx, -12.427, z, width-.15, .043, .016, 1)
    slats = ((4, 3), (3, 5))[side > 0][index]
    upper = 3.095
    length = slats*.074
    box('gate', cx, -12.509, upper-length*.5, width-.108, .038, length)
    box('lamp', cx, -12.523, upper-length, width-.104, .04, .027)
    for j in range(1, slats):
        box('lamp', cx, -12.529, upper-j*.074, width-.11, .006, .008, 1)
        box('steel', cx, -12.531, upper-j*.074+.009, width-.11, .006, .004, 0)
    for sign in (-1, 1):
        x = cx + sign*(width*.5-.253)
        bar('steel', (x, -12.523, upper-length+.022), (x, -12.55, upper-length+.022), .014, 0)
    # Shielded display light above the glass on the interior reveal.
    box('steel', cx, -12.29, 3.075, width-.12, .17, .081, 1)
    box('tube', cx, -12.29, 3.027, width-.245, .075, .017, 1)

def shop_portal(side, half):
    """A fixed open pair of sliding leaves parked on the exterior track."""
    y = side*12.4
    slab('stone', 0, y, 3.5, 2*half, .2, 1)
    box('navy', 0, side*12.48, 3.045, 2*half+.18, .111, .09)
    box('lamp', 0, side*12.557, 3.059, 4*half+.22, .098, .112)
    box('steel', 0, side*12.616, 3.041, 4*half+.232, .03, .025, 1)
    for s in (-1, 1):
        box('navy', s*(half+.045), side*12.474, 1.5, .09, .11, 3)
        x = s*(1.5*half+.044)
        y_leaf = side*12.572
        for sign in (-1, 1):
            box('navy', x+sign*(half*.5-.034), y_leaf, 1.5, .068, .06, 2.965)
        for z, h in ((.124, .209), (2.92, .124)):
            box('enamel', x, y_leaf, z, half, .065, h)
        if side < 0:
            # Front open sliding glass door leaves are spawned at runtime by APryorsShopGlass.
            for sign in (-1, 1):
                clash(x+sign*(half*.5-.034), y_leaf, 1.5, .068, .116, 2.965)
            for z, h in ((.124, .209), (2.92, .124)):
                clash(x, y_leaf, z, half, .116, h)
        else:
            box('gate', x, y_leaf, 1.534, half-.117, .045, 2.69)
            for i in range(7):
                box('steel', x, y_leaf+.029, .432+i*.352, half-.141, .012, .015, 1)
            clash(x, side*12.558, 1.5, half, .116, 3)
        hx = s*(half+.139)
        for z in (.904, 1.397):
            bar('steel', (hx,y_leaf,z), (hx,y_leaf+.086*side,z), .015, 0)
        bar('steel', (hx,y_leaf+.086*side,.902), (hx,y_leaf+.086*side,1.399), .019, 1)
    box('stone', 0, side*12.644, -.024, 2*half+.052, .30, .044)
    box('rubber', 0, side*11.708, .005, 2*half-.07, 1.13, .01, 1)
    for j in range(23):
        box('lamp', 0, side*(11.183+j*.047), .011, 2*half-.092, .01, .003, 0)

def retail_shell():
    global part
    part = 'Storefront'
    slab('floor', 0, 0, -.055, 24, 25, .11)
    slab('wall', 0, 0, 4.105, 24, 25, .21)
    for s in (-1,1):
        slab('wall', s*11.9, 0, 2, .2, 24.6, 4)
        slab('wall', s*6.75, 12.4, 2, 10.5, .20, 4)
        box('navy', s*11.786, 0, .065, .028, 24.596, .13)
        box('navy', s*6.648, 12.286, .065, 10.27, .028, .13)
        # Pier, plinth, mullion and header collisions leave the 8 shopfront glass panes open.
        for x, w in ((2.025,.45), (6.85,.40), (11.775,.45)):
            box('stone', x*s, -12.4, 2, w, .2, 4)
            box('stone', x*s, -12.507, .232, w, .016, .46, 1)
            clash(x*s, -12.405, 2, w, .24, 4)
        for i, bounds in enumerate(SHOP_BAYS):
            shop_glazing(s, i, *bounds)
            bw = bounds[1] - bounds[0]
            cx = s * (bounds[0] + bounds[1]) * .5
            clash(cx, -12.405, .28, bw, .24, .56)
            clash(cx, -12.405, 3.53, bw, .24, .94)
            clash(cx + s*bw*(.212 if i else -.224), -12.423, 1.81, .055, .14, 2.50)
    shop_portal(-1, 1.8)
    shop_portal(1, 1.5)

    part = 'Fascia'
    box('enamel', 0, -12.594, 3.55, 22.9, .164, .947)
    for z in (3.09, 4.012):
        box('lamp', 0, -12.686, z, 22.921, .038, .034)
    for i in (-1,1):
        box('lamp', i*11.44, -12.688, 3.551, .035, .04, .95)
        for j in range(14):
            box('steel', i*(.418+.811*j), -12.681, 3.142, .019, .012, .019, 0)
    # Radio blade at the west end and the alarm on the opposite end of the sign.
    x = -10.965
    box('lamp', x, -13.063, 3.53, .113, .795, .748)
    for z in (3.192, 3.87):
        box('bone', x, -13.063, z, .122, .746, .019, 1)
    for s in (-1,1):
        edge = x+.065*s
        box('navy', edge, -13.063, 3.534, .017, .706, .653)
        box('bone', edge+.012*s, -13.063, 3.52, .02, .512, .33)
        for i in range(5):
            box('navy', edge+.024*s, -13.063, 3.526+.029*i, .015, .466, .015, 1)
        for yr in (-13.258,-12.868):
            box('lamp', edge+.029*s, yr, 3.427, .016, .064, .064, 1, ('X',.785))
        bar('bone', (edge+.014*s,-12.863,3.654), (edge+.014*s,-13.197,3.80), .011, 1)
    box('bone', 10.91, -12.733, 3.57, .295, .131, .366)
    box('lens', 10.91, -12.804, 3.46, .221, .023, .071)
    for i in range(5):
        box('lamp', 10.91, -12.8, 3.598+i*.024, .175, .012, .01, 1)

    part = 'Interior lights'
    for x in SHOP_LIGHTS_X:
        box('steel', x, 0, 3.981, .046, 24.593, .038, 1)
        for y in SHOP_LIGHTS_Y:
            box('steel', x, y, 3.909, 1.92, .34, .116, 1)
            box('tube', x, y, 3.838, 1.79, .252, .028, 1)
            box('ivory', x, y, 3.816, 1.79, .019, .016, 0)
    for y in (-10, 2, 10):
        box('ivory', 0, y, 3.975, 23.577, .046, .039, 0)

    part = 'Services'
    for x in (-11.785,13.045):
        bar('steel', (x,-12.579,.03), (x,-12.579,4.21), .069, 2, 10)
        bar('steel', (x,-12.579,4.21), (x,-12.421,4.21), .069, 2, 10)
        for z in (.17,1.19,3.094,4.137):
            bar('lamp', (x,-12.579,z), (x,-12.579,z+.041), .08, 1, 10)
            box('lamp', x, -12.535, z, .187, .135, .037, 1)
    for i in range(4):
        last = None
        for j in range(40):
            x = -11.93+24.993*j/39
            point = (x, -12.576-i*.018, 4.109+i*.024+sin(j*.91+i*.3)*.035+(.14 if j<2 else 0))
            if last:
                bar('rubber', last, point, .012+i*.0017, 1 if i<2 else 0, 5)
            last = point
    for x in (-11.6,-7.2,-2.36,2.451,7.44,11.67):
        box('lamp', x, -12.561, 4.127, .053, .144, .173, 1)
    for x in (-11.683,11.677):
        box('lamp', x, 12.55, 1.642, .246, .136, .439, 1)
    # Cover the full width, including the independent residential entrance.
    part = 'Street'
    box('sidewalk', .6, -13.455, -.037, 25.18, 1.91, .046)
    for i in range(25):
        box('stone', .6+(i-12)*1.007, -14.533, -.066, 1.001, .25, .102)

retail_shell()
exec(compile((D/'upper.py').read_text(encoding='utf-8-sig'), 'upper.py', 'exec'), globals())
