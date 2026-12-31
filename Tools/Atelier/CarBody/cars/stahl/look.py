"""What light.py, atlas.py and game_car.py need to know about the Stahl Vektor: parts, budgets and texture density."""
import numpy as np

import drawing
import lamps
import wheels

HINGED = [("Front-1", "Front1"), ("Rear-1", "Rear1"), ("Hood",), ("Boot",), ("Roda_DE", "Roda_DD", "Roda_TE", "Roda_TD")]
COPIES = {"Front1": "Front-1", "Rear1": "Rear-1", "Roda_DD": "Roda_DE", "Roda_TD": "Roda_TE", "Bay.base1": "Bay.base-1", "Bay.rod1": "Bay.rod-1"}  # drawn as the mirror image of
KEEP_LAMPS = True  # the grooves of the tail lamp are narrower than the grid that looks for hidden faces
LAMP_PARTS = ("Body", "Boot")  # the inner half of the tail lamp goes up with the boot lid
CABIN = ("Bay414D59", "Bay252D38", "BayB7252C", "Bay9EAAB6", "Bay95E6F5", "Bay242932", "Bay272A30", "Bay1A1D21")
LINING = ("Bay15181C", "Bay1C2026")
BEHIND = (*LINING, "Bay242932")  # sheets that lie against the back of the outside
HONEY, WALL = "Bay1A1D22", "Bay1A1D21"  # front faces of the honeycomb, and the walls of its cells, which the far levels leave out
OUTSIDE = ("paint", "Bay121820", "onyx", "Bay131920", HONEY, WALL)
STAYS = (("Body", "Bay131920"), ("Body", HONEY), ("Body", WALL))  # the mesh of the grille shows in slits of 2 mm between its strips
FAR_STAYS = (("Body", "Bay131920"), ("Body", HONEY), ("Body", "paint"), ("Boot", "paint"), ("Body", "aluminium"), ("Body", "Bay121820"), ("Boot", "Bay121820"), ("Body", "Bay15181C"), ("Front-1", "Bay9EAAB6"), ("Front1", "Bay9EAAB6"))  # behind the slats and the plates: without them the far levels opened there
PANES_APART = True  # near only: the frame of the rear quarter glass slid over the pane in LOD1
FAR_SHUT = dict(LOD2=.1, LOD3=.2)  # cm the edges of doors, bonnet, tailgate and lamps may bend in the far levels, on both sides alike
FAR_CABIN = dict(LOD2=4, LOD3=7)  # seats and dashboard need this many times more pixels than the rest to stay there
FAR_WHEELS = dict(LOD2=.7, LOD3=.8)  # share of the error the wheels take in the two far levels
HANDLES = ((4.6, 85.), (-94.5, 87.4))  # x and z of the grips of the front and the rear door
FAR_MIRROR = ("Bay9EAAB6",)
FAR_SINK = 1.5  # cm: the lining came through the bumper as grey patches
FAR_ROOF = (124, 4)  # cm: above this height the lining goes down by this much
SINK = 1.3  # cm they stand back from it
BELT = 88  # cm: above it all of the inside stays, or the sky shows through the roof from below
STEERING = "Bay272A30"
JOINT = "Bay161719"
TUCK = (("Boot", ("Bay242932",), (-197.2, 43.9, 131.5), 1., (7., 0, -1.5)),  # through the face of the roof spoiler, as a dark triangle
        ("Body", ("onyx", "Bay242932"), (-225., 59., 99.5), .9, (.9, 0, 0)),  # through the tailgate over its lamp, as a dot
        ("Body", ("onyx",), (-223.3, 59.5, 102.1), .5, (.8, 0, 0)),  # the same dot, two centimetres higher
        ("Body", ("Bay242932",), (-228.4, 59.8, 93.4), .5, (1.8, 0, 0)))  # between the shut line and the lamp, as a grey triangle


BARS = []  # whether the honeycomb keeps its bars, one answer for each far level, in the order of LEVELS


def bars(c):
    """The front faces of the honeycomb in the finished near level: a coarser one fell into thorns. As a sheet of their own they stay whole and only the sides go."""
    from pathlib import Path
    from scipy.spatial import cKDTree
    from fvc import read
    pivot, sections = read(Path(__file__).resolve().parents[5] / "output/stahl-light/named/stahl.fvc")["Body"]
    front = (dict(sections)[HONEY].reshape(-1, 3, 8)[:, :, :3] + pivot).mean(1)
    return cKDTree(front).query(c, distance_upper_bound=.02)[0] < .02


def far_fine(c, part, parts):
    """What falls apart first in the two far levels, by the centre of each face: mirrors, door handles, the windscreen pillars, the frame of the rear window,
    the corner over the tail lamp the sills and the feet of the doors. The honeycomb keeps its bars in LOD2; in LOD3 a cell is smaller than a pixel."""
    front, rear = (np.isin(part, [parts.index(n + e) for e in ("-1", "1")]) for n in ("Front", "Rear"))
    body, boot = part == parts.index("Body"), part == parts.index("Boot")
    x, y, z = c[:, 0], abs(c[:, 1]), c[:, 2]
    mirror = front & (y > 84.5) & (z > 96)
    handle = (front & (abs(x - HANDLES[0][0]) < 13) & (abs(z - HANDLES[0][1]) < 4) | rear & (abs(x - HANDLES[1][0]) < 13) & (abs(z - HANDLES[1][1]) < 4)) & (y > 80)
    corner = front & (x > 86) & (z > 90)
    glass = boot & (z > 98) & (z < 125) & (y > 20)
    lamp = body & (x < -205) & (z > 88) & (z < 106) & (y > 48)
    sill = body & (y > 78) & (z < 36) & (x > -75) & (x < 105)
    foot = (front | rear) & (z < 37) & (abs(x + 6) < 14)  # where both doors meet the sill
    pillar = body & (x > 15) & (x < 108) & (z > 96) & (z < 136) & (y > 46) & (y < 80)  # white and dark strips side by side
    roof = body & (z > 136) & (z < 140.4) & (y > 47.2) & (y < 53) & (x > -112) & (x < -35)  # the white strip between rail and doors
    fine = roof | pillar | mirror | handle | corner | glass | lamp | sill | foot
    BARS.append(len(BARS) % 2 == 0)
    return fine | bars(c) if BARS[-1] else fine


def fit(part, slot, p, pivot):
    """The file already holds the final place of everything, and the steering wheel has its own slot."""
    return p, np.zeros(len(p), bool)


def without_slivers(m, slots, parts, thin=.35, short=1.2):
    """A needle in the middle of a panel receives no texels and shows as a dark scratch. Its short edge closes to one point.
    Corners on a border of the paint stay, so no seam moves."""
    k = np.flatnonzero((m["slot"] == slots.index("paint")) & np.isin(m["part"], [i for i, n in enumerate(parts) if not n.startswith(("Bay.", "Roda_"))]))
    p = m["p"][k].astype(float)
    ids = np.unique(np.c_[p.reshape(-1, 3).round(3), np.repeat(m["part"][k], 3)], axis=0, return_inverse=True)[1].reshape(-1, 3)
    e = np.sort(ids[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    pair, count = np.unique(e, axis=0, return_counts=True)
    border = np.zeros(ids.max() + 1, bool)
    border[pair[count != 2].ravel()] = True
    place, turn = np.zeros((ids.max() + 1, 3)), np.zeros((ids.max() + 1, 3))
    place[ids.ravel()], turn[ids.ravel()] = p.reshape(-1, 3), m["n"][k].reshape(-1, 3)
    side = np.linalg.norm(p[:, [1, 2, 0]] - p, axis=2)
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    to, busy, done = np.arange(len(place)), np.zeros(len(place), bool), 0
    for f in np.flatnonzero((area / side.max(1) < thin) & (side.min(1) < short)):
        i = side[f].argmin()
        a, b = ids[f, i], ids[f, (i + 1) % 3]
        if border[a]:
            a, b = b, a  # a goes to b
        near = (ids == a).any(1)
        if border[a] or busy[ids[near]].any():
            continue
        old, new = place[ids[near]], place[np.where(ids[near] == a, b, ids[near])]
        g, h = (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) for t in (old, new))
        live = np.linalg.norm(h, axis=1) > 1e-3
        if ((g * h).sum(1)[live] <= .8 * np.linalg.norm(g, axis=1)[live] * np.linalg.norm(h, axis=1)[live]).any():
            continue  # a neighbour would fold over
        to[a], done = b, done + 1
        busy[ids[near]] = True
    moved = to[ids] != ids
    q, n = m["p"][k], m["n"][k]
    q[moved], n[moved] = place[to[ids]][moved], turn[to[ids]][moved]
    m["p"][k], m["n"][k] = q, n
    return done


def apart(m, slots, parts):
    """The painted sides of a panel leave its skin by .03 cm. On the same points the simplifier gave corners of the skin the normal of the side,
    which showed as white teeth along the bonnet."""
    k = np.flatnonzero((m["slot"] == slots.index("paint")) & np.isin(m["part"], [i for i, n in enumerate(parts) if not n.startswith(("Bay.", "Roda_"))]))
    p, n = m["p"][k].astype(float), m["n"][k].astype(float)
    ids = np.unique(np.c_[p.reshape(-1, 3).round(2), np.repeat(m["part"][k], 3)], axis=0, return_inverse=True)[1].reshape(-1, 3)
    flat = (np.linalg.norm(n - n[:, :1], axis=2) < .012).all(1)
    edges = {}
    for f, t in enumerate(ids.tolist()):
        for i in range(3):
            edges.setdefault(tuple(sorted((t[i], t[(i + 1) % 3]))), []).append((f, i))
    away = np.zeros((ids.max() + 1, 3))
    wall = np.zeros(len(k), bool)
    for pair in edges.values():
        for f, i in pair:
            for g, j in pair:
                if f != g and flat[f] and not flat[g] and n[f, 0] @ n[g, j] < .75:
                    wall[f] = True
                    away[ids[g]] += n[g]
    # the second triangle of each side touches the skin with one corner only
    for pair in edges.values():
        for a, _ in pair:
            for b, _ in pair:
                if flat[a] and flat[b] and wall[a] and n[a, 0] @ n[b, 0] > .9:
                    wall[b] = True
    move = away / np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-9)
    p[wall] -= .03 * move[ids[wall]]
    m["p"][k] = p
    return int(wall.sum())


def bare(m, slots, parts):
    """The dark parts of both bumpers never open and closed bays stand behind them: the lining on their back would only come through."""
    from scipy.spatial import cKDTree
    c = m["p"].mean(1)
    body = m["part"] == parts.index("Body")
    trim = np.isin(m["slot"], [slots.index(s) for s in ("Bay121820", "Bay131920")]) & body
    line = np.flatnonzero((m["slot"] == slots.index("Bay242932")) & body & ((c[:, 0] > 205) & (c[:, 2] < 70) | (c[:, 0] < -205) & (c[:, 2] < 48)))
    dots = np.concatenate([c[trim], m["p"][trim].reshape(-1, 3)])
    gone = line[cKDTree(dots).query(c[line])[0] < 2.2]
    # only where no paint is nearer
    paint = (m["slot"] == slots.index("paint")) & body
    gone = gone[cKDTree(c[paint]).query(c[gone])[0] > cKDTree(dots).query(c[gone])[0]]
    m["p"][gone] = m["p"][gone][:, :1]
    # the lining of the bumper ends on the lower border of its skin and showed there as dark crumbs
    k = np.flatnonzero((m["slot"] == slots.index("Bay242932")) & body)
    p = m["p"][k]
    p[(p[:, :, 0] < -226) & (p[:, :, 2] > 45) & (p[:, :, 2] < 72)] += (2., 0, 0)
    m["p"][k] = p
    # single corners of sheets behind the skin that came through it: part, slots, place, how far around, way inwards
    for part, names, at, r, way in TUCK:
        k = np.flatnonzero((m["part"] == parts.index(part)) & np.isin(m["slot"], [slots.index(s) for s in names]))
        p = m["p"][k]
        p[np.linalg.norm(p * (1, 0, 1) + abs(p) * (0, 1, 0) - at, axis=2) < r] += way
        m["p"][k] = p
    return len(gone)


def steady(m, slots, parts):
    """The drawn joints (bumper to wing) are bars .04 cm over the skin with sides nobody sees. They get a slot of their own, keep only the top
    and stand .2 cm higher, so the light skin cannot come through them. The boxes are in game centimetres."""
    print("edge walls", apart(m, slots, parts), "needles closed", without_slivers(m, slots, parts))
    print("lining behind the bumpers left out", bare(m, slots, parts))
    slots += [JOINT, WALL]
    p = m["p"]
    f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    honey = (m["slot"] == slots.index(HONEY)) & (m["part"] == parts.index("Body"))
    m["slot"][honey & (abs(f[:, 0]) < .6 * np.linalg.norm(f, axis=1))] = slots.index(WALL)
    c = p.mean(1)
    x, y, z = c[:, 0], c[:, 1], c[:, 2]
    on = (m["slot"] == slots.index("onyx")) & (m["part"] == parts.index("Body")) & (abs(y) > 60)
    on &= (abs(y) > 74) & (x > -206) & (x < -164) & (z > 61.8) & (z < 80.2) | (abs(y) > 83) & (x > 184) & (x < 210) & (z > 61) & (z < 66.6)
    f = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0])
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
    top = on & (f[:, 1] * np.sign(y) > .5)
    m["slot"][top] = slots.index(JOINT)
    p[top] += .2 * f[top][:, None]
    p[on & ~top] = p[on & ~top][:, :1]  # without area: dropped below
    return int(top.sum())


def budget(part, slot):
    """Group, share of the faces kept in LOD0, error in cm, whether its border may not move, and the angle of its creases (None keeps the drawn normals)."""
    if part.startswith("Roda_"):
        return "tyre" if slot == "rubber" else "rim", 1, 0, True, None
    if slot.startswith("Lamp"):
        return "lamp", 1, 0, True, None
    if slot in ("window", "glass"):
        return "pane", .22, .4, True, None
    if slot == STEERING:
        return "steering", 1, 0, True, None
    if slot in LINING:
        return "lining", .11, .6, False, 40
    if part.startswith("Bay."):
        return "engine", .22, .8, False, 30
    if slot == JOINT:  # laid on the skin: straight runs join, nothing moves off the line
        return "seam", .3, .04, False, None
    if slot == "onyx":  # shut lines and seals, below the skin or beside the glass
        return "seam", .17, .22, False, 40
    if slot in (HONEY, WALL) and part == "Body":
        return "grille", 1, 0, True, None
    if slot in ("Bay131920", "aluminium") and part == "Body":  # floor of the grille and its bright frame
        return "grille", .3, .3 if slot == "Bay131920" else .04, True, None
    if slot == "Bay95E6F5" or slot == "Bay414D59" and part == "Body":  # bars of the screen and slats of the vents: small boxes that reduction turns into wedges
        return "screen", 1, 0, False, 40
    if slot == "Bay242932":  # sheets behind the panels: less exact ones came up to the skin and shaded it
        return "cabin", .09, .7 if part == "Body" else .8, False, 40
    if slot in CABIN:
        return "cabin", .23, .57, False, 40
    if slot != "paint":
        return "trim", .22, .4, True, None
    return "skin", .435, .15, True, None


SIZE = 2048  # pixels of the drawn atlas
# texels per centimetre against the average of the car
DENSITY = dict(lamp=2.2, rim=1.7, tyre=1.1, steering=1.5, skin=1., trim=1.1, seam=.8, grille=1.1, pane=.3, cabin=.8, screen=1.2, engine=.6, lining=.22)
DOORS = ("Front-1", "Front1")
# level, share of the faces, error in cm, weight of the normals, visibility grid in cm (0 keeps the inside) and cells a face must win
LEVELS = [("LOD1", .445, .68, .3, 0, 0), ("LOD2", .105, 2.4, .9, 2, 9), ("LOD3", .02, 5.2, 1.2, 2, 14)]  # a 4 cm grid tore the mouth of the bumper
STRETCH = 40  # weight of the texture, in cm for the whole atlas
