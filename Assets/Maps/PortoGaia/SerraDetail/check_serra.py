"""Run with desktop Python and NumPy. These checks do not replace in-engine sweeps."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys
import types
from unittest.mock import patch

import numpy as np

import detail_serra as detail

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
PORTO = ROOT/'Assets/Maps/PortoGaia'
BASE = ROOT/'output/porto-renew-29'
RUN = ROOT/'output/porto-serradetail-team29'


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def site():
    sys.path[:0] = [str(PORTO/'Districts'), str(PORTO/'River/Facades')]
    import plan
    import facades
    with patch.dict(sys.modules, {'unreal': types.SimpleNamespace(),
                                  'placement': types.SimpleNamespace(tagged=None, v=None, TRACE=None)}):
        import access
    assert plan.SITES[2] == (295, 1., 1., detail.SCALE, 0., 0.)
    assert 295 not in facades.RUNTIME_SITES
    assert 295 not in read(PORTO/'River/game.json')['reserved']
    cx, cy, yaw = plan.axes(295)
    assert math.dist((cx, cy, plan.LOTS[295]['base']), np.array(detail.ORIGIN)/100) < .001
    assert yaw == 180
    actors = [a for a in read(BASE/'inventory.json') if 'Porto02' in a['tags']]
    assert len(actors) == 6 and all(a['solid'] for a in actors)
    church, = [a for a in actors if a['label'] == 'Porto02_SerraPilar']
    assert church['mesh'].split('.')[0] == detail.HOST
    assert church['yaw'] == yaw and math.dist(church['loc'], (cx, cy, 32.928)) < .001
    assert church['scale'] == [1,1,1]
    terrace, = [a for a in actors if a['label'] == 'Porto02_Terrace']
    assert np.allclose(terrace['ext'], [20.8, 12.72, 3.45])
    assert np.allclose(terrace['center'], [cx, cy-.68, 29.478])
    for i in range(4):
        step, = [a for a in actors if a['label'] == f'Porto02_Step{i}']
        assert np.allclose(step['loc'], [cx+8, cy+12.22+i*.36, 29.393-i*.085])
        assert np.allclose(step['ext'], [2.6,.18,3.365-.085*i])
    # Form a conservative 2D envelope for the protected lot and check the
    # actual neighbouring passage plans, including routes crossing its sides.
    lot = np.array(plan.outlines()[295])
    lo, hi = lot.min(0), lot.max(0)
    assert np.allclose(lo, (179.436,303.3)) and np.allclose(hi, (221.436,330.3))
    def distance(a, b):
        return float(np.linalg.norm(np.maximum(0., np.maximum(lo-b, a-hi)), axis=-1).min())
    links = PORTO/'StreetLinks'
    groups = read(links/'groups.json.gz')
    assert all(295 not in g['lots'] for g in groups)
    boxes = np.array([g['bounds'] for g in groups])
    clear = {'groups': distance(boxes[:,:2], boxes[:,2:])}
    for key in ('groups', 'paths'):
        paths = [np.array(a['walk'])[:,:2] for a in read(links/(key+'.json.gz'))]
        a, b = np.concatenate([p[:-1] for p in paths]), np.concatenate([p[1:] for p in paths])
        clear[key+'_walks'] = distance(np.minimum(a,b), np.maximum(a,b))
    fronts = read(links/'fronts.json.gz')
    assert all(g['lot'] != 295 for g in fronts)
    points = np.array([row[1:3] for g in fronts for row in g['parts']])
    clear['front_origins'] = distance(points, points)
    assert min(clear.values()) > .5, clear
    assert access.WALKS[2] == [[(-1940,y,0),(1940,y,0)] for y in (-1160,1170)]
    return {k: round(v, 3) for k,v in clear.items()}, access.WALKS[2]


def check_sources():
    shared = ROOT/'Assets/Shared/Materials'
    items = [r for r in read(shared/'catalog.json') if r['id'] in ('Dock07/stone','Dock07/lamp')]
    assert len(items) == 2
    for item in items:
        for key in ('basecolor', 'normal', 'dx', 'orm'):
            info = item['maps'][key]
            assert sha(shared/info['path']) == info['sha256']
    for path in [*detail.SURFACES.values(), detail.HOST]:
        assert (ROOT/'Content'/(path.removeprefix('/Game/')+'.uasset')).is_file()
    return {item['id']:item['scale_m'] for item in items}


def street_contact():
    """Evaluate the same triangle layers as StreetLinks.Ground at the three approaches."""
    river = PORTO/'River'
    base = read(river/'terrain.json')
    vertices = np.asarray(base['positions']).reshape(-1,3)[:, [0,2,1]]
    indices = np.asarray(base['indices']).reshape(-1,3)
    terrain = vertices[indices[np.fromfile(river/'surfaces.bin', 'u1') == 0]]
    with (river/'streets.bin').open('rb') as f:
        surfaces = [np.fromfile(f, '<f4', int.from_bytes(f.read(4), 'little')*9).reshape(-1,3,3)
                    for _ in range(6)]
        assert not f.read(1)
    # Keep only candidate triangles around the south lip before point tests.
    tri = np.concatenate([t[(t[:,:,0].max(1) >= 207) & (t[:,:,0].min(1) <= 210) &
                            (t[:,:,1].max(1) >= 330.3) & (t[:,:,1].min(1) <= 331)]
                          for t in (terrain, *surfaces)])
    a, b, c = tri.transpose(1,0,2)
    def cross(u, v):
        return u[:,0]*v[:,1]-u[:,1]*v[:,0]
    d = cross(b-a, c-a)
    drops = []
    for x in (675, 800, 925):
        q = np.array([detail.ORIGIN[0]+x, detail.ORIGIN[1]+1360])/100 - a[:,:2]
        u = np.divide(cross(q,c-a), d, out=np.zeros_like(d), where=d!=0)
        v = np.divide(cross(b-a,q), d, out=np.zeros_like(d), where=d!=0)
        valid = (d!=0) & (u>=0) & (v>=0) & (u+v<=1)
        heights = (a[:,2]+u*(b-a)[:,2]+v*(c-a)[:,2])[valid]
        assert len(heights), x
        drops.append(round(float(detail.ORIGIN[2]-heights.max()*100), 2))
    assert all(abs(d-68) < 24 for d in drops), drops
    return drops


def inspect(data, lod, walks):
    triangles = []
    counts = {}
    for family, levels in data.items():
        sections = []
        for slot, buf in levels[lod].items():
            values = np.asarray(buf).reshape(-1,3,8)
            assert np.isfinite(values).all()
            xyz, normals, uv = values[:,:,:3], values[:,:,3:6], values[:,:,6:]
            a, b, c = xyz.transpose(1,0,2)
            n = np.cross(b-a,c-a)
            area = np.linalg.norm(n,axis=1)
            assert area.min() > .001
            assert np.max(np.abs(normals-(n/area[:,None])[:,None,:])) < .001, (family, slot, lod)
            xyz[:,:,2] *= detail.SCALE if family == 'Orders' else 1.
            u, v = uv[:,1]-uv[:,0], uv[:,2]-uv[:,0]
            physical = np.linalg.norm(np.cross(b-a,c-a),axis=1)
            uv_area = np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])
            assert uv_area.min() > 0
            scale = 100 if slot == 'Iron' else 80
            assert np.max(np.abs(uv_area*scale**2/physical-1)) < .01, (family, lod, slot)
            sections.append(xyz)
        local = np.concatenate(sections)
        counts[family] = len(local)
        if family == 'Belvedere':
            # No rise in the sight line above the original 95 cm scaled wall.
            assert local[:,:,2].max() < 95*detail.SCALE
            behind = local.max(1)[:,2] < -32
            assert local[behind].min() >= -2090
            # All exterior retaining strips must have the cube behind them.
            p = local[behind].reshape(-1,3)
            assert (p[:,1] >= -1215).all() and (p[:,1] <= 1349.1).all()
            assert (p[np.abs(p[:,0])>2080,1] >= -1204).all()
        triangles.append(local)
    model = np.concatenate(triangles)
    assert (np.abs(model[:,:,:2]) < (2100,1350)).all()
    # World axes relative to the deck pivot after 180 degrees yaw.
    model[:,:,:2] *= -1
    low, high = model.min(1), model.max(1)
    def clearance(start, end, radius, bottom, top):
        active = (high[:,2]>=bottom) & (low[:,2]<=top)
        lower, upper = np.minimum(start,end), np.maximum(start,end)
        delta = np.maximum(0., np.maximum(lower-high[active,:2], low[active,:2]-upper))
        margin = np.linalg.norm(delta,axis=1).min()-radius
        assert margin > 0, (lod,start,end,margin)
        return round(float(margin), 2)
    # Triangle boxes vs the full swept bounding prism, not discrete waypoints.
    routes = [clearance(a[:2],b[:2],42,17,210) for a,b in walks]
    sides = [clearance((x,-1160),(x,1170),42,17,210) for x in (-1960,1960)]
    approach = [clearance((x,1380),(x,1180),42,-68,225) for x in (675,800,925)]
    # No addition within the complete original 520 x 144 cm stair.
    assert not np.any(((high[:,:2] > (540,1204)) & (low[:,:2] < (1060,1348))).all(1))
    return dict(triangles=counts, cross_clear_cm=routes, side_clear_cm=sides, stair_clear_cm=approach)


def main():
    clear, walks = site()
    data = detail._payload()
    levels = [inspect(data, lod, walks) for lod in range(3)]
    totals = [sum(i['triangles'].values()) for i in levels]
    assert 19000 > totals[0] > totals[1] > totals[2]
    base = read(BASE/'baseline/results.json')
    hashes = sorted({r['map'] for r in base.values()})
    current = sha(ROOT/'Content/Pryors/Maps/PortoGaia.umap')
    result = dict(levels=levels, totals=totals, sources_m=check_sources(), street_clear_m=clear,
                  street_drop_from_deck_cm=street_contact(), street_source_sha256=sha(PORTO/'River/streets.bin'),
                  mesh_sha256=sha(HERE/'SerraDetail.json.gz'), source_map_sha256=current,
                  baseline_map_sha256=hashes, matches_baseline=hashes == [current],
                  baseline_cameras=sorted(base), unreal_tested=False)
    RUN.mkdir(parents=True, exist_ok=True)
    (RUN/'open-perimeter.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
