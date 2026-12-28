"""See and measure skin that comes through clothes, in any pose, without opening the game.
  python cloth_sight.py scan body.npz poses.npz [--every 4 --start 0] [--jobs 4] [--out scan.json]
  python cloth_sight.py draw body.npz poses.npz sheet.png [--scan scan.json] [--after fixed.npz] [--spots 4] [--cloth-only] [--span 45]
  python cloth_sight.py test
body.npz (cloth_body.py writes it): V points at rest in cm, W and J four weights and joints per point, names of the joints, T triangles,
K kind of each triangle: 0 skin, 1 cloth, 2 other. poses.npz: names, tags (one label per pose), M (poses, joints, 3, 4), the movement of each
joint since rest, x' = M[:, :3] @ x + M[:, 3]. moves() makes M from positions and quaternions. X left, Y forward, Z up."""
import argparse, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial import cKDTree

BARY = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [3, 3, .01], [.01, 3, 3], [3, .01, 3]], float)
BARY /= BARY.sum(1, keepdims=True)
COLOUR = {0: (196, 132, 100), 1: (62, 64, 68), 2: (180, 170, 160)}


def turn(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
                     2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*x.shape, 3, 3)


def moves(rest, posed):
    """rest (joints, 7) and posed (poses, joints, 7): component space x y z and quaternion x y z w."""
    R = turn(posed[..., 3:]) @ np.swapaxes(turn(rest[:, 3:]), -1, -2)
    return np.concatenate([R, (posed[..., :3] - np.einsum('pbij,bj->pbi', R, rest[:, :3]))[..., None]], -1)


def load(path):
    return dict(np.load(path))


def posed(B, P, i):
    order = [list(P['names']).index(n) for n in B['names']]
    M = P['M'][i][order].astype(float)[B['J']]
    return np.einsum('nk,nkij,nj->ni', B['W'], M[..., :3], B['V']) + np.einsum('nk,nki->ni', B['W'], M[..., 3])


def samples(X, T, sign):
    n = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
    n *= sign / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    return np.einsum('sk,tkc->tsc', BARY, X[T]).reshape(-1, 3), np.repeat(n, len(BARY), 0)


def rays(O, D, X, C, far):
    """Distance from each point to the first cloth along its direction, inf when there is none."""
    a, b, c = X[C[:, 0]], X[C[:, 1]], X[C[:, 2]]
    mid = (a + b + c) / 3
    near = cKDTree(O).query_ball_point(mid, np.linalg.norm(np.stack([a, b, c]) - mid, axis=2).max(0) + far)
    t = np.repeat(np.arange(len(C)), [len(x) for x in near])
    out = np.full(len(O), np.inf)
    if not len(t):
        return out
    r = np.concatenate([np.asarray(x, int) for x in near])
    e1, e2, o, d = (b - a)[t], (c - a)[t], O[r], D[r]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    f, s = 1 / np.where(ok, det, 1), o - a[t]
    u, q = f * (s * h).sum(1), np.cross(s, e1)
    v, z = f * (d * q).sum(1), f * (e2 * q).sum(1)
    ok &= (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (z >= 0) & (z < far)
    np.minimum.at(out, r[ok], z[ok])
    return out


def outward(B):
    """1 when the triangles already face out, -1 when they are wound the other way."""
    X, S = B['V'], B['T'][B['K'] == 0]
    n = np.cross(X[S[:, 1]] - X[S[:, 0]], X[S[:, 2]] - X[S[:, 0]])
    return np.sign((X[S[:, 0]] * n).sum()) or 1.


def hidden(B, sign):
    """Skin triangles that cloth covers completely at rest. Only these can poke: the rest is meant to be seen."""
    S = B['T'][B['K'] == 0]
    return np.nonzero(np.isfinite(rays(*samples(B['V'], S, sign), B['V'], B['T'][B['K'] == 1], 5)).reshape(len(S), -1).all(1))[0]


def poke(B, X, cover, sign):
    """Centimetres each hidden skin triangle stands outside the cloth: no cloth ahead, cloth right behind."""
    S, C = B['T'][B['K'] == 0][cover], B['T'][B['K'] == 1]
    P, N = samples(X, S, sign)
    ahead, behind = rays(P, N, X, C, 5), rays(P, -N, X, C, 3)
    return np.where(np.isinf(ahead) & np.isfinite(behind), behind, 0).reshape(len(S), -1).max(1)


def _start(body, poses):
    global G
    B = load(body)
    s = outward(B)
    G = B, load(poses), hidden(B, s), s


def _one(i):
    B, P, c, s = G
    return i, poke(B, posed(B, P, i), c, s)


def scan(body, poses, every=1, start=0, jobs=4):
    B, P = load(body), load(poses)
    cover, tags = hidden(B, outward(B)), [str(t) for t in P['tags']]
    worst, at, moves_, total = np.zeros(len(cover)), np.zeros(len(cover), int), {}, 0
    with ProcessPoolExecutor(jobs, initializer=_start, initargs=(body, poses)) as pool:
        for i, d in pool.map(_one, range(start, len(tags), every)):
            d = np.where(d < .05, 0, d)
            total += 1
            at[d > worst], worst = i, np.maximum(worst, d)
            m = moves_.setdefault(tags[i], [0, 0.])
            m[0], m[1] = m[0] + int((d > 0).sum()), max(m[1], round(float(d.max(initial=0)), 2))
    S = B['T'][B['K'] == 0]
    spots = [dict(triangle=int(cover[k]), cm=round(float(worst[k]), 2), pose=int(at[k]), tag=tags[at[k]], rest=B['V'][S[cover[k]]].mean(0).round(1).tolist())
             for k in np.argsort(-worst) if worst[k] > 0]
    return dict(poses=total, hidden=len(cover), spots=spots, movements={k: v for k, v in sorted(moves_.items(), key=lambda x: -x[1][0]) if v[0]})


def picture(B, X, eye, look, span=45, size=420, only=None):
    """Flat picture with depth. span is the width in cm at the point looked at; the view is parallel, so sizes can be compared."""
    f = np.asarray(look, float) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1.) if abs(f[2]) < .95 else (0, 1., 0))
    r /= np.linalg.norm(r)
    Y = (X - look) @ np.stack([r, -np.cross(r, f), f], 1) * [size / span, size / span, 1] + [size / 2, size / 2, 0]
    depth, img = np.full((size, size), 1e9), np.zeros((size, size, 3)) + [52, 58, 70]
    P = Y[B['T']]
    lo, hi = np.floor(P[..., :2].min(1)).astype(int).clip(0), np.ceil(P[..., :2].max(1)).astype(int).clip(max=size - 1)
    n = np.cross(X[B['T'][:, 1]] - X[B['T'][:, 0]], X[B['T'][:, 2]] - X[B['T'][:, 0]])
    light = .45 + .55 * np.abs(n @ f) / (np.linalg.norm(n, axis=1) + 1e-9)
    for t in np.nonzero((lo <= hi).all(1) & (True if only is None else B['K'] == only))[0]:
        a, b, c = P[t]
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9:
            continue
        box = np.s_[lo[t, 1]:hi[t, 1] + 1, lo[t, 0]:hi[t, 0] + 1]
        y, x = np.mgrid[box]
        u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
        v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
        z = u * a[2] + v * b[2] + (1 - u - v) * c[2]
        m = (u >= 0) & (v >= 0) & (u + v <= 1) & (z < depth[box])
        depth[box][m], img[box][m] = z[m], np.array(COLOUR[int(B['K'][t])]) * light[t]
    return img.clip(0, 255).astype('u1')


def _shot(job):
    body, poses, spot, span, only = job
    B, P = load(body), load(poses)
    X, S = posed(B, P, spot['pose']), B['T'][B['K'] == 0][spot['triangle']]
    look, n = X[S].mean(0), np.cross(X[S[1]] - X[S[0]], X[S[2]] - X[S[0]]) * outward(B)
    # The camera comes from the first body, so before and after are the same view.
    eye = np.array(spot.setdefault('eye', (look + n / (np.linalg.norm(n) + 1e-9) * 100 + [0, 0, 15]).tolist()))
    look = np.array(spot.setdefault('look', look.tolist()))
    return picture(B, X, eye, look, span, only=only), spot


def draw(body, poses, spots, out, after=None, cloth_only=False, span=45, jobs=4):
    from PIL import Image, ImageDraw
    rows = [('BEFORE' if after else '', body, None)] + ([('AFTER', after, None)] if after else []) + ([('CLOTH ONLY', after or body, 1)] if cloth_only else [])
    sheet = Image.new('RGB', (420 * len(spots), 430 * len(rows)))
    pen = ImageDraw.Draw(sheet)
    with ProcessPoolExecutor(jobs) as pool:
        for r, (name, b, only) in enumerate(rows):
            for c, (img, spot) in enumerate(pool.map(_shot, [(b, poses, s, span, only) for s in spots])):
                spots[c] = spot
                sheet.paste(Image.fromarray(img), (420 * c, 430 * r + 10))
                pen.text((420 * c + 8, 430 * r + 14), f"{spot['tag']} #{spot['pose']}  tri {spot['triangle']}  {spot['cm']} cm  {name}", fill='white')
                pen.ellipse((420 * c + 180, 430 * r + 190, 420 * c + 240, 430 * r + 250), outline=(230, 60, 60))
    sheet.save(out)


def apart(spots, count, gap=5):
    """Worst first, skipping neighbours of one already chosen."""
    chosen = []
    for s in spots:
        if len(chosen) < count and all(np.linalg.norm(np.subtract(s['rest'], q['rest'])) > gap for q in chosen):
            chosen.append(s)
    return chosen


def test():
    """A skin ball inside a cloth ball: nothing pokes at rest, and a joint that pushes one side out is found on that side."""
    import tempfile, os
    a, b = np.meshgrid(np.linspace(0, np.pi, 13), np.linspace(0, 2 * np.pi, 24, endpoint=False), indexing='ij')
    ball = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3)
    T = np.array([t for i in range(12) for j in range(24) for t in ((i * 24 + j, i * 24 + 24 + j, i * 24 + (j + 1) % 24), (i * 24 + 24 + j, i * 24 + 24 + (j + 1) % 24, i * 24 + (j + 1) % 24))])
    T = T[[len(set(map(tuple, ball[t].round(6)))) == 3 for t in T]]
    n = len(ball)
    W, J = np.zeros((2 * n, 4)), np.zeros((2 * n, 4), int)
    W[:, 0] = 1
    J[:n, 0] = ball[:, 0] > .5
    B = dict(V=np.concatenate([ball * 10, ball * 11]), W=W, J=J, names=np.array(['a', 'b']), T=np.concatenate([T, T + n]), K=np.repeat([0, 1], len(T)))
    M = np.zeros((2, 2, 3, 4)) + np.eye(3, 4)
    M[1, 1, 0, 3] = 3
    with tempfile.TemporaryDirectory() as d:
        body, poses = os.path.join(d, 'b.npz'), os.path.join(d, 'p.npz')
        np.savez(body, **B), np.savez(poses, names=['a', 'b'], tags=['rest', 'push'], M=M)
        r = scan(body, poses, jobs=1)
        assert list(r['movements']) == ['push'] and r['spots'][0]['rest'][0] > 5 and 1 < r['spots'][0]['cm'] < 3, r
        img = picture(B, posed(B, load(poses), 1), np.array([100., 0, 0]), np.zeros(3))
        rest = picture(B, B['V'], np.array([100., 0, 0]), np.zeros(3))
        skin = lambda p: (p[..., 0].astype(int) > p[..., 2] + 20).sum()
        assert skin(rest) == 0 and skin(img) > 500, (skin(rest), skin(img))
    print('cloth_sight ok')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['scan', 'draw', 'test'])
    p.add_argument('files', nargs='*')
    for k, v in dict(every=1, start=0, jobs=4, spots=4, span=45.).items():
        p.add_argument('--' + k, type=type(v), default=v)
    p.add_argument('--out'), p.add_argument('--scan'), p.add_argument('--after'), p.add_argument('--cloth-only', action='store_true')
    a = p.parse_args()
    if a.mode == 'test':
        test()
    else:
        r = json.load(open(a.scan)) if a.scan else scan(*a.files[:2], a.every, a.start, a.jobs)
        if a.mode == 'scan':
            if a.out:
                json.dump(r, open(a.out, 'w'))
            print(r['poses'], 'poses,', r['hidden'], 'hidden skin triangles,', len(r['spots']), 'come out')
            print('movements [times, worst cm]:', dict(list(r['movements'].items())[:12]))
            for s in r['spots'][:12]:
                print(s)
        elif r['spots']:
            draw(*a.files[:2], apart(r['spots'], a.spots), a.files[2], a.after, a.cloth_only, a.span, a.jobs)
        else:
            print('nothing to draw')
