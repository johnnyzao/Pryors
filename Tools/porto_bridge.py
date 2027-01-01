"""Ponte Luís I. Positions and dimensions are in metres."""
from collections import defaultdict
from math import atan2, degrees, dist, hypot


def pieces(plan, banks=(-1,1)):
    if __package__:
        from .porto_quays import END, returns
    else:
        from porto_quays import END, returns
    for road in plan["roads"]:
        if road["kind"] not in ("upper", "lower"):
            continue
        (x, y), (u, v) = road["p"][0], road["p"][-1]
        if road["kind"] == "lower":
            # Route nodes stay at the junction centres. Physical spans stop at the bank.
            if -1 in banks:
                y = -END
            if 1 in banks:
                v = END
            for bank in banks:
                yield from returns(bank)
        z, width = road["z"], road["w"]
        length = hypot(u-x, v-y)
        dx, dy = (u-x)/length, (v-y)/length
        yaw = degrees(atan2(dy, dx))

        def strip(finish, offset, breadth, height, level, solid=True, along=0, size=length):
            return (finish, (x+u)/2-dy*offset+dx*along, (y+v)/2+dx*offset+dy*along,
                    level, size, breadth, height, yaw, 0, solid)

        yield strip("Road", 0, width, 1, z-.5)
        for side in (-1, 1):
            yield strip("Walk", side*width*.45, width*.1, .18, z)
            yield strip("Iron", side*(width/2-.16), .32, 1.18, z+.59)
            yield strip("Granite", side*(width*.4+.095), .20, .098, z+.046, False, size=length-.02)
            yield strip("White", side*(width*.4-.32), .12, .008, z+.003, False, size=length-.4)
        for i in range(-int((length/2-1.5)/9), int((length/2-1.5)/9)+1):
            yield strip("White", 0, .14, .008, z+.003, False, i*9, 3)

    def beam(a, b, width, finish="Iron"):
        x, y, z = a
        u, v, t = b
        return (finish, (x+u)/2, (y+v)/2, (z+t)/2, dist(a,b), width, width,
                degrees(atan2(v-y,u-x)), degrees(atan2(t-z,hypot(u-x,v-y))), True)

    for x in (-11.1, 11.1):
        for y in range(-120, 120, 6):
            a = 40.8-37.3*(y/120)**2
            b = 40.8-37.3*((y+6)/120)**2
            for h in (0, -3.3):
                yield beam((x,y,a+h), (x,y+6,b+h), .8)
            yield beam((x,y,a), (x,y+6,b-3.3), .32)
            yield beam((x,y,a-3.3), (x,y+6,b), .32)
            if y % 12 == 0:
                yield beam((x,y,a), (x,y,44), .6)
        for y in (-300,-240,-180,-120,120,180,240,300):
            yield beam((x,y,-3), (x,y,44), 2, "Granite")


def assemble_bridge(api, plan):
    groups = defaultdict(list)
    for finish, *coords, solid in pieces(plan):
        groups[finish, solid].append(api["transform"](*coords))
    cube = api["load"]("/Engine/BasicShapes/Cube")
    for (finish, solid), transforms in groups.items():
        material = api["load"]("/Game/Pryors/Environments/PortoBridge/M_Bridge_" + finish)
        label = "Ponte Luis I " + finish + ("" if solid else " detail")
        api["group"](label, cube, material, transforms, solid_block=solid,
                     shadow=solid, extra=["PortoBridge"])
