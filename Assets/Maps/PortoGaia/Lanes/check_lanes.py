"""Offline geometry regression. Run before the coordinated editor pass."""
from collections import Counter
import json
import math

import numpy as np

from install_lanes import SOLIDS, batches, coverage, plan, write_review
from plan_lanes import CITY, OUT, PROFILES, line, normal, rect, s


def geometry(row):
    kind, x, y, z, angle, pitch, length, width, height = row
    axis = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    p = math.radians(pitch)
    centre = np.array([x, y]) - axis*(height*50*math.sin(p))
    top = z + height*50*math.cos(p)
    area = rect(centre, axis, length*100*math.cos(p), width*100)
    return area, lambda point: top + ((point-centre) @ axis)*math.tan(p)


def check(groups):
    coverage(groups)
    assert len({g['id'] for g in groups}) == len(groups)
    assert {g['style'] for g in groups} == set(PROFILES)
    yards = json.loads((CITY / 'ServiceYards/yards.json').read_bytes())
    pads = []
    for row in yards:
        x, y, z, angle = row['pose']
        axis = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        pads.append(rect(np.array([x, y])*100 + axis*70, axis, 330, 480))
    walks = s.STRtree([line(g['walk']) for g in groups])
    clearance, grade, deviation, service = [], [], [], []
    for g in groups:
        assert g['grates']*13 == sum(k == 'Iron' for k, *_ in g['parts'])
        assert all(min(p[-3:]) > 0 and abs(p[5]) < 17 for p in g['parts'])
        geometry_rows = [geometry(part) for part in g['parts']]
        shape = s.union_all([a for a, _ in geometry_rows])
        service.append(min(shape.distance(r) for r in pads))
        clearance.append(shape.distance(walks.geometries[walks.nearest(shape)]))
        path = np.diff(np.asarray(g['walk']), axis=0)
        grade.append(max(abs(path[:, 2])/np.linalg.norm(path[:, :2], axis=1)))
        for x, y, z, top in g['probes']:
            point = s.Point(x, y)
            actual = max(height(np.array([x, y])) for p, (box, height) in zip(g['parts'], geometry_rows)
                         if p[0] in SOLIDS and box.contains(point))
            deviation.append(abs(actual-top))
            assert .5 < actual-z < 43, (g['id'], actual, z)
        if g['style'] == 'Flores':
            assert g['lots'] == [450, 451] and g['grates'] == 3
            assert max(top-z for _, _, z, top in g['probes']) < 13
            assert all(p[-1] < .02 for p in g['parts'] if p[0] == 'Iron')
    assert min(service) > 3 and min(clearance) > 73 and max(grade) < .211
    assert max(deviation) < .05, max(deviation)
    layers = batches(groups)
    return dict(passages=len(groups), banks=dict(Counter(g['bank'] for g in groups)),
                profiles=dict(Counter(g['style'] for g in groups)),
                instances=sum(map(len, layers.values())), batches=len(layers),
                grates=sum(g['grates'] for g in groups), probes=len(deviation),
                minimum_walk_clearance_cm=round(min(clearance), 2),
                minimum_service_pad_clearance_cm=round(min(service), 2),
                max_grade=round(float(max(grade)), 4), max_surface_error_cm=round(float(max(deviation)), 4))


if __name__ == '__main__':
    sites = plan()
    report = check(sites)
    write_review(sites)
    (OUT / 'offline.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print('PORTO_LANES PASS', report)
