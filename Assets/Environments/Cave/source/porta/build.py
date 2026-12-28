"""Leaf of the cave door. Pivot on the hinge at floor level, the leaf grows to +Y, front +X. In the room: (-425, 444, 0), yaw 208, open for good."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists()); sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
from steel import Steel  # noqa: E402
kit = Steel(__file__)


def build(lod):
    m = kit.mesh(); W, Z0, Z1 = 109, 2, 208; e = ('edge', (.1, 0, .9, 1)); far = lod == 2
    # the hands reach the side away from the hinge on both faces
    kit.bx(m, (-2.5, 0, Z0), (2.5, W, Z1), {'lrtb': e}, 0)
    for s in (-1, 1): kit.face(m, [(s*2.5, 0, Z1), (s*2.5, W, Z1), (s*2.5, W, Z0), (s*2.5, 0, Z0)], (s, 0, 0), 'leaf', [(0, 0), (1, 0), (1, 1), (0, 1)])
    if far: return {'Leaf': m}
    for z in (25, 105, 185): kit.tube(m, (0, -2.6), 2, 2.4, z - 8, z + 8, 10 if lod == 0 else 5, 'iron', 'iron', 'iron')
    for s in (-1, 1):
        a, b = sorted((s*2.5, s*2.9))
        if lod == 0:
            for z in (25, 105, 185): kit.bx(m, (a, 0, z - 5), (b, 13, z + 5), {'f' if s > 0 else 'k': 'iron', 'rltb': 'iron'})
        x0, x1 = sorted((s*2.8, s*8)); y = W - 5.6
        kit.tube(m, (s*7, y), 2, 1.1, 92, 132, 8 if lod == 0 else 4, 'steel', 'steel', 'steel')
        for z in (95, 129): a, b = sorted((s*2.6, s*6.4)); kit.bx(m, (a, y - .8, z - .8), (b, y + .8, z + .8), {'lrtb': 'steel'})
    p = -2.75; kit.face(m, [(p, 39.5, 178), (p, 69.5, 178), (p, 69.5, 166), (p, 39.5, 166)], (-1, 0, 0), 'plate', [(0, 0), (1, 0), (1, 1), (0, 1)])
    return {'Leaf': m}


kit.done(build)
