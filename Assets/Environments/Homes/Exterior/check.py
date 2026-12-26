"""python check.py [f1 ...]  Shape of every home and level: plan kept, faces, sizes, flicker, texels a metre, doors free to turn."""
import sys, math, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import homes
PX = dict(Walls=(2048, 1024), Roof=(1024, 1024), Trim=(1024, 2048))

def flicker(P, N):
    """Triangles in the same plane, facing the same way, that lie over each other by more than 2 mm."""
    d = (P[:, 0]*N).sum(1); key = np.round(np.c_[N*200, d*250]).astype(int); hits = 0; where = []
    groups = {}
    for i, k in enumerate(map(tuple, key)):
        for o in (0, 1): groups.setdefault((*k[:3], k[3] + o), []).append(i)
    seen = set()
    for g in groups.values():
        g = np.array(g)
        if len(g) < 2: continue
        lo, hi = P[g].min(1), P[g].max(1)
        for a in range(len(g)):
            near = np.nonzero(((lo[a + 1:] < hi[a] - .002) | (np.ptp(P[g[a]], 0) < .004)).all(1) & ((hi[a + 1:] > lo[a] + .002) | (np.ptp(P[g[a]], 0) < .004)).all(1))[0] + a + 1
            for b in near:
                i, j = g[a], g[b]
                if (i, j) in seen or abs((P[j, 0] - P[i, 0])@N[i]) > .0015 or N[i]@N[j] < .9999: continue
                seen.add((i, j)); k = np.argmax(abs(N[i])); q = [np.delete(P[t], k, 1) for t in (i, j)]; over = 9
                for t in q:
                    for e in range(3): n = t[(e + 1) % 3] - t[e]; n = np.array([-n[1], n[0]])/(np.linalg.norm(n) + 1e-12); x, y = q[0]@n, q[1]@n; over = min(over, min(x.max(), y.max()) - max(x.min(), y.min()))
                if over > .002: hits += 1; where.append([P[i].mean(0).round(2).tolist(), P[j].mean(0).round(2).tolist(), N[i].round(2).tolist()])
    return hits, where[::max(1, len(where)//4)][:4]

def one(job):
    key, lod = job; out = []; bags, doors = homes.home(key, lod); allP, allN, tag, tri = [], [], [], {}
    for part, b in bags.items():
        P = []; U = []; N = []
        for p, u, n, t in b.f:
            for i in range(1, len(p) - 1): P.append([p[0], p[i], p[i + 1]]); U.append([u[0], u[i], u[i + 1]]); N.append(np.mean([n[0], n[i], n[i + 1]], 0))
        P, U, N = np.array(P), np.array(U), np.array(N); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(g, axis=1)/2; f = g/(2*A[:, None]); w, h = PX[part]
        e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; ua = abs(e1[:, 0]*e2[:, 1] - e1[:, 1]*e2[:, 0])/2*w*h; dens = np.sqrt(ua/A); tri[part] = len(P)
        if (A < 1e-7).any() or ((f*N).sum(1) <= .3).any(): out.append(f'{part}: thin {int((A < 1e-7).sum())} turned {int(((f*N).sum(1) <= .3).sum())}')
        o = np.argsort(dens); c = np.cumsum(A[o])/A.sum(); out.append(f'{part} {len(P)} tri, texels/m 5% {dens[o][np.searchsorted(c, .05)]:.0f} middle {dens[o][np.searchsorted(c, .5)]:.0f}'); allP.append(P); allN.append(f)
    P, N = np.concatenate(allP), np.concatenate(allN); lo, hi = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0); fl = flicker(P, N)
    # Nothing may stand in a doorway, from the ground to the lintel.
    M = P.mean(1); block = 0
    for d in doors:
        at, al, n = np.array(d['at'][:2]), np.array(d['along'][:2]), np.array(d['out'][:2]); s = np.linspace(0, 1, 7); pts = np.concatenate([P[:, 0]*(1 - a - b) + P[:, 1]*a + P[:, 2]*b for a in s for b in s if a + b <= 1.001]); q = pts[:, :2] - at; u, v = q@al, q@n
        block += int(((u > .03) & (u < d['wide'] - .03) & (abs(v + .0) < .9) & (pts[:, 2] > .06) & (pts[:, 2] < 2.35)).sum())
    return key, lod, len(P), out, fl, lo.round(2).tolist(), hi.round(2).tolist(), block, len(doors)

if __name__ == '__main__':
    keys = sys.argv[1:] or list(homes.STYLE); bad = 0; total = {}
    with ProcessPoolExecutor(6) as pool:
        for key, lod, n, out, fl, lo, hi, block, nd in pool.map(one, [(k, l) for k in keys for l in range(3)]):
            total.setdefault(key, []).append(n); ok = not fl[0] and not block and not any('thin' in o for o in out); bad += not ok
            print('OK  ' if ok else 'FAIL', key, lod, n, '|', '; '.join(out), '| flicker', fl[0], fl[1], '| doorway', block, 'of', nd, '|', lo, hi)
    for k, t in total.items(): ok = t[1] <= t[0]*.6 and t[2] <= t[0]*.35; bad += not ok; print('OK  ' if ok else 'FAIL', k, 'levels', t)
    print('ALL OK' if not bad else f'FAILED {bad}')
