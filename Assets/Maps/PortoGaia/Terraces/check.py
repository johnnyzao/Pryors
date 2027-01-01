"""Check complete terraces, seat footprints and optional adjoining shop plans."""
import json
import math
import sys

import numpy as np
import shapely as s

from install_terraces import BLOCKING, REVIEW, batches, plan, require_coverage, scale
from plan_terraces import ROOT, frame, line, rect


def check(groups, shops=()):
    require_coverage(groups)
    assert len({g['name'] for g in groups}) == len(groups)
    shop_walls = [s.Polygon(sh['polygon']) for sh in shops]
    routes = [line(sh['walk']) for sh in shops] + [line(g['walk']) for g in groups]
    # Original dimensions of the three-place set, including napkins.
    assert 140*scale('HomeSupper_Table') < 135 and 85*scale('HomeSupper_Glasses') < 80
    clearances, areas, counts = [], [], set()
    empty = meals = 0
    for group in groups:
        for table in group['tables']:
            key, x, y, z, angle = table[0]
            timber = key == 'Table'
            assert key in ('PlasticTable', 'Table')
            surface = rect(np.array([x, y]), frame(angle), 80, 135) if timber else s.Point(x, y).buffer(46)
            boxes = [surface]
            dinners, bottles = [], []
            for kind, a, b, h, turn in table[1:]:
                if kind in BLOCKING:
                    assert 'Chair' in kind
                    chair = rect(np.array([a, b]), frame(turn), 53.01, 52.4)
                    assert all(not chair.intersects(other) for other in boxes), group['name']
                    boxes.append(chair)
                    continue
                assert abs((h-z)-(76 if timber else 73.5)) < .01, group['name']
                if kind.startswith('HomeSupper_'):
                    assert timber and [a, b] == [x, y]
                    assert abs(math.remainder(turn+90-angle, 180)) < .01
                    dinners.append(kind)
                else:
                    product = s.Point(a, b).buffer(4.35)
                    assert surface.contains(product)
                    assert all(not product.intersects(other) for other in bottles)
                    bottles.append(product)
            counts.add(len(boxes)-1)
            if dinners:
                meals += 1
                assert dinners == ['HomeSupper_Table', 'HomeSupper_Glasses'] and not bottles
            elif not bottles:
                empty += 1
            footprint = s.Point(x, y).buffer(126)
            assert all(footprint.contains(box) for box in boxes)
            assert all(not footprint.intersects(other) for other in areas)
            assert all(footprint.distance(wall) >= 100 for wall in shop_walls)
            clearances.append(min(footprint.distance(walk) for walk in routes))
            areas.append(footprint)
    assert counts == {2, 3, 4} and meals and empty
    assert min(clearances) >= 110, min(clearances)
    assert all(line(g['walk']).distance(wall) >= 110 for g in groups for wall in shop_walls)
    data = batches(groups)
    return dict(groups=len(groups), tables=len(areas), meals=meals, empty=empty,
                shop_count=len(shops), minimum_path_clearance_cm=round(min(clearances), 2),
                batches=len(data), instances=sum(map(len, data.values())))


if __name__ == '__main__':
    shops = json.loads((ROOT/'output/porto-shops/sites.json').read_bytes()) if '--shops' in sys.argv else []
    report = check(plan(), shops)
    REVIEW.mkdir(exist_ok=True, parents=True)
    (REVIEW/'offline.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print('PORTO_TERRACES PASS', report)
