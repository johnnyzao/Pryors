"""Survey in map metres. Only the source bake reads the central inventory."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INVENTORY = ROOT / 'output/porto-renew-29/inventory.json'
LAYOUT = HERE / 'BridgeLayout.json'
BRIDGES = {
    'Porto19': ('SM_Arrabida', [-480, 0, 0], 0),
    'Porto19Links': ('SM_ArrabidaLinks', [-480, 0, 0], 0),
    'Porto20': ('SM_InfanteLow', [400, 0, 4], 0),
    'Porto21': ('SM_MariaPia', [555, 0, 45], 90),
}
# Cull metres and LOD screen sizes per module. The long cap has the largest radius.
POLICY = {
    'LuisBay': (155, .18, .078), 'LuisTie': (108, .125, .043),
    'LuisGusset': (128, .06, .021), 'WalkJoint': (65, .12, .044),
    'MariaKnee': (103, .052, .017), 'MariaSplice': (36, .05, .025),
    'MariaBuffer': (61, .075, .029), 'ArrabidaVent': (105, .16, .054),
    'ArrabidaSpout': (93, .085, .032), 'RailCuff': (48, .038, .016),
}
SIGNS = (-1, 1)


def survey():
    if not INVENTORY.exists():
        saved = json.loads(LAYOUT.read_text(encoding="utf-8"))
        return saved["hosts"], saved["parapets"]
    data = json.loads(INVENTORY.read_text(encoding='utf-8'))
    hosts = {}
    for tag, (name, pos, yaw) in BRIDGES.items():
        actor, = [a for a in data if tag in a['tags'] and a.get('mesh', '').endswith('.'+name)]
        assert actor['solid'] and actor['loc'] == pos and abs(actor['yaw'] - yaw) < .001
        assert actor['scale'] == [1, 1, 1]
        hosts[tag] = dict(asset=actor['mesh'].split('.')[0], pos=pos, yaw=yaw)
    iron, = [a for a in data if 'PortoBridge' in a['tags'] and a['mat'] == ['M_Bridge_Iron']]
    assert iron['solid'] and len(iron['pts']) == 364
    decks = sorted([list(map(lambda v: round(v, 5), p)) for p in iron['pts'] if p[4] > 200])
    assert len(decks) == 4 and all(p[1] == 0 and p[3] == 90 and p[5:] == [.32, 1.18] for p in decks)
    return hosts, decks


def approach(y):
    """Piecewise linear stations of Arrabida/Approaches, before the end taper."""
    d = abs(y)
    end, target = (386, 34.37) if y < 0 else (416, 37.75)
    lo, hi = (171.42, 330) if d < 330 else (330, end-6)
    assert lo <= d <= hi
    step = (hi-lo) / math.ceil((hi-lo)/9)
    a = lo + int((d-lo)/step)*step
    b = a + step

    def ease(t):
        return min(1., t)**2 * (3-2*min(1., t))

    def point(t):
        return -5.8*ease((t-171.42)/158.58), 45+(target-45)*ease((t-171.42)/(end-171.42))

    (x, z), (x1, z1) = point(a), point(b)
    t = (d-a)/step
    return x+(x1-x)*t, z+(z1-z)*t, (z1-z)/step*(1 if y > 0 else -1)


def infante(y):
    half = 148.13
    step = half/32
    a = math.floor(y/step)*step
    za, zb = [4+7*(1-(p/half)**2)**2 for p in (a, a+step)]
    grade = (zb-za)/step
    return za+grade*(y-a), grade


def bake():
    hosts, decks = survey()
    # The archived survey predates the quay junctions.
    for deck in decks:
        if deck[4] == 300:
            deck[4] = 256
    groups = {name: dict(reach=reach, screens=[1., mid, far], poses=[])
              for name, (reach, mid, far) in POLICY.items()}

    def add(name, x, y, z, side=1, sx=1, sy=1, sz=1, grade=0, yaw=None):
        angle = (0 if side > 0 else 180) if yaw is None else yaw
        roll = -side*math.degrees(math.atan(grade))
        vals = [x, y, z, angle, roll, sx, sy, sz]
        groups[name]['poses'].append([round(v, 6) for v in vals])

    def joint(x0, x1, y, z, side, grade=0):
        add('WalkJoint', (x0+x1)/2, y, z, side, sx=x1-x0, grade=grade)

    for cx, _, cz, _, length, width, _ in decks:
        side = 1 if cx > 0 else -1
        edge, half, z = abs(cx)+width/2, length/2, cz-.59
        assert (edge, half, round(z, 2)) in ((10., 128., 4.), (14., 350., 45.))
        # The six metre rhythm follows the arch nodes and the existing wear shader.
        stops = list(range(-int(half//6)*6, int(half//6)*6+1, 6))
        if stops[-1] < half:
            stops = [-half]+stops+[half]
        for a, b in zip(stops, stops[1:]):
            add('LuisBay', side*edge, (a+b)/2, z, side, sy=(b-a)/6)
        for y in stops:
            add('LuisTie', side*edge, max(-half+.195, min(y, half-.195)), z, side)
        for y in [*range(-int(half//60)*60, int(half//60)*60+1, 60), -half+.86, half-.86]:
            lo, hi = sorted((side*(edge*.8+.215), side*(edge-.40)))
            joint(lo, hi, y, z+.09, side)

    for s in SIGNS:
        for y in range(-114, 115, 6):
            for dz in (0, -3.3):
                add('LuisGusset', s*11.5, y, 40.8-37.3*(y/120)**2+dz, s)

    # Maria Pia local X is world +Y. Blender Y becomes world +X after the
    # actor's 90 degree turn. Seat the knees on the outside of the upper chord.
    mx, my, mz = hosts['Porto21']['pos']
    for s in SIGNS:
        for i in range(1, 129):
            y = my+309.68*i/129-154.84+.08
            add('MariaKnee', mx+s*2.19, y, mz-.34, s)
        for i in range(-12, 13):
            add('MariaSplice', mx+s*.9075, my+12*i, mz+.09, s)
        for end in SIGNS:
            add('MariaBuffer', mx+s*.87, my+end*153.48, mz+1, yaw=-90*end)

    ax = hosts['Porto19']['pos'][0]
    for s in SIGNS:
        for bank in SIGNS:
            # The inner lift faces above the rails are plain. Keep both
            # external flutes and the two existing narrow side grilles clear.
            add('ArrabidaVent', ax+s*9.96, bank*150, 47.56, -s)
            lo, hi = sorted((ax+s*7.75, ax+s*9.64))
            joint(lo, hi, bank*149.4, 45.15, s)
            for d in range(194, 380 if bank < 0 else 410, 18):
                y = bank*d
                x, z, grade = approach(y)
                add('ArrabidaSpout', ax+x+s*10, y, z, s)
                add('RailCuff', ax+x+s*9.84, y, z+1.31, s, grade=grade)
            # At 355 m the Porto approach changes grade inside the joint.
            for d in (177, 235, 295, 354.6):
                y = bank*d
                x, z, grade = approach(y)
                joint(lo+x, hi+x, y, z+.15, s, grade)
        for k in range(-18, 19, 2):
            # Below the seven existing inlet bars. Avoid the lift housings.
            y = 9*k+.15
            add('ArrabidaSpout', ax+s*10, y, 45, s)
            add('RailCuff', ax+s*9.84, y, 46.31, s)

    ix = hosts['Porto20']['pos'][0]
    for s in SIGNS:
        for y in (-145, -132, 132, 145):
            z, grade = infante(y)
            lo, hi = sorted((ix+s*7.24, ix+s*9.63))
            joint(lo, hi, y, z+.15, s, grade)
            add('RailCuff', ix+s*9.8, y, z+1.31, s, sx=1.13, sz=1.13, grade=grade)
    return dict(hosts=hosts, parapets=decks, groups=groups)


if __name__ == '__main__':
    data = bake()
    # One row per transform, in metres and degrees.
    import re
    content = json.dumps(data, indent=2)
    content = re.sub(r'\[\s*[-.\d,\s]+\]', lambda m: json.dumps(json.loads(m[0])), content)
    LAYOUT.write_text(content+'\n', encoding='utf-8')
    print({key: len(g['poses']) for key, g in data['groups'].items()})
