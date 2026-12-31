"""What is drawn on the Karsen Scout's own atlas: colour, relief, roughness, metal and lacquer of every piece, in car centimetres."""
import numpy as np

from raster import step

LINEAR = lambda h: np.array([((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)])
NAMED = dict(paint=(.932277, .827726, .666117), ruby=(.425905, .044553, .051122), aluminium=(.42, .43, .45), rim=(.35, .37, .40), rubber=(.013, .013, .014),
             LampHouse=(.013, .014, .017), LampRim=(.62, .63, .66), LampRun=(.62, .64, .68), LampHead=(.45, .48, .55), LampTail=(.40, .020, .024),
             LampDark=(.045, .004, .005), LampBrake=(.44, .028, .030), LampReverse=(.62, .62, .64))
# roughness, metal and lacquer of the finishes in Assets/Vehicles/Surface, by number
FINISH = {0: (.5, 0, 0), 1: (.38, 0, 1), 2: (.86, 0, 0), 3: (.48, 0, 0), 4: (.72, 0, 0), 5: (.34, .85, 0), 6: (.24, 0, 1), 7: (.92, 0, 0), 8: (.8, 0, 0), 9: (.3, 0, 1)}
OWN = dict(rubber=(.78, 0, 0), aluminium=(.24, 1, 0), rim=(.26, 1, 0), Bay7C828A=(.28, 1, 0), LampHouse=(.4, 0, 0), LampRim=(.2, 1, 0), LampRun=(.3, 0, 0), LampHead=(.08, 0, 0),
           LampTail=(.2, 0, 1), LampDark=(.3, 0, 0), LampBrake=(.2, 0, 1), LampReverse=(.25, 0, 0), onyx=(.62, 0, 0), Bay161719=(.62, 0, 0))


def draw(s, slot, first, finish, part, pivot):
    """s: the sheet. slot, first (its slot before it became part of the steering wheel), finish, part: one value per texel."""
    shape = s.face.shape
    colour, rough, metal, lacquer, height = np.zeros((*shape, 3)), np.zeros(shape), np.zeros(shape), np.zeros(shape), np.zeros(shape)
    is_ = {}
    for k in np.unique(slot[s.own]):
        k = str(k)
        m = is_[k] = slot == k
        colour[m] = NAMED[k] if k in NAMED else LINEAR(k[3:]) if k.startswith("Bay") else (.0065, .0072, .0085)
        for f in np.unique(finish[m]):
            here = m & (finish == f)
            rough[here], metal[here], lacquer[here] = OWN[k] if k in OWN else FINISH[int(f)]
    none = np.zeros(shape, bool)
    of = lambda *names: np.logical_or.reduce([is_.get(n, none) for n in names])
    x, y, z = np.moveaxis(s.p, -1, 0)
    body = part == "Body"
    wheel = (part == "Roda_DE") | (part == "Roda_TE")
    grain = np.random.default_rng(19).normal(0, 1, shape)

    # leather, and stitched ribs across the seats: a plain service interior
    cloth = of("Bay414D59", "Bay252D38", "Bay272A30") & ~wheel
    colour[cloth] *= (1 + .08 * grain)[cloth][:, None]
    seat = of("Bay414D59") & body & (z > 38) & (abs(y) > 8) & (x < 16)
    along = np.where(abs(s.n[..., 2]) > .7, x, z)
    rib = np.exp(-((along % 7 - 3.5) / .3) ** 2)
    height[seat] = (-.25 * rib)[seat]
    colour[seat] *= (1 - .45 * rib)[seat][:, None]

    # behind the slats of the grille and in the lower mouth: fine horizontal fins
    dark = of("Bay131920") & body & (s.n[..., 0] > .12) & (x > 170)
    fin = .5 + .5 * np.cos(2 * np.pi * z / np.where(z > 48, 1.1, 1.7))
    plate_ = (abs(y) < 26.4) & (x > 226.5)
    dark &= ~plate_
    colour[dark] = (np.array([.0024, .0024, .0028]) + fin[..., None] * [.009, .0095, .011])[dark]
    rough[dark], height[dark] = (.8 - .3 * fin)[dark], (.3 * fin)[dark]
    # pillars and window frames are smooth, the lower trims have a fine grain
    trim = of("Bay121820")
    smooth = trim & (z > 88)
    rough[smooth] = .3
    height[trim & ~smooth] = (.012 * grain)[trim & ~smooth]
    # raised edge of the blank plates
    plate = of("BayD8DFE4") & (abs(s.n[..., 0]) > .7)
    mid = np.where(x > 0, 42.44, 80.63)
    edge = np.minimum(25.5 - abs(y), 5.4 - abs(z - mid))
    frame = (1 - step(.28, abs(edge - .75), .15))
    height[plate] = (.1 * frame)[plate]
    colour[plate] *= (1 - .3 * frame)[plate][:, None]

    # lamps
    lamp = of(*[k for k in is_ if k.startswith("Lamp")])
    rows = lambda c, pitch, deep: deep * (.5 + .5 * np.cos(2 * np.pi * c / pitch))
    m = of("LampHouse")
    height[m] = rows(z, .95, .07)[m]
    m = of("LampRun")
    height[m] = rows(y * .8 + z * .6 - x * .5, .8, .05)[m]
    m = of("LampTail", "LampBrake", "LampReverse")
    round_ = np.arctan2(-45 - y, -175 - x) * 42
    height[m] = np.maximum(rows(round_, 1.1, .05), rows(z, 1.1, .05))[m]
    m = of("LampHead")
    if m.any():  # rings of the lens round the middle of each projector
        q = s.p[m]
        r = np.zeros(len(q))
        which = np.digitize(q[:, 1], (-69.8, -63))
        for k in (which == 0, which == 1, which == 2):
            if k.any():
                r[k] = np.linalg.norm(q[k] - (q[k].min(0) + q[k].max(0)) / 2, axis=1)
        colour[m] *= (.7 + .4 * np.cos(r * 2.4) ** 2)[:, None]

    # wheels, in the coordinates of their own axle
    for w in ("Roda_DE", "Roda_TE"):
        here = part == w
        q = s.p - pivot[w]
        r, turn, wide = np.hypot(q[..., 0], q[..., 2]), np.arctan2(q[..., 2], q[..., 0]), q[..., 1]
        R, side = pivot[w][2], s.n[..., 1]
        rubber = here & of("rubber")
        road = rubber & (r > R - 1.)
        t = (wide + 9.5) / 19.
        groove = np.zeros(shape)
        for c in (.27, .42, .58, .73):
            groove = np.maximum(groove, 1 - step(.35, abs(wide - (c * 19 - 9.5)), .3))
        blocks = turn * 44 / (2 * np.pi) + 2.2 * abs(t - .5)
        slit = (1 - step(.055, abs(blocks % 1 - .5), .05)) * ((t < .25) | (t > .75) | (abs(t - .5) < .06))
        deep = np.maximum(groove, slit)
        height[road], colour[road] = (-.45 * deep)[road], (np.array([.017, .017, .018]) * (1 - .8 * deep)[..., None])[road]
        wall = rubber & ~road & (side < 0)
        band = 1 - step(.1, abs(r - 25.), .12) + (1 - step(.1, abs(r - 29.9), .12))
        ribs = ((r > 26.2) & (r < 27.)) * (.5 + .5 * np.sign(np.sin(turn * 90)))
        height[wall], rough[wall] = (.13 * band + .06 * ribs)[wall], (.74 - .2 * band - .1 * ribs)[wall]
        # turned metal: fine rings on the disc. On the blades they flickered as stripes
        disc = here & of("Bay7C828A")
        rough[disc] = (.28 + .08 * np.sin(r * 9))[disc]
        colour[disc] *= (1 - .55 * step(.0, 8.8 - r, .5))[disc][:, None]
    return dict(colour=colour, rough=rough, metal=metal, lacquer=lacquer, height=height, paint=of("paint").astype(float), lamp=lamp)
