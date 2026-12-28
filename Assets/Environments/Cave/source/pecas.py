"""Shared by viver/build.py and trabalho/build.py. Unreal axes, cm: front +X, viewer's left +Y, floor z 0. Three levels; the GLB carries no pictures."""
import json, math, sys
from pathlib import Path
CAVE = Path(__file__).resolve().parent; ROOT = CAVE.parents[1]; sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
import bpy  # noqa: E402
from steel import Steel  # noqa: E402
ALL = {}
def piece(f): ALL[f.__name__] = f; return f
sub = lambda a, b: tuple(p - q for p, q in zip(a, b)); add = lambda a, b, k=1.: tuple(p + k*q for p, q in zip(a, b))
def cross(a, b): return a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]
def unit(a): h = math.hypot(*a) or 1.; return tuple(p/h for p in a)
W = (0, 0, 1, 1)


class Make(Steel):
    lod = 0
    def n(s, k, low=1): return max(low, round(k*(1, .5, .25)[s.lod]))

    def grid(s, m, f, nu, nv, region, sign=1, uv=lambda u, v: (u, v), both=False, lo=(1, 1)):
        """Surface f(u, v) with its own normals. sign turns them round."""
        nu, nv = s.n(nu, lo[0]), s.n(nv, lo[1]); e = .012
        def no(u, v, q): a, b = sub(f(min(u + e, 1), v), f(max(u - e, 0), v)), sub(f(u, min(v + e, 1)), f(u, max(v - e, 0))); c = unit(cross(a, b)); return tuple(q*k for k in c)
        for i in range(nu):
            for j in range(nv):
                q = [(i/nu, j/nv), ((i + 1)/nu, j/nv), ((i + 1)/nu, (j + 1)/nv), (i/nu, (j + 1)/nv)]
                for g in ((sign, -sign) if both else (sign,)): s.face(m, [f(*c) if g == sign else add(f(*c), no(*c, g), .5) for c in q], [no(*c, g) for c in q], region, [uv(*c) for c in q])

    def wire(s, m, pts, r, n, region, at=0., run=240., sub_=W, ends=False, closed=False):
        """Round bar bent through the points. r: one radius or one per point."""
        n = max(3, s.n(n, 3)); r = r if isinstance(r, (list, tuple)) else [r]*len(pts); N = len(pts); R = []; L = [0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
        for i, p in enumerate(pts):
            t = unit(sub(pts[(i + 1) % N] if closed and i == N - 1 else pts[min(i + 1, N - 1)], pts[i - 1] if i or closed else pts[0])); t = unit(sub(pts[1], pts[-2])) if closed and i in (0, N - 1) else t
            a = unit(cross(t, (0, 0, 1) if abs(t[2]) < .8 else (1, 0, 0))); b = cross(t, a); R.append([(add(add(p, a, r[i]*math.cos(k)), b, r[i]*math.sin(k)), add(tuple(math.cos(k)*q for q in a), b, math.sin(k))) for k in [2*math.pi*j/n for j in range(n + 1)]])
        u = lambda i: sub_[0] + (sub_[2] - sub_[0])*((at + L[i]/run) % 1 if L[-1] + at*run <= run else L[i]/L[-1]); v = lambda j: sub_[1] + (sub_[3] - sub_[1])*j/n
        for i in range(N - 1):
            for j in range(n): s.face(m, [R[i][j][0], R[i + 1][j][0], R[i + 1][j + 1][0], R[i][j + 1][0]], [R[i][j][1], R[i + 1][j][1], R[i + 1][j + 1][1], R[i][j + 1][1]], region, [(u(i), v(j)), (u(i + 1), v(j)), (u(i + 1), v(j + 1)), (u(i), v(j + 1))])
        if ends:
            for i, q in ((0, pts[1]), (N - 1, pts[-2])): s.face(m, [c[0] for c in R[i][:-1]], unit(sub(pts[i], q)), region, [(u(i), .5)]*n)

    def puff(s, m, lo, hi, r, side, cap, cuv=None, dome=0., bend=3, low=False, put=lambda p: p, turn=lambda p: p, suv=(0, 1)):
        """Soft block: rounded in plan and at the top, its top swollen by dome."""
        k = max(1, s.n(bend)); cx, cy = (lo[0] + hi[0])/2, (lo[1] + hi[1])/2; w, d = hi[0] - lo[0], hi[1] - lo[1]; g = [(r*.5, lo[2]), (0, lo[2] + r*.5), (0, hi[2] - r)] + [(r - r*math.cos(a), hi[2] - r + r*math.sin(a)) for a in [math.pi/2*i/k for i in range(1, k + 1)]]
        if s.lod == 2: g = [(0, lo[2]), (0, hi[2] - r*.6), (r*.7, hi[2])]
        cuv = cuv or (lambda x, y: (.5 - (y - cy)/d*.98, .5 - (x - cx)/w*.98)); q = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(k + 1): a = math.radians(a0 + 90*i/k); q.append((sx, sy, math.cos(a), math.sin(a)))
        def ring(o, z): c = r; return [(cx + sx*(w/2 - c) + (c - o)*a, cy + sy*(d/2 - c) + (c - o)*b, z) for sx, sy, a, b in q]
        P = [ring(*c) for c in g]; N = len(q); L = [0]
        for i in range(N): L.append(L[-1] + math.dist(P[1][i], P[1][(i + 1) % N]))
        H = [0]
        for a, b in zip(g, g[1:]): H.append(H[-1] + math.dist(a, b))
        def no(i, j): a = max(0, i - 2)/max(1, len(g) - 3)*math.pi/2 if len(g) > 3 else 0; _, _, x, y = q[j % N]; return turn((x*math.cos(a), y*math.cos(a), math.sin(a)))
        last = 2 if len(g) > 3 else 1
        for i in range(len(g) - 1):
            for j in range(N):
                c = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; p = [P[a][b % N] for a, b in c]
                if i < last: s.face(m, [put(e) for e in p], [no(*e) for e in c], side, [(1 - L[b]/L[-1], suv[1] - (suv[1] - suv[0])*H[a]/H[-1]) for a, b in c])
                else: s.face(m, [put(e) for e in p], [no(*e) for e in c], cap, [cuv(e[0], e[1]) for e in p])
        T = P[-1]; c = (cx, cy, hi[2] + dome)
        if dome and s.lod < 2:
            M = [(cx + (p[0] - cx)*.55, cy + (p[1] - cy)*.55, hi[2] + dome*.8) for p in T]
            for j in range(N): e = [T[j], T[(j + 1) % N], M[(j + 1) % N], M[j]]; f = [turn(unit(((p[0] - cx)/w*dome*.22, (p[1] - cy)/d*dome*.22, 1))) for p in e]; s.face(m, [put(p) for p in e], f, cap, [cuv(p[0], p[1]) for p in e]); e = [M[j], M[(j + 1) % N], c]; s.face(m, [put(p) for p in e], [turn((0, 0, 1))]*3, cap, [cuv(p[0], p[1]) for p in e])
        else: s.face(m, [put(p) for p in T], turn((0, 0, 1)), cap, [cuv(p[0], p[1]) for p in T])
        if low: s.face(m, [put(p) for p in P[0]][::-1], turn((0, 0, -1)), cap, [cuv(p[0], p[1]) for p in P[0]][::-1])

    def pillow(s, m, w, d, t, n, put, region):
        A, B = s.n(n[0], 2), s.n(n[1], 2); f = lambda u, v: (d/2*u*(1 - .06*abs(v)**4), w/2*v*(1 - .05*abs(u)**4), t/2*(max(1 - abs(u)**3.2, 0)*max(1 - abs(v)**3.2, 0))**.5); e = .02
        def no(u, v, k): a, b = [sub(f(*x), f(*y)) for x, y in (((min(u + e, .96), v), (max(u - e, -.96), v)), ((u, min(v + e, .96)), (u, max(v - e, -.96))))]; c = unit(cross(a, b)); return put((c[0], c[1], k*c[2]), True)
        U, V = [-1 + 2*i/A for i in range(A + 1)], [-1 + 2*i/B for i in range(B + 1)]
        for k in (1, -1):
            for u0, u1 in zip(U, U[1:]):
                for v0, v1 in zip(V, V[1:]): q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; s.face(m, [put((lambda p: (p[0], p[1], k*p[2]))(f(*c)), False) for c in q], [no(max(min(c[0], .94), -.94), max(min(c[1], .94), -.94), k) for c in q], region, [(.5 - c[1]*.49, .5 - c[0]*.49) for c in q])

    def strip(s, m, lo, hi, axis, region, faces='fklrt', at=0., v=(0, 1), run=240.):
        """Box whose long grain follows axis; the strip is squeezed across. The ends show a bit of it."""
        K = {'f': (0, 1), 'k': (0, -1), 'l': (1, 1), 'r': (1, -1), 't': (2, 1), 'b': (2, -1)}
        for f in faces:
            k, g = K[f]; c = (hi if g > 0 else lo)[k]; n = [0, 0, 0]; n[k] = g; a = axis if k != axis else (k + 1) % 3; b = 3 - k - a; q = []; span = min(hi[a] - lo[a], run*(1 - at))
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0, 0, 0]; p[k] = c; p[a] = (lo, hi)[i][a]; p[b] = (lo, hi)[j][b]; q.append((tuple(p), (at + i*span/run, v[1] + (v[0] - v[1])*j)))
            s.face(m, [e[0] for e in q], tuple(n), region, [e[1] for e in q])

    def label(s, m, y0, y1, z0, z1, x, region, sub_=W): s.bx(m, (x - .1, y0, z0), (x, y1, z1), {'f': (region, sub_)})


def tilt(x, y, z, a, b=0.):
    c, s, C, S_ = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    def f(p, way=False): q = (p[0]*c - p[2]*s, p[1], p[0]*s + p[2]*c); q = (q[0]*C - q[1]*S_, q[0]*S_ + q[1]*C, q[2]); return q if way else (q[0] + x, q[1] + y, q[2] + z)
    return f


def run(script, family, atlas):
    d = Path(script).resolve().parent; (d/'prop.json').write_text(json.dumps(dict(id=family, title='Cave', family=family, sheet='.', atlas=atlas, size_cm=[100, 100, 100], mount='floor', budget=2000, content='Cave', moves={}, meshes={'': dict(parts=['Body'], collision=[])}, lod_screen=[1, .3, .12]))); k = Make(script); rep = {}
    for name, f in ALL.items():
        rep[name] = dict(tris=[])
        for lod in range(3):
            k.lod = lod; m = k.mesh(); f(k, m, lod); o = k._object(m, f'SM_{name}_LOD{lod}', (0, 0, 0)); me = o.data; rep[name]['tris'].append(sum(len(p.vertices) - 2 for p in me.polygons)); q = [v.co for v in me.vertices]
            if lod == 0: rep[name]['size'] = [round((max(p[i] for p in q) - min(p[i] for p in q))*100, 1) for i in (1, 0, 2)]
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(d/f'SM_{name}_LOD{lod}.glb'), use_selection=True, export_tangents=True, export_apply=False, export_image_format='NONE'); o.hide_render = lod > 0; o.hide_set(lod > 0)
        print('PIECE', name, rep[name])
    bpy.ops.object.select_all(action='DESELECT'); [(o.hide_set(False), o.select_set(True)) for o in bpy.data.objects if o.name.endswith('LOD0')]; bpy.ops.export_scene.gltf(filepath=str(d/'maps/check.glb'), use_selection=True, export_tangents=True, export_image_format='AUTO')       # only for detail.py
    (d/'report.json').write_text(json.dumps(rep, indent=1)); print('TOTAL', [sum(r['tris'][i] for r in rep.values()) for i in range(3)])
