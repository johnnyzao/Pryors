"""Reproduce the survey and check fixtures, stock and review positions offline."""
from collections import Counter
import json
import math

import shapely as s

import install_shops as shops
import plan_shops as plan


def check_stock(trade, key, seed):
    seen = []
    for item, x, y, z in shops.stock(trade, key, seed):
        if item.startswith('Books'):
            depth, width, height = 28, 86, 30
        elif item.startswith('MarketRow'):
            depth, width = 32, 99
            height = (28, 21, 22, 23)[int(item[-1])]
        elif item.startswith('ShelfGoods'):
            depth, width = 10, 10
            height = {'Wine': 32, 'Whisky': 21, 'Rum': 23, 'Gin': 28}[item.split('_')[-1]]
        else:
            depth, width, height = shops.DISPLAYS['SM_'+item]['size_cm']
        d, w, h = shops.SIZES[key]
        assert abs(x)+depth/2 <= d/2 and abs(y)+width/2 <= w/2, (key, item)
        if key == 'WoodCrate':
            assert z == 89.5  # central planks below the raised end battens
        elif key in ('Bookcase', 'ShopShelf'):
            levels = shops.BOOKS if key == 'Bookcase' else shops.SHOP
            ceiling = levels[levels.index(z)+1] if z != levels[-1] else h
            assert z+height <= ceiling-3
        elif trade == 'Books':
            assert key == 'MarketWindow' and z in (60, 100)
        else:
            assert [x, y, z] in shops.DISPLAYS['SM_'+key]['slots_cm']
        box = s.box(x-depth/2, y-width/2, x+depth/2, y+width/2)
        assert not any(min(z+height, top) > max(z, low) and other.intersects(box)
                       for low, top, other in seen), (key, item)
        seen.append((z, z+height, box))
    assert seen


def check_canopy(row):
    cloth, left, brace, right, other, bar = shops.canopy(row)
    _, x, y, z, angle, sx, sy, sz = cloth
    slope = math.degrees(math.atan2(48*sz, 152*sy))
    assert 5 < slope < 9
    for beam, support in ((left, brace), (right, other)):
        assert abs(beam[-1] + slope) < .001
        assert beam[-2]*100 > 6*sz + 1
        assert abs(beam[3] - z - 30*sz) < .001
        assert beam[-3] > support[-3] and support[-1] > 0
        assert abs(math.dist(beam[1:3], (x, y)) - math.hypot(357*sx/2, 152*sy/2)) < .001
        assert abs(support[3]+17 - (z+54*sz-48*sz*.82-1)) < .001
    assert math.dist((x, y), bar[1:3]) + bar[5]*50 < 152*sy-.5


def check():
    rows = shops.sites()
    assert rows == plan.select(), 'Recheck the current map and refit the saved locations'
    assert len({r['lot'] for r in rows}) == len(rows)
    for bank in ('Ribeira', 'Gaia'):
        selected = [r for r in rows if r['bank'] == bank]
        assert {r['kind'] for r in selected} == set(plan.TRADES) and any(r['plinth'] for r in selected)
    batches = shops.batches(rows)
    assert batches == shops.batches(shops.sites())
    root = shops.HERE.parents[3]
    for key, bank in batches:
        path = shops.mesh(key)
        if key == shops.FRAME:
            assert path == '/Engine/BasicShapes/Cube'
            path = shops.IRON
        assert (root / 'Content' / (path.removeprefix('/Game/')+'.uasset')).is_file(), path
    gap = min(math.dist(a['wall'][:2], b['wall'][:2]) for a in rows for b in rows if a != b)
    assert gap >= 3600
    for row in rows:
        area = s.Polygon(row['polygon'])
        assert area.distance(plan.line(row['walk'])) > 110
        awning, *rest = shops.pieces(row)
        check_canopy(row)
        assert awning[3]-22*awning[-1] >= max(row['floor']) + 240
        if row['plinth']:
            assert awning[3]+57*awning[-1] < row['wall'][2]+58
        else:
            assert awning[3]+(51-48*41/137)*awning[-1] > row['wall'][2]+301
        for key, u, v in shops.furniture(row):
            d, w, h = shops.SIZES[key]
            for x in (-d/2, d/2):
                for y in (-w/2, w/2):
                    assert area.contains(s.Point(shops.position(row, u+x, v+y, 0)[:2]))
            check_stock(row['kind'], key, row['lot'])
        assert sum(piece[0] in shops.SIZES for piece in rest) == 2
    plan.review(rows)
    ids = list(map(int, (plan.OUT / 'lots.txt').read_text().splitlines()))
    assert sorted(ids) == sorted(s['lot'] for s in rows)
    assert len((plan.OUT / 'poses.txt').read_text().splitlines()) == len(ids)
    print(json.dumps(dict(sites=len(rows), streets=len({r['street'] for r in rows}),
                          trades=Counter(r['kind'] for r in rows), batches=len(batches),
                          instances=sum(map(len, batches.values())), closest_metres=round(gap/100, 2))))


if __name__ == '__main__':
    check()
