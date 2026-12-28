"""Shared by the pieces of the Matine. Written in metres on the plan of PryorsMatinePlan.h: x to the right, y away from the viewer, z up.
The front of every piece looks at the viewer (-y), which is Unreal +X. Strips keep their real scale, so any length can use them."""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
TW = 2048/240                                                 # metres along one repeat
HIGH = dict(upper=2.27, dado=.98, wood=.62, cream=.26, red=.20, steel=.16, rust=.12)
C = lambda p: (-p[1]*100, -p[0]*100, p[2]*100)                # plan metres to the kit's centimetres
N = lambda n: (-n[1], -n[0], n[2])
ALL = [(0, 0), (1, 0), (1, 1), (0, 1)]


class Matine(Steel):
    def __init__(self, script):
        super().__init__(script); x, y, w, h = self.regions['plastic']; self.regions['plain'] = [x + w/2 - 6, y + h*.25, 12, h*.5]      # smooth plastic between two ribs

    def quad(self, m, p, n, region, uv=ALL):
        """Island or strip on four points: top left, top right, bottom right, bottom left."""
        self.face(m, [C(q) for q in p], N(n), region, uv)

    def wall(self, m, p, q, z0, z1, region, at=0, v=(0, 1), sub=(0, 1)):
        """Upright face from p to q on the plan, p at the viewer's left. A strip repeats by its length, an island uses sub."""
        d = (q[0] - p[0], q[1] - p[1]); g = math.hypot(*d); n = (d[1]/g, -d[0]/g, 0)
        if region in HIGH: h = min(1, (z1 - z0)/HIGH[region]) if v is None else None; v = (0, h) if v is None else v; sub = (at, at + g/TW)
        self.quad(m, [(*p, z1), (*q, z1), (*q, z0), (*p, z0)], n, region, [(sub[0], v[0]), (sub[1], v[0]), (sub[1], v[1]), (sub[0], v[1])])

    def plaster(self, m, p, q, z0, z1, at=0, floor=0):
        """Painted wall: a dirty foot up to .98 m, then the clean part, each at its real height."""
        s = floor + .98
        if z0 < s - .001: self.wall(m, p, q, z0, min(z1, s), 'dado', at, ((s - min(z1, s))/.98, (s - z0)/.98))
        if z1 > s + .001: a = max(z0, s); self.wall(m, p, q, a, z1, 'upper', at, ((s + 2.27 - z1)/2.27, (s + 2.27 - a)/2.27))

    def bar(self, m, lo, hi, faces, region, at=0, c=0, v0=0):
        """Box covered by a strip that follows its longest side."""
        x, y, w, h = self.regions[region]; H = HIGH[region]; L = sorted(range(3), key=lambda i: lo[i] - hi[i]); uv = {}
        for f in faces:
            a = {'f': 1, 'k': 1, 'l': 0, 'r': 0, 't': 2, 'b': 2}[f]; k, o = [i for i in L if i != a]; s = min(1, H/(hi[o] - lo[o])); u0 = v0 if (hi[o] - lo[o])/H + v0 <= 1 else 0

            def g(q, k=k, o=o, s=s, u0=u0):
                q = (q[1]*-1, q[0], q[2]); return x + w*(at + (q[k] - lo[k])/TW), y + h*(u0 + (hi[o] - q[o])*s/H)
            uv[{'f': '-x', 'k': '+x', 'l': '+y', 'r': '-y', 't': '+z', 'b': '-z'}[f]] = g
        self.box(m, (lo[1], -hi[0], lo[2]), (hi[1], -lo[0], hi[2]), c, uv)

    def isle(self, m, lo, hi, faces, c=0):
        """Box with an island per face: {'f': 'speak', 'lr': ('spside', sub)}."""
        a, b = C((hi[0], hi[1], lo[2])), C((lo[0], lo[1], hi[2])); self.bx(m, a, b, faces, c*100)

    def rod(self, m, p, q, r, n, region='steel', at=0, cap=None, r2=None):
        """Round bar between two points, its strip along the length."""
        r2 = r if r2 is None else r2; d = [b - a for a, b in zip(p, q)]; g = math.sqrt(sum(v*v for v in d)); d = [v/g for v in d]
        a = (1, 0, 0) if abs(d[2]) > .8 else (0, 0, 1); cr = lambda u, v: (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0])
        u = cr(d, a); k = math.sqrt(sum(v*v for v in u)); u = [v/k for v in u]; w = cr(d, u); o = lambda t: [u[i]*math.cos(t) + w[i]*math.sin(t) for i in range(3)]
        T = [2*math.pi*i/n for i in range(n + 1)]; H = HIGH.get(region); f = min(1, 2*math.pi*max(r, r2)/H) if H else 1; e = g/TW if H else 1
        for i in range(n):
            s, t = o(T[i]), o(T[i + 1]); P = [[p[j] + s[j]*r for j in range(3)], [q[j] + s[j]*r2 for j in range(3)], [q[j] + t[j]*r2 for j in range(3)], [p[j] + t[j]*r for j in range(3)]]
            self.face(m, [C(v) for v in P], [N(s), N(s), N(t), N(t)], region, [(at, f*i/n), (at + e, f*i/n), (at + e, f*(i + 1)/n), (at, f*(i + 1)/n)])
        if cap:
            for z, rr, s in ((q, r2, 1), (p, r, -1)): self.face(m, [C([z[j] + o(t)[j]*rr for j in range(3)]) for t in T[:-1]], N([s*v for v in d]), cap, [(.5 + .49*math.cos(t), .5 + .49*math.sin(t)) for t in T[:-1]])

    def disc(self, m, x, y, z, r, n, region, up=False, turn=0):
        """Round face towards the viewer, or upwards."""
        T = [2*math.pi*(i + .5)/n + turn for i in range(n)]
        P = [(x + r*math.cos(t), y + r*math.sin(t), z) if up else (x + r*math.cos(t), y, z + r*math.sin(t)) for t in T]
        self.face(m, [C(p) for p in P], (0, 0, 1) if up else (1, 0, 0), region, [(.5 + .498*math.cos(t), .5 - .498*math.sin(t)) for t in T])

    def letters(self, m, text, x, y, z, high, deep, lod, region='red', side='rust'):
        """Solid letters, their middle at x and z."""
        import bpy, bmesh
        c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.size = 1; c.align_x = 'CENTER'; c.resolution_u = 1; c.font = bpy.data.fonts.load(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
        o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        b = bmesh.new(); b.from_mesh(d); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.dissolve_limit(b, angle_limit=.02, verts=b.verts, edges=b.edges); bmesh.ops.triangulate(b, faces=b.faces)
        ys = [v.co.y for v in b.verts]; cap = .7; k = high/cap; rx, ry, rw, rh = self.regions[region]
        at = lambda v, dy=0: (x + v.co.x*k, y + dy, z + (v.co.y - cap/2)*k)
        for f in b.faces:
            q = list(f.verts)
            if f.calc_area() < 1e-4: continue
            m.poly([self.pt(C(at(v))) for v in q], [(-1, 0, 0)]*3, [(rx + rw*(v.co.x*k/TW + .5), ry + rh*(.5 - .30*(v.co.y - cap/2)/cap)) for v in q])
            m.poly([self.pt(C(at(v, deep))) for v in reversed(q)], [(1, 0, 0)]*3, [(rx + rw*(v.co.x*k/TW + .5), ry + rh*(.5 - .30*(v.co.y - cap/2)/cap)) for v in reversed(q)])      # seen from behind too
            if lod == 2: continue
            mid = f.calc_center_median()
            for e in f.edges:
                if len(e.link_faces) > 1: continue
                p, q2 = e.verts; dx, dz = q2.co.x - p.co.x, q2.co.y - p.co.y; g = math.hypot(dx, dz); n = (dz/g, 0, -dx/g)
                if (mid.x - p.co.x)*n[0] + (mid.y - p.co.y)*n[2] > 0: n = (-n[0], 0, -n[2])
                self.quad(m, [at(p), at(q2), at(q2, deep), at(p, deep)], n, side, [(0, 0), (g*k/TW, 0), (g*k/TW, 1), (0, 1)])
        b.free()

    def done(self, build):
        """Writes the pieces, then their real size in prop.json, so the check measures every level against the first."""
        import json
        super().done(build); f = Path(self.folder)/'prop.json'; s = json.loads(f.read_text(encoding='utf-8')); a = json.loads((Path(self.folder)/'report.json').read_text())['LOD0']['size_cm']
        s['size_cm'] = [a[1], a[0], a[2]]; f.write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
