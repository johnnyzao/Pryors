"""Three residential storeys, an enclosed stair entrance and roof services.
Use the dimensions of the original bays throughout the wider apartment frontage.
"""
def private_stair():
    global part
    part = 'Residential entrance'
    box('wall', 12.6, 1.00, 2.105, 1.2, 23, 4.21)
    box('stone', 12.6, -11.5, .045, 1.2, 2, .09)
    box('stone', 12.6, -11.5, 3.494, 1.2, 2, 1.432)
    clash(12.6, 0, 2.105, 1.2, 25, 4.21)
    for x in (12.056,13.144):
        box('stone', x, -11.5, 1.432, .112, 2, 2.704)
    for i in range(7):
        h = .17*(i+1)
        box('stone', 12.60, -12.104+.249*i, .09+h/2, .963, .25, h)
        box('wall', 12.60, -12.133+.249*i, .091+h, .971, .225, .025, 1)
    bar('lamp', (13.025,-12.16,1.054), (13.025,-10.50,2.2), .024, 1, 8)
    box('tube', 12.6, -11.98, 2.755, .34, .34, .045, 1)
    for x in (12.139,12.595,13.061):
        box('steel', x, -12.43, 1.23, .055, .079, 2.31)
    for z in (.143,1.032,2.332,2.727):
        box('steel', 12.6, -12.433, z, .972, .078, .073)
    for x in (12.138,13.062):
        box('steel', x, -12.43, 2.527, .055, .079, .404)
    face('clear', [(12.132,-12.422,.15),(13.068,-12.422,.15),(13.068,-12.422,2.73),(12.132,-12.422,2.73)])
    box('steel', 12.671, -12.482, 1.134, .028, .034, .21, 1)
    box('ivory', 12.054, -12.488, 1.294, .096, .023, .255, 1)
    for j in range(4):
        box('lamp', 12.055, -12.499, 1.252+.042*j, .065, .002, .013, 0)

def apartment_front(x, base, span, blind, level, bay):
    """The deeper winter garden wraps the second floor at the left of the central pier."""
    enclosed = blind is None
    y = -12.242 if enclosed else -11.452
    width = span-.19 if enclosed else min(4.49, span-.83)
    h = 2.41 if enclosed else 2.13
    centre = base+.163+h*.5
    left = x-width/2
    top = centre+h*.5
    box('lamp', x, y, centre, width+.099, .119, h+.074)
    face('glass', [(x+u,y-.071,centre+v) for u,v in
                   ((-width*.5,-h*.5),(width*.5,-h*.5),(width*.5,h*.5),(-width*.5,h*.5))])
    for sign in (-1, 1):
        widths = (.56,.84,.72,.44,.60,.77,.31)
        reach = widths[(2*level+bay+3*int(sign>0))%len(widths)]
        cx = x+sign*(width*.5-reach*.5-.03)
        box('wall', cx, y-.089, centre, reach, .012, h-.064, 1)
        for t in range(5):
            box('ivory', cx+(t-2)*reach*.185, y-.10, centre, reach*.047, .016, h-.077, 0)
    stops = (0,.145,.32,.54,.772,1) if enclosed else (0,.258,.512,.788,1)
    for k in stops:
        box('steel', left+k*width, y-.123, centre, .068 if k in (0,1,.512,.54) else .045, .057, h)
    for rail in (centre-h*.5,top):
        box('steel', x, y-.123, rail, width+.067, .07, .05)
    if enclosed:
        box('steel', x, y-.131, top-.394, width, .058, .061)
        for u in (.251,.67):
            box('steel', left+u*width, y-.126, centre-.188, .035, .067, h-.40, 1)
        for sign in (-1,1):
            box('steel', x+sign*(width*.5-.012), -11.93, base+1.336, .053, .822, 2.361, 1)
    else:
        for i,length in enumerate(blind):
            if length<.01:
                continue
            u = x+(-.244 if not i else .256)*width
            w = (.505 if not i else .482)*width
            box('bone', u, y-.16, top-length*.5, w, .036, length)
            box('steel', u, y-.184, top-length, w, .026, .043, 1)
            for j in range(1,int(length/.067)+1):
                box('stone', u, y-.182, top-.067*j, w, .012, .013, 1)
    box('stone', x, y-.067, base+.158, width+.153, .276, .067, 1)

def balcony(x, width, z):
    box('wall', x, -11.928, z+.082, width, 1.125, .164)
    box('stone', x, -12.398, z+.425, width, .194, .59)
    box('ivory', x, -12.409, z+.731, width+.012, .178, .043, 1)
    box('stone', x, -12.415, z+.079, width+.018, .166, .154)
    for dz in (.88,1.059):
        box('lamp', x, -12.449, z+dz, width-.056, .043, .043)
    for offset in (-width*.5+.068,0,width*.5-.068):
        box('lamp', x+offset, -12.45, z+.896, .038, .038, .339)

def condenser(x,z):
    # Condenser with a steel cage on feet seated on the balcony slab.
    box('wall', x, -12.051, z, .731, .461, .545)
    for dx in (-.229,.229):
        box('steel', x+dx, -11.975, z-.317, .051, .618, .119, 1)
        box('steel', x+dx, -11.901, z-.637, .042, .044, .572, 1)
    box('steel', x+.252, -12.286, z+.197, .132, .013, .024, 0)
    y = -12.286
    x -= .087
    r = .214
    pts = [(x+r*cos(j*pi/10),y,z+r*sin(j*pi/10)) for j in range(21)]
    for j in range(20):
        face('lamp', [(x,y,z),pts[j],pts[j+1]], 1)
        bar('steel', pts[j], pts[j+1], .008, 0, 5)
    for i in range(-4,5):
        d = i*.042
        chord = (r*r-d*d)**.5
        bar('steel', (x+d,y-.012,z-chord), (x+d,y-.012,z+chord), .004, 0, 4)
        bar('steel', (x-chord,y-.012,z+d), (x+chord,y-.012,z+d), .004, 0, 4)

def upper_storeys():
    global part
    part = 'Upper floor'
    box('wall', .6, .516, 8.28, 25.2, 23.868, 8.14)
    clash(.6, 0, 8.555, 25.2, 25, 8.69)
    for x in (-11.802,13.002):
        box('stone', x, -11.878, 8.28, .396, .962, 8.14)
    for x,w in ((-5.7,.806),(.6,1.146),(6.9,.806)):
        box('brick', x, -11.935, 8.28, w, 1.114, 8.14)
    blinds = (
        ((.38,.13), (.085,.06), (.858,1.03), (.045,.17)),
        ((1.16,.65), None, (.715,.093), (.198,.24)),
        ((.23,.061), (.62,.765), (.087,.078), None))
    for level,z in enumerate((4.21,6.89,9.57)):
        for bay,(x,span) in enumerate(((-8.859,5.58),(-2.635,5.41),(3.835,5.41),(10.059,5.58))):
            balcony(x, span, z)
            apartment_front(x, z, span, blinds[level][bay], level, bay)
        # Rear elevation opens onto the alley.
        for x in (-10.19,-7.12,-4.06,-.992,2.193,5.260,8.321,11.39):
            box('stone', x, 12.459, z+1.475, 2.357, .042, 1.71)
            face('glass', [(x+dx,12.489,z+dz) for dx,dz in
                           ((1.106,.692),(-1.106,.692),(-1.106,2.262),(1.106,2.262))])
            box('steel', x, 12.492, z+1.477, .046, .016, 1.59, 1)
            box('ivory', x, 12.49, z+.664, 2.344, .019, .062, 1)
    # The roof follows the enlarged plan. Two small flues serve the apartment pairs.
    box('wall', .6, 0, 12.35, 25.192, 24.98, .204)
    for side in (-1,1):
        box('stone', .6, side*12.378, 12.585, 25.2, .242, .566)
        box('ivory', .6, side*12.365, 12.878, 25.2, .27, .044)
        box('stone', .6+side*12.486, 0, 12.585, .228, 24.52, .566)
        box('ivory', .6+side*12.47, 0, 12.878, .26, 24.46, .044)
    for x,y in ((11.627,-10.12),(-7.23,7.56)):
        box('stone', x, y, 12.946, .68, .622, 1.015)
        box('lamp', x, y, 13.544, .551, .517, .213)
        for z in (13.50,13.57,13.655):
            box('stone', x, y, z, .718, .67, .044 if z<13.65 else .07, 2 if z>13.65 else 1)
        clash(x, y, 13.064, .718, .67, 1.25)
    part = 'Residential services'
    condenser(6.038,7.976)
    condenser(-10.963,5.296)
    for x in (-11.785,13.045):
        bar('steel', (x,-12.421,4.21), (x,-12.421,12.621), .065, 2, 10)
        box('lamp', x, -12.399, 12.645, .193, .199, .122)
        for i in range(6):
            z = 4.429+i*1.52
            bar('lamp', (x,-12.421,z), (x,-12.421,z+.046), .077, 1, 10)
            box('lamp', x, -12.353, z+.018, .196, .059, .034, 1)

private_stair()
upper_storeys()
