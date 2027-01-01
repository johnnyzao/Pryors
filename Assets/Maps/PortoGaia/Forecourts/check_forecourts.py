"""Verify the stored plan, its stair contacts and the two pedestrian networks."""
from collections import Counter
import itertools
import json
import math
from pathlib import Path

import install_forecourts as u

ROOT = Path(__file__).resolve().parents[4]


def check():
    rows = u.sites()
    ids = [row['lot'] for row in rows]
    assert 93 in ids and len(ids) == len(set(ids))
    assert len({row['style'] for row in rows}) == 10
    for a,b in itertools.combinations(rows,2):
        gap = math.dist(a['wall'],b['wall'])
        assert gap >= (5000 if a['style']==b['style'] else 2200), (a['lot'],b['lot'],gap)
    groups = u.batches(rows)
    for (key,_),poses in groups.items():
        assert len(set(map(tuple,poses))) == len(poses)
        assert all(min(pose[5:])>0 and all(map(math.isfinite,pose)) for pose in poses)
        for path in (u.SURFACES.get(key),u.mesh(key)):
            if path and path.startswith('/Game/'):
                assert (ROOT/'Content'/(path[6:]+'.uasset')).exists(),path
    for row in rows:
        pieces = u.pieces(row)
        for x,y,z in row['stops']:
            planes = []
            for key,px,py,pz,yaw,pitch,w,d,h in pieces:
                if key not in u.SOLIDS or pitch:
                    continue
                a = math.radians(yaw)
                c,s = math.cos(a),math.sin(a)
                if abs((x-px)*c+(y-py)*s)<50*w and abs((y-py)*c-(x-px)*s)<50*d:
                    planes.append(pz+50*h)
            assert planes and abs(max(planes)-z)<.05,(row['lot'],x,y,z,planes)
    proof = ROOT/'output/porto-forecourts'
    if (proof/'ids.json').exists():
        assert json.loads((proof/'ids.json').read_bytes()) == ids
        assert len((proof/'poses.txt').read_text().splitlines()) == len(ids)
    for name in ('porto-hill-links','porto-lanes'):
        path = ROOT/'output'/name/'footprints.json'
        if path.exists():
            import shapely as s
            paths = json.loads(path.read_bytes())
            obstacles = s.STRtree([s.Polygon(r['polygon']) for r in paths])
            for row in rows:
                assert not obstacles.query(s.Polygon(row['polygon']),predicate='intersects').size
                assert not obstacles.query(s.LineString(row['walk']),predicate='dwithin',distance=62).size
    print(dict(sites=len(rows), banks=dict(Counter(r['bank'] for r in rows)),
               batches=len(groups), instances=sum(map(len,groups.values())),
               contacts=sum(len(r['stops']) for r in rows)))


if __name__ == '__main__':
    check()
