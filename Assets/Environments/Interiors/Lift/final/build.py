"""Lift in the end wall of the large container: front with machine, four sliding panels and the cabin.
Unreal axes in cm: front +X, viewer's left +Y, floor of the container at z 0. The front of the wall is x 0; the cabin runs back to x -323."""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'Assets/Environments/Shared/SteelProps'))
sys.path.append(str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
from lightmap import second  # noqa: E402
from steel import Steel  # noqa: E402


class Lift(Steel):
    """Adds the two extra materials: clear glass, and lit parts that show their sheet colour as light."""
    def _object(self, mesh, name, pivot):
        o = super()._object(mesh, name, pivot); kind = 'Glass' if 'Glass' in name else 'Glow' if 'Glow' in name else ''
        if kind: o.data.materials[0] = self.extra(kind)
        second(o, name[len('SM_Lift_'):-5])
        return o

    def extra(self, kind):
        m = bpy.data.materials.get('M_Lift' + kind)
        if m: return m
        m = self.material.copy(); m.name = 'M_Lift' + kind; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        if kind == 'Glow':
            tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'BaseColor' in n.image.name); nt.links.new(tex.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1
        else:
            for l in list(nt.links): nt.links.remove(l)
            nt.links.new(b.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
            b.inputs['Base Color'].default_value = (.55, .68, .70, 1); b.inputs['Roughness'].default_value = .08; b.inputs['Alpha'].default_value = .13; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
        return m

    def rect(self, m, side, x, y0, y1, z0, z1, region, whole=None):
        """One flat face looking along +x (side 1) or -x (-1). whole: (y0, y1, z0, z1) that fills the region."""
        a = whole or (y0, y1, z0, z1); u = lambda y: (a[1] - y)/(a[1] - a[0]) if side > 0 else (y - a[0])/(a[1] - a[0]); v = lambda z: (a[3] - z)/(a[3] - a[2])
        p = [(x, y1, z1), (x, y0, z1), (x, y0, z0), (x, y1, z0)]; self.face(m, p, (side, 0, 0), region, [(u(q[1]), v(q[2])) for q in p])


kit = Lift(__file__)
W, HT, T = 235, 262, 8          # half width, height and thickness of the front
OP, OH = 100, 220               # half width and height of the door opening
WY0, WY1, WZ0, WZ1 = 162, 223, 29, 219
PLAIN = (.1, .1, .9, .9)


def front(b, lod):
    for s in (1, -1):
        span = lambda a, c: (min(s*a, s*c), max(s*a, s*c))
        for (a, c), z0, z1, r in (((107, WY0), 0, HT, 'col'), ((WY1, W), 0, HT, 'edge'), ((WY0, WY1), WZ1, HT, 'cap'), ((WY0, WY1), 0, WZ0, 'sill')):
            y0, y1 = span(a, c); kit.rect(b, 1, 0, y0, y1, z0, z1, r, (y0, y1, z0, z1) if s > 0 else (y1, y0, z0, z1))   # mirrored: no mark twice
            if lod < 2: kit.rect(b, -1, -T, y0, y1, z0, z1, 'teal')
        y0, y1 = span(WY0, WY1)
        if lod < 2:  # thickness seen round the machine window
            kit.bx(b, (-T, y0 - .01, WZ0 - .01), (0, y0, WZ1), {'l': ('teal', (.1, .1, .2, .9))}); kit.bx(b, (-T, y1, WZ0), (0, y1 + .01, WZ1), {'r': ('teal', (.1, .1, .2, .9))}); kit.bx(b, (-T, y0, WZ0 - .01), (0, y1, WZ0), {'t': ('teal', (.1, .1, .9, .2))})
        n = 8 if lod == 0 else 6 if lod == 1 else 4
        for i in range(n):
            y = y0 + (i + .5)*(y1 - y0)/n
            if lod == 0: kit.tube(b, (-4, y), 2, 1.1, WZ0, WZ1, 6)
            else: kit.rect(b, 1, -4, y - 1.2, y + 1.2, WZ0, WZ1, 'steel', (y - 40, y + 40, WZ0, WZ1))
    kit.rect(b, 1, 0, -107, 107, 230, HT, 'head'); kit.rect(b, -1, -T, -107, 107, OH, HT, 'teal')
    # brass frame, proud of the wall and lining the opening
    c = .5 if lod == 0 else 0; e = 'brass' if lod == 0 else None
    for y0, y1, i in ((OP - 1, 108, 'r'), (-108, -OP + 1, 'l')): kit.bx(b, (-T - 1, y0, 0), (4, y1, 230 - 9.5), {'fl' + 'r': ('brass', (0, 0, .95, 1), True)}, c, e)
    kit.bx(b, (-T - 1, -108, 220.5), (4, 108, 231), {'ft' + 'b' + 'lr': 'brass'}, c, e)
    if lod < 2: kit.rect(b, 1, .25, 114, 154, 155, 165, 'maker')
    # button plate and sign box
    kit.bx(b, (0, -140, 95), (1.6, -123, 127), {'f': 'plate', **({'lrtb': ('brass', PLAIN)} if lod < 2 else {})}, .3 if lod == 0 else 0, e)
    kit.bx(b, (0, -26, 236), (5, 26, 256), {'flrtb' if lod < 2 else 'f': ('zero', (.02, .05, .12, .95))})


def machine(b, lod):
    n = (14, 8, 5)[lod]
    # counterweight close behind the left bars, dark ribbed plate around it
    kit.bx(b, (-42, 176, 24), (-20, 226, 138), {'f': 'weight', **({'rt': ('weight', (0, 0, .34, 1))} if lod < 2 else {})})
    kit.rect(b, 1, -62, 156, 234, 0, HT, 'ribs'); kit.bx(b, (-62, 234, 0), (-T, 234.1, HT), {'r': ('ribs', (0, 0, .7, 1))})
    if lod < 2:
        for y in (170, 228): kit.bx(b, (-33, y, 0), (-29, y + 4, HT), {'fr': ('steel', PLAIN, True)})
        for y in (198, 204): kit.tube(b, (-31, y), 2, .8, 146, HT, 4 if lod else 6, 'dark')
        kit.bx(b, (-34, 195, 138), (-28, 207, 146), {'flrt': ('steel', PLAIN)})
    # motor across the right window, cable drum in its middle, base and cabinet
    kit.bx(b, (-88, -231, 0), (-24, -158, 36), {'f': 'base', 'l': 'base', 't': ('base', (.15, .2, .85, .8))}, .5 if lod == 0 else 0)
    kit.tube(b, (-56, 70), 1, 23, -229, -197, n, 'blue', 'blueend'); kit.tube(b, (-56, 70), 1, 23, -185, -160, n, 'blue', 'blueend')
    kit.tube(b, (-56, 72), 1, 32, -197, -185, n + 2, 'red', 'red', 'red')
    if lod < 2:
        for x in (-59, -53): kit.tube(b, (x, -191), 2, .8, 103, HT, 4 if lod else 6, 'dark')
        for y in (-222, -170): kit.bx(b, (-72, y, 36), (-40, y + 7, 50), {'flr': ('dark', PLAIN)})
    kit.bx(b, (-150, -231, 0), (-104, -194, 176), {'f': 'dark', 'lt': ('dark', (.1, .4, .9, .95))}, .5 if lod == 0 else 0)


def panel(lod, s, inner):
    """Sliding panel with a tall window. s 1: viewer's left. The inner pair meets in the middle and stands in front."""
    m, g = kit.mesh(), kit.mesh()
    a, c = (.3, 50.5) if inner else (49.5, 100); x1 = -10.6 if inner else -15.2; x0 = x1 - 3.8
    y0, y1 = min(s*a, s*c), max(s*a, s*c); a, c = (9, 41.5) if inner else (58, 90.5); h0, h1 = min(s*a, s*c), max(s*a, s*c); z0, z1, v0, v1 = 1, OH - .6, 56, 194
    whole = (y0, y1, z0, z1)
    for side, x in ((1, x1), (-1, x0)):
        if lod == 2 and side < 0: kit.rect(m, side, x, y0, y1, z0, v0, 'door', whole); kit.rect(m, side, x, y0, y1, v1, z1, 'door', whole)
        else:
            for q in ((y0, y1, z0, v0), (y0, y1, v1, z1)): kit.rect(m, side, x, *q, 'door', whole)
        for q in ((y0, h0, v0, v1), (h1, y1, v0, v1)): kit.rect(m, side, x, *q, 'door', whole)
    if lod < 2:
        strip = ('teal', (.1, .1, .2, .9)); kit.bx(m, (x0, y0, z0), (x1, y1, z1), {'lr': strip})
        for f, lo, hi in (('l', (x0, h0 - 1, v0), (x1, h0, v1)), ('r', (x0, h1, v0), (x1, h1 + 1, v1)), ('t', (x0, h0, v0 - 1), (x1, h1, v0)), ('b', (x0, h0, v1), (x1, h1, v1 + 1))): kit.bx(m, lo, hi, {f: strip})
    if inner:
        y = s*3.8; lo, hi = (x1, y - 1.1, 72), (x1 + 4, y + 1.1, 182)
        if lod == 0: kit.bar(m, lo[0], hi[0], lo[1], hi[1], 72, 182, 'brass', lod)
        else: kit.bx(m, (x1 + 2.2, lo[1], 72), hi, {'flr': ('brass', (0, 0, .5, 1), True)})
    x = (x0 + x1)/2; kit.rect(g, 1, x, h0, h1, v0, v1, 'light')
    return m, g


def cabin(lod):
    m, g, q = kit.mesh(), kit.mesh(), kit.mesh(); X0, X1, Y = -323, -30, 151; w = 5
    n = 3  # the same ribs at every level
    for i in range(n):  # floor, ribs across the way in
        a, b = X0 + (X1 - X0)*i/n, X0 + (X1 - X0)*(i + 1)/n
        for j in range(n): kit.bx(m, (a, -Y + 2*Y*j/n, -3), (b, -Y + 2*Y*(j + 1)/n, .3), {'t': 'rubber'})
    if lod < 2:  # steel frame that holds the rubber down
        for lo, hi in (((X0 + w, -Y + w, 0), (X0 + 11, Y - w, .7)), ((X0 + 11, -Y + w, 0), (-50, -Y + 11, .7)), ((X0 + 11, Y - 11, 0), (-50, Y - w, .7))): kit.bx(m, lo, hi, {'t': ('steel', (0, 0, 1, 1), hi[0] - lo[0] < 20)})
    kit.bx(m, (X1 - 8, -OP, 0), (X1 - 1, OP, .6), {'t': 'yellow'}); kit.bx(m, (X1 - 1, -Y, -12), (X1, Y, 0), {'f': ('steel', PLAIN)})
    if lod < 2: kit.bx(m, (X0, -Y, 234), (X1, Y, 241), {'t': ('dark', (.1, .4, .9, .9)), 'f': ('light', PLAIN)})
    else: kit.bx(m, (X0, -Y, 234), (X1, Y, 241), {'t': ('light', PLAIN)})
    for s in (1, -1): kit.face(m, [(X0, s*Y, 234), (X1, s*Y, 234), (X1, 0, 234), (X0, 0, 234)], (0, 0, -1), 'ceil', [(0, 0), (1, 0), (1, 1), (0, 1)])
    for f, k, lo, hi in (('r', 'l', (X0 + w, Y - w, 0), (X1, Y, 84)), ('l', 'r', (X0 + w, -Y, 0), (X1, -Y + w, 84)), ('f', 'k', (X0, -Y, 0), (X0 + w, Y, 84))):
        kit.bx(m, lo, hi, {f: 'cabin', 't': ('light', PLAIN), **({k: ('teal', PLAIN)} if lod < 2 else {})})
        kit.bx(m, (lo[0], lo[1], 214), (hi[0], hi[1], 234), {f: 'trim', 'b': ('light', PLAIN), **({k: ('teal', PLAIN)} if lod < 2 else {})})
    posts = [(X0, y) for y in (-Y, -3, Y - 6)] + [(x, y) for x in ((X0 + X1)/2 - 3, X1 - 6) for y in (-Y, Y - 6)]
    for x, y in posts: kit.bx(m, (x, y, 84), (x + 6, y + 6, 214), {'fklr': 'post'}, .4 if lod == 0 else 0)
    # jambs beside the cabin door and the beam above it
    for s in (1, -1): y0, y1 = sorted((s*OP, s*(Y - w))); kit.bx(m, (-50, y0, 0), (-42, y1, 234), {'k': ('jamb', (0, 0, 1, 1) if s > 0 else (1, 0, 0, 1)), 'f': ('teal', PLAIN), ('r' if s > 0 else 'l'): ('light', (.1, .1, .25, .9))})
    kit.bx(m, (-50, -OP, 220), (-42, OP, 234), {'k': ('trim', (.1, 0, .8, 1)), 'fb': ('light', PLAIN)})
    if lod < 2: kit.rect(m, -1, -50.25, 111, 135, 118, 152, 'notice')
    kit.bx(m, (-51.5, -17, 220.6), (-50, 17, 233.4), {'k': ('zero', (.02, .05, .12, .95)), **({'lrtb': ('dark', PLAIN)} if lod < 2 else {})})
    kit.bx(m, (X1, -148, -12), (-21, 148, .3), {'tf': ('steel', (0, 0, 1, 1))})  # sill under the cabin doors
    # handrail and the plate with the buttons
    r, t = 2.1, (8, 5, 3)[lod]
    for y in (-Y + 13, Y - 13): kit.tube(m, (y, 92), 0, r, X0 + 13, -62, t, 'brass', 'brass')
    kit.tube(m, (X0 + 13, 92), 1, r, -Y + 13, Y - 13, t, 'brass')
    if lod == 0:
        for x in (-280, -180, -85):
            for s in (1, -1): a, b = sorted((s*(Y - w), s*(Y - 13))); kit.bx(m, (x - 1.2, a, 82), (x + 1.2, b, 90.5), {'fktb': ('brass', PLAIN)})
        for y in (-90, 0, 90): kit.bx(m, (X0 + w, y - 1.2, 82), (X0 + 13, y + 1.2, 90.5), {'lrtb': ('brass', PLAIN)})
    if lod < 2: kit.bx(m, (-52, -137, 79), (-50, -113, 145), {'k': 'bplate', 'lrtb': ('brass', PLAIN)}, .3 if lod == 0 else 0)
    if lod < 2: kit.rect(m, -1, -50.25, -145, -105, 158, 168, 'maker')
    if lod < 2: kit.bx(m, (-55, 113, 84), (-50, 133, 112), {'k': 'phone', 'lrtb': ('teal', PLAIN)}, .4 if lod == 0 else 0)   # emergency telephone under the notice
    if lod == 0:  # plates behind the feet of the rail brackets
        for x in (-280, -180, -85):
            for s in (1, -1): a, b = sorted((s*(Y - w), s*(Y - w - .7))); kit.bx(m, (x - 3.4, a, 80), (x + 3.4, b, 83.6), {'fktb': ('brass', PLAIN), 'r' if s > 0 else 'l': ('brass', PLAIN)})
    # glass above the rail
    for f, lo, hi in (('r', (X0 + 6, Y - 3, 84), (X1 - 6, Y - 3 + .1, 214)), ('l', (X0 + 6, -Y + 3, 84), (X1 - 6, -Y + 3.1, 214)), ('f', (X0 + 3, -Y + 6, 84), (X0 + 3.1, Y - 6, 214))): kit.bx(g, lo, hi, {f: ('light', PLAIN)})
    # light strips and lit buttons
    for lo, hi in (((X0 + 16, -Y + 16, 232.6), (-64, -Y + 21, 234)), ((X0 + 16, Y - 21, 232.6), (-64, Y - 16, 234)), ((X0 + 16, -Y + 21, 232.6), (X0 + 21, Y - 21, 234)), ((-69, -Y + 21, 232.6), (-64, Y - 21, 234))): kit.bx(q, lo, hi, {'b' if lod else 'bfklr': ('lamp', PLAIN)})
    if lod < 2:
        for z, r in ((128, 'kamber'), (111, 'knob'), (94, 'kred')): kit.tube(q, (-125, z), 0, 4, -52, -53.4, 12 if lod == 0 else 6, r, r)
    return m, g, q


def build(lod):
    b, q = kit.mesh(), kit.mesh(); front(b, lod); machine(b, lod)
    for y0, y1 in ((-130, -26), (26, 130)): kit.bx(q, (0, y0, 250), (3, y1, 254), {'fb' + ('tlr' if lod == 0 else ''): ('lamp', PLAIN)})
    kit.tube(q, (-131.5, 111), 0, 4.4, 1.6, 3.2, (16, 8, 5)[lod], 'knob', 'knob')
    sign = kit.mesh(); kit.rect(sign, 1, 5.1, -25, 25, 237, 255, 'zero'); out = {'Body': b, 'Glow': q, 'SignGlow': sign}
    for name, s, inner in (('LeftIn', 1, 1), ('LeftOut', 1, 0), ('RightIn', -1, 1), ('RightOut', -1, 0)): out[name], out[name + 'Glass'] = panel(lod, s, inner)
    out['Cabin'], out['CabinGlass'], out['CabinGlow'] = cabin(lod)
    c = out['CabinSignGlow'] = kit.mesh(); kit.rect(c, -1, -51.6, -15.5, 15.5, 221.3, 232.7, 'zero')
    return out


kit.done(build)
