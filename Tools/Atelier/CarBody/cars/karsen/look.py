"""What light.py, atlas.py and game_car.py need to know about the Karsen Scout: parts, budgets and texture density."""
import numpy as np

import drawing
import lamps
import wheels

HINGED = [("Front-1", "Front1"), ("Rear-1", "Rear1"), ("Hood",), ("Boot",), ("Roda_DE", "Roda_DD", "Roda_TE", "Roda_TD")]
COPIES = {"Front1": "Front-1", "Rear1": "Rear-1", "Roda_DD": "Roda_DE", "Roda_TD": "Roda_TE", "Bay.base1": "Bay.base-1", "Bay.rod1": "Bay.rod-1"}  # drawn as the mirror image of
KEEP_LAMPS = True  # the grooves of the tail lamp are narrower than the grid that looks for hidden faces
LAMP_PARTS = ("Body", "Boot")  # the inner half of the tail lamp goes up with the boot lid
CABIN = ("Bay414D59", "Bay252D38", "BayB7252C", "Bay9EAAB6", "Bay95E6F5", "Bay242932", "Bay272A30")
LINING = ("Bay15181C", "Bay1C2026")
BEHIND = (*LINING, "Bay242932")  # sheets that lie against the back of the outside
OUTSIDE = ("paint", "Bay121820", "onyx", "Bay131920")
STAYS = (("Body", "Bay131920"),)  # the mesh of the grille shows in slits of 2 mm between its strips
FAR_STAYS = (("Body", "Bay131920"), ("Body", "paint"), ("Boot", "paint"), ("Body", "aluminium"), ("Body", "Bay121820"), ("Front-1", "Bay9EAAB6"), ("Front1", "Bay9EAAB6"))  # behind the slats and the plates: without them the far levels opened there
FAR_SHUT = dict(LOD2=.1, LOD3=.2)  # cm the edges of doors, bonnet, boot lid and lamps may bend in the far levels, on both sides alike
FAR_CABIN = dict(LOD2=3, LOD3=5)  # seats and dashboard need this many times more pixels than the rest to stay there
FAR_WHEELS = dict(LOD2=.6, LOD3=.6)  # share of the error the wheels take in the two far levels
FAR_MIRROR = ("Bay9EAAB6",)  # it stands 1 cm out, or the coarse casing comes through
FAR_SINK = 2.2  # cm: the lining came through the bumper as grey patches
FAR_ROOF = (122, 4)  # cm: above this height the lining goes down by this much
SINK = .6  # cm they stand back from it
BELT = 88  # cm: above it all of the inside stays, or the sky shows through the roof from below
STEERING = "Bay272A30"
JOINT = "Bay161719"


def far_fine(c, part, parts):
    """Mirrors and door handles, by the centre of each face: they keep a finer shape in the two far levels."""
    front, rear = (np.isin(part, [parts.index(n + e) for e in ("-1", "1")]) for n in ("Front", "Rear"))
    y = abs(c[:, 1])
    mirror = front & (y > 88) & (c[:, 2] > 97)
    handle = front & (abs(c[:, 0] - 3.4) < 13) & (abs(c[:, 2] - 86) < 4) | rear & (abs(c[:, 0] + 94) < 13) & (abs(c[:, 2] - 89) < 4)
    return mirror | handle & (y > 70)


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


def steady(m, slots, parts):
    """The drawn joints (bumper to wing, filler flap) are bars .04 cm over the skin with sides nobody sees. They get a slot of their own, keep only the top
    and stand .05 cm higher, so the light skin cannot come through them. The boxes are in game centimetres."""
    print("needles closed", without_slivers(m, slots, parts))
    slots.append(JOINT)
    p = m["p"]
    c = p.mean(1)
    x, y, z = c[:, 0], c[:, 1], c[:, 2]
    on = (m["slot"] == slots.index("onyx")) & (m["part"] == parts.index("Body")) & (abs(y) > 60)
    on &= (x > -196) & (x < -146) & (z > 63.5) & (z < 77.6) | (x > 162) & (x < 194) & (z > 62) & (z < 67) | (y > 0) & (x > -148) & (x < -127) & (z > 86.5) & (z < 101)
    f = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0])
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
    top = on & (f[:, 1] * np.sign(y) > .5)
    m["slot"][top] = slots.index(JOINT)
    p[top] += .05 * f[top][:, None]
    p[on & ~top] = p[on & ~top][:, :1]  # without area: dropped below
    return int(top.sum())


def settle(m, slots, parts):
    """Three marks the player saw near by. A corner of the door skin that took the direction of its joint, the uneven light on the dark cowl,
    and slits of white paint seen from inside between the linings of the pillars."""
    p, n, c = m["p"], m["n"], m["p"].mean(1)
    slot, part = np.array(slots)[m["slot"]], np.array(parts)[m["part"]]
    f = np.cross(p[:, 2] - p[:, 0], p[:, 1] - p[:, 0])
    size = np.linalg.norm(f, axis=1)
    f /= np.maximum(size, 1e-9)[:, None]
    lean = (n * f[:, None]).sum(2)
    door = np.char.startswith(part.astype(str), "Rear") & (slot == "paint") & (size > 4) & (c[:, 2] > 80) & (c[:, 2] < 100)
    for i in np.flatnonzero(door & (lean.min(1) < .3)):
        good = lean[i] > .8
        n[i, ~good] = n[i, good].mean(0) / np.linalg.norm(n[i, good].mean(0))
    cowl = (slot == "Bay121820") & (part == "Body") & (c[:, 0] > 94) & (c[:, 2] > 96) & (c[:, 2] < 103) & (n[:, :, 2].min(1) > .86)
    x, y = p[cowl][..., 0].ravel() / 100, p[cowl][..., 1].ravel() / 100
    terms = np.c_[np.ones(len(x)), x, x * x, abs(y), y * y, x * abs(y)]
    old = n[cowl].reshape(-1, 3) * np.c_[np.ones(len(y)), np.where(y > 0, -1, 1), np.ones(len(y))]
    even = terms @ np.linalg.lstsq(terms, old, rcond=None)[0]
    even[:, 1] = np.minimum(even[:, 1], 0) * np.where(y > 0, -1, 1) * (abs(y) > .001)
    n[cowl] = (even / np.linalg.norm(even, axis=1, keepdims=True)).reshape(-1, 3, 3)
    spots = np.array([[-128, 73, 111], [-133, 75, 108], [-124, 83, 96], [-112, 88, 80], [-100, 91, 65]])  # where the gaps look at
    close = np.linalg.norm(p[:, :, None] * np.where(p[:, :, None, 1:2] < 0, [1, -1, 1], 1) - spots, axis=3).min((1, 2)) < 6
    pillar = (slot == "paint") & (part == "Body") & close & (size > .6)
    back = {k: v[pillar].copy() for k, v in m.items()}
    back["p"] = (back["p"] - 1. * back["n"])[:, ::-1]
    back["n"] = -back["n"][:, ::-1]
    back["slot"][:] = slots.index("Bay242932")
    back["uv"][:] = slots.index("Bay242932")
    print("settled: corners", int((door & (lean.min(1) < .3)).sum()), "cowl", int(cowl.sum()), "behind the pillars", int(pillar.sum()))
    return {k: np.concatenate([v, back[k]]) for k, v in m.items()}


def budget(part, slot):
    """Group, share of the faces kept in LOD0, error in cm, whether its border may not move, and the angle of its creases (None keeps the drawn normals)."""
    if part.startswith("Roda_"):
        return "tyre" if slot == "rubber" else "rim", 1, 0, True, None
    if slot.startswith("Lamp"):
        return "lamp", 1, 0, True, None
    if slot in ("window", "glass"):
        return "pane", .5, .1, True, None
    if slot == STEERING:
        return "steering", 1, 0, True, None
    if slot in LINING:
        return "lining", .2, .4, False, 40
    if part.startswith("Bay."):
        return "engine", .5, .2, False, 30
    if slot == JOINT:  # laid on the skin: straight runs join, nothing moves off the line
        return "seam", .5, .02, False, None
    if slot == "onyx":  # shut lines and seals, below the skin or beside the glass
        return "seam", .4, .07, False, 40
    if slot in ("Bay131920", "aluminium") and part == "Body":  # floor of the grille and its bright frame
        return "grille", 1 if slot == "Bay131920" else .6, .04 if slot != "Bay131920" else 0, True, None
    if slot == "Bay95E6F5" or slot == "Bay414D59" and part == "Body":  # bars of the screen and slats of the vents: small boxes that reduction turns into wedges
        return "screen", 1, 0, False, 40
    if slot in CABIN:
        return "cabin", .25, .6, False, 40
    if slot != "paint":
        return "trim", .32, .2, True, None
    return "skin", .5, .12, True, None


SIZE = 2048  # pixels of the drawn atlas
# texels per centimetre against the average of the car
DENSITY = dict(lamp=2.2, rim=1.7, tyre=1.1, steering=1.5, skin=1., trim=1.1, seam=.8, grille=1.1, pane=.3, cabin=.8, screen=1.2, engine=.6, lining=.22)
DOORS = ("Front-1", "Front1")
# level, share of the faces, error in cm, weight of the normals, visibility grid in cm (0 keeps the inside) and cells a face must win
LEVELS = [("LOD1", .42, .8, .3, 0, 0), ("LOD2", .15, 1.9, .8, 2, 8), ("LOD3", .03, 4.6, 1.2, 2, 14)]  # a 4 cm grid tore the mouth of the bumper
STRETCH = 40  # weight of the texture, in cm for the whole atlas
