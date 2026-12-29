"""Ribeira laundry. Geometry in metres relative to the V3 wall or balcony."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RIVER = HERE.parent
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

TAG = 'Porto29'
ART = '/Game/Pryors/Art/Town/Laundry/'
# Street bays, counted from p0. Only fixed openings on the first upper floor.
SITES = {270: (4, 'Window1', 'LaundryMouzinho'),
         271: (5, 'Balcony', 'LaundryEstiva'),
         279: (1, 'Window1', 'LaundryMiragaia')}


def anchors():
    buildings = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings']
    reserved = json.loads((RIVER / 'game.json').read_text(encoding='utf8'))['reserved']
    for lot in sorted(facades.active_lots(SITES, reserved)):
        bay, opening, model = SITES[lot]
        building = buildings[lot]
        a, b, c = building['p'][:3]
        yaw = math.atan2(b[1]-a[1], b[0]-a[0])
        count = int(math.dist(a, b)/4.1)
        centre = tuple((v+w)/2 for v,w in zip(a,c))
        wall = tuple(v+(w-v)*(bay+.5)/count for v,w in zip(a,b))
        for kind, t in facades.parts(lot, building):
            x,y,z,_,_,_,angle = t
            if kind != opening or abs(angle-math.degrees(yaw)) > .001:
                continue
            if math.dist((x,y),wall) > .04 or not 3.4 < z-building['base'] < 4.3:
                continue
            offset = 0 if kind == 'Balcony' else .025
            yield lot, model, centre, kind, t, (x+offset*math.sin(yaw), y-offset*math.cos(yaw), z, angle)
            break


if __name__ == '__main__':
    rows = list(anchors())
    assert len(rows) == len(SITES)
    for row in rows:
        print(row)
