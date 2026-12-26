"""One step of the lift shaft, 90 cm high: three concrete walls with guides, conduits and a line of light. "Front" closes the side of the doors
where there is no landing. Same axes as the lift; the line is at the middle, z 45."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path += [str(ROOT/'Assets/Environments/Shared/SteelProps'), str(HERE.parent)]
from steel import Steel  # noqa: E402
from lightmap import second  # noqa: E402


class Shaft(Steel):
    def _object(self, mesh, name, pivot): o = super()._object(mesh, name, pivot); second(o, name[len('SM_LiftShaft_'):-5]); return o


kit = Shaft(__file__); A, B, Y, H = -330, -20, 160, 90; ALL = [(0, 0), (1, 0), (1, 1), (0, 1)]


def build(lod):
    w, q, f = kit.mesh(), kit.mesh(), kit.mesh()
    kit.face(w, [(A, Y, H), (A, -Y, H), (A, -Y, 0), (A, Y, 0)], (1, 0, 0), 'shaftb', ALL)
    for s in (1, -1): kit.face(w, [(A, s*Y, H), (B, s*Y, H), (B, s*Y, 0), (A, s*Y, 0)], (0, -s, 0), 'shaft', ALL)
    kit.face(f, [(B, -Y, H), (B, Y, H), (B, Y, 0), (B, -Y, 0)], (-1, 0, 0), 'shaftb', ALL)
    end = lambda a, b: tuple(sorted((a, b)))
    for s in (1, -1):
        y0, y1 = end(s*157.6, s*Y); near = 'r' if s > 0 else 'l'
        for x0, x1 in ((-300, -190), (-160, -60)): kit.bx(q, (x0, y0, 43.6), (x1, y1, 46.4), {near + ('tb' if lod < 2 else ''): 'lamp'})
        if lod == 2: continue
        y0, y1 = end(s*154.4, s*Y); kit.bx(w, (-175.8, y0, 0), (-174.2, y1, H), {near + 'fk': ('steel', (0, .1, .9, .9), True)})          # guide the cabin runs on
        if lod == 0:
            y0, y1 = end(s*157, s*Y)
            for x in (-301.5, -190, -160, -60): kit.bx(w, (x, y0, 42), (x + 1.5, y1, 48), {near + 'fk': ('steel', (.1, .2, .14, .8)), 'tb': ('steel', (.1, .2, .14, .8))})
    kit.bx(q, (A, -125, 43.6), (A + 2.4, 125, 46.4), {'f' + ('tb' if lod < 2 else ''): 'lamp'})
    if lod == 0:
        for y in (-126.5, 125): kit.bx(w, (A, y, 42), (A + 3, y + 1.5, 48), {'flrtb': ('steel', (.1, .2, .14, .8))})
    return {'Walls': w, 'Line': q, 'Front': f}


kit.done(build)
