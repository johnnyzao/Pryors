"""python check.py   Shape of the house, door, garage door and pieces at every level: faces, flicker, texels a metre, doorways, sizes and level ratios."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import ranch, props
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'casa-exterior/modelo')); from importlib.util import spec_from_file_location, module_from_spec
q = spec_from_file_location('homecheck', Path(__file__).resolve().parents[2]/'casa-exterior/modelo/check.py'); m = module_from_spec(q); q.loader.exec_module(m); flicker = m.flicker
PX = {k: (1024, 1024) for k in ('Brick', 'Roof', 'Wall', 'Boards', 'Lino', 'Concrete', 'Ceiling', 'Glass')} | {k: (1024, 2048) for k in ('Trim', 'Parts', 'Props')}
KEYS = ['House', 'Door', 'Gate', *props.ALL]


def bags(key, lod):
    if key == 'House': return ranch.house(lod)
    if key == 'Door': return {'Parts': ranch.leaf(lod)}, []
    if key == 'Gate':
        B = ranch.Bag()
        for b, at in ranch.gate(lod).values(): B.f += [([(p[0], p[1], p[2] + at[2]) for p in P], *r) for P, *r in b.f]
        return {'Props': B}, []
    s, f = props.ALL[key]; return {s: f(lod)}, []


def one(job):
    key, lod = job; B, doors = bags(key, lod); AP, AN, out, bad = [], [], [], 0
    for part, b in B.items():
        if not b.f: continue
        T = [([p[0], p[i], p[i + 1]], [u[0], u[i], u[i + 1]], np.mean([n[0], n[i], n[i + 1]], 0)) for p, u, n, _ in b.f for i in range(1, len(p) - 1)]; P, U, N = (np.array([t[k] for t in T]) for k in range(3)); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(g, axis=1)/2; f = g/(2*np.maximum(A, 1e-12)[:, None]); w, h = PX[part]
        e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; d = np.sqrt(abs(e1[:, 0]*e2[:, 1] - e1[:, 1]*e2[:, 0])/2*w*h/np.maximum(A, 1e-12)); o = np.argsort(d); c = np.cumsum(A[o])/A.sum(); thin, turned = int((A < 1e-7).sum()), int(((f*N).sum(1) <= .3).sum())
        if thin or turned: bad += 1; out.append(f'{part} THIN {thin} TURNED {turned} {P[(f*N).sum(1) <= .3][:2].mean(1).round(2).tolist()}')
        out.append(f'{part} {len(P)}t {d[o][np.searchsorted(c, .05)]:.0f}/{d[o][np.searchsorted(c, .5)]:.0f}'); AP.append(P); AN.append(f)
    P, N = np.concatenate(AP), np.concatenate(AN); fl = flicker(P, N); lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); block = []
    s = np.linspace(0, 1, 7); pts = np.concatenate([P[:, 0]*(1 - a - b) + P[:, 1]*a + P[:, 2]*b for a in s for b in s if a + b <= 1.001]) if doors else None
    for d in doors:
        at, al, n = (np.array(d[k][:2]) for k in ('at', 'along', 'out')); at = at - al*d['wide']/2 if d.get('gate') else at; q = pts[:, :2] - at; u, v = q@al, q@n; c = int(((u > .03) & (u < d['wide'] - .03) & (abs(v) < .9) & (pts[:, 2] > .06) & (pts[:, 2] < 2.35)).sum())
        if c: block.append((d['id'], c))
    return key, lod, len(P), out, fl, (hi - lo).round(2).tolist(), block, bad


if __name__ == '__main__':
    total, fail = {}, 0
    with ProcessPoolExecutor(6) as pool:
        for key, lod, n, out, fl, size, block, bad in pool.map(one, [(k, l) for k in KEYS for l in range(3)]):
            total.setdefault(key, []).append(n); ok = not (bad or fl[0] or block); fail += not ok; print('OK  ' if ok else 'FAIL', key, lod, n, size, '; '.join(out), f'| flicker {fl[0]} {fl[1]} | doorways {block}' if not ok else '')
    for k, t in total.items():
        ok = t[0] < 200 or (t[1] <= t[0]*.6 and t[2] <= t[0]*.35); fail += not ok
        if not ok: print('FAIL levels', k, t)
    print('ALL OK' if not fail else f'FAILED {fail}')
