"""Adapt the approved layout to the playable ground without extra rings or textures."""
import json
from pathlib import Path
from math import atan2, cos, exp, hypot, sin


def smooth(a, b, x):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


def lane_clearance(data):
    # Recover the two road centre lines directly from the paired ribbon edges.
    road = data["road"]
    centres = [((road[j]+road[j+5])/2, (road[j+1]+road[j+6])/2) for j in range(0, len(road), 10)]
    segments = [(a, b, x-a, y-b) for (a,b), (x,y) in zip(centres, centres[1:])
                if 0 < hypot(x-a, y-b) < 20]
    def distance(x, y):
        nearest = 1000.
        for a,b,u,v in segments:
            t = min(1., max(0., ((x-a)*u+(y-b)*v)/(u*u+v*v)))
            nearest = min(nearest, hypot(x-a-t*u, y-b-t*v))
        return nearest
    return distance


def adapt(data):
    land = data["land"]
    # The dirt ends at x = 8 +/- 27, y = 28 +/- 31. Join precisely at
    # all four corners, then transition to the rounded rings of the valley.
    for i in range(88):
        x, y = land[4*i:4*i+2]
        dx, dy = x-8, y-28
        k = max(abs(dx)/27, abs(dy)/31)
        dx, dy = dx/k, dy/k
        if i in (10, 34, 54, 78):
            dx, dy = (27 if dx > 0 else -27), (31 if dy > 0 else -31)
        land[4*i:4*i+3] = [8+dx, 28+dy, 0]
        land[4*(88+i)+2] = 0

    # Keep the full ground under the bridge. Decimate only the distant
    # rings and let the existing tree lines break up the horizon.
    rings = [*range(9), 10, 12, 14, 16, 19]
    data["land"] = [c for ring in rings for c in land[352*ring:352*(ring+1)]]
    data["landIndex"] = data["landIndex"][:(len(rings)-1)*88*6]
    land = data["land"]
    clearance = lane_clearance(data)
    for i in range(0, len(land), 4):
        x, y, z, ring = land[i:i+4]
        angle = atan2(x-8, y-28)
        # Keep the entire walkable rectangle level. Outside it, vary the
        # distance to the crest and break long tangents with overlapping banks.
        if 14 <= ring <= 50:
            free = smooth(8., 19., clearance(x, y))
            phase = angle + .065*sin(5*angle+.3)
            shift = 2.4*sin(5*phase+.7) + 1.6*cos(9*phase-.5)
            if ring == 14:
                # The last level contour follows the trigger, with a varying setback.
                radius = hypot(x-8, y-28)
                limit = min(40.65/max(abs(sin(angle)), .001), 44.65/max(abs(cos(angle)), .001))
                radius += free*(limit + 1.7 + .57*sin(6*phase) - radius)
                # A chord across a corner must also clear the square trigger.
                if abs(abs(sin(angle))-.67)<.045:
                    radius = max(radius, hypot(40,44)+.35)
                land[i:i+2] = [8+radius*sin(angle), 28+radius*cos(angle)]
            else:
                shoulder = .9 + .55*sin(6*phase+.4) + .36*cos(11*phase) + .18*sin(16*phase)
                bank = exp(-((ring-20-shift)/7.5)**2)
                land[i+2] += free * (max(.05, shoulder)*bank*smooth(14,19,ring) + .6*smooth(15,24,ring)*(1-smooth(24,40,ring)))
        elif 50 < ring < 420:
            # Several overlapping spurs in front of the painted ridges.
            # Warp their cross sections instead of repeating a radial wave.
            u, v = x + 12*sin(y/31), y + 15*cos(x/39)
            lift = sum(h*exp(-((u-a)/w)**2-((v-b)/d)**2) for a,b,w,d,h in (
                (106,172,46,36,19), (173,57,38,70,19), (-116,136,54,31,15),
                (-154,-29,48,54,21), (83,-123,37,56,17), (-58,-150,35,49,14),
                (15,252,95,50,27), (241,-85,74,68,31), (-260,110,66,100,26)))
            land[i+2] += min(lift, max(0., -z-2)) * smooth(12, 35, clearance(x,y))*smooth(50,90,ring)
        elif ring == 420:
            land[i+2] = min(z, -21)
        elif ring == 900:
            land[i+2] = max(-32, min(-7, z))
    # Apply the sculpted valley and its matching canopy layout as one revision.
    relief = json.loads(Path(__file__).with_name("relief.json").read_text())
    for offset, value in relief.pop("land"):
        land[offset] = value
    data.update(relief)
    return data
