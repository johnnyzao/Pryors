"""python doors.py   Every leaf against the hinge and swing of ShowDoors and TurnDoor, worked out from the plan as Doorways does."""
import json, math
bad = n = 0; plans = json.load(open('../propostas/homes.json', encoding='utf8'))
for k in ('f1', 'f2', 'f3', 'dono'):
    for i, d in enumerate(json.load(open(f'glb/{k}.json'))['doors']):
        ax = abs(d['along'][0]) > .5; out = d['out'][1 if ax else 0]; c = d['at'][0 if ax else 1] + d['wide']/2; mid = d['at'][1 if ax else 0] + out*.01
        pin = (c - d['wide']/2, mid - out*.02) if ax else (mid - out*.02, c - d['wide']/2)
        def leaf(x, y, turn):  # Mesh -> scale -> yaw -> pin turn -> plot
            y *= out if ax else -out; x *= d['wide']/1.6; q = 0 if ax else math.pi/2; x, y = x*math.cos(q) - y*math.sin(q), x*math.sin(q) + y*math.cos(q)
            x, y = (x, y + .01*out) if ax else (x + .01*out, y); q = math.radians(92*turn*(-out if ax else out)); return pin[0] + x*math.cos(q) - y*math.sin(q), pin[1] + x*math.sin(q) + y*math.cos(q)
        h, e, o, f = leaf(0, 0, 0), leaf(1.6, 0, 0), leaf(1.6, 0, 1), leaf(0, .05, 0); a = 0 if ax else 1
        ok = math.dist(h, d['at'][:2]) < .001 and abs(e[a] - h[a] - d['wide']) < .001 and (f[1 - a] - h[1 - a])*out > .049 and (o[1 - a] - h[1 - a])*out < -1.5 and d['flip'] == ((out if ax else -out) < 0) and d['along'][a] == 1
        bad += not ok; n += 1
        if not ok: print('FAIL', k, i, d, h, e, o, f)
print(n, 'doors', 'ALL OK' if not bad else f'{bad} FAILED')
