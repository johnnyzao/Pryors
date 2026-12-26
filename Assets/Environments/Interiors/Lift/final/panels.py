"""Detail for the textures of the lift, metres. None of this goes to the game. blender -b --factory-startup -P panels.py"""
import sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path.append(str(ROOT/'.agents/skills/pryors-3d-assets/scripts'))
from relief import *  # noqa: E402,F403
start(11)


def ring(x0, x1, y0, y1, t, z0, z1, b=.002):
    """Raised frame of width t."""
    for q in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)): box(*q, z0, z1, b)


def screws(P, r=.006, z=0, up=.002):
    for x, y in P: disc(x, y, r, z, z + up, 14, up*.5)


def rivets(x, y0, y1, n, z=0): screws([(x, y0 + (y1 - y0)*i/(n - 1)) for i in range(n)], .008, z, .0035)


def sheet(w, h, cuts=(), field=0):
    """Wall sheet: folded border strips riveted on, plates between them that overlap a little."""
    base(-.005); t = .035; ring(-w/2, w/2, -h/2, h/2, t, -.02, 0, .0025); ys = [-h/2 + t, *cuts, h/2 - t]
    for i, (a, b) in enumerate(zip(ys, ys[1:])): box(-w/2 + t + .004, w/2 - t - .004, a + .004, b - .004, -.02, -.0025 - .0015*(i % 2), .003)
    for y in cuts: weld(-w/2 + t, y, w/2 - t, y, -.004, .0035)


panel('col', .55, 2.62, 1100); sheet(.55, 2.62, (-.72, .10, .86))
for x in (-.258, .258): rivets(x, -1.28, 1.28, 17)
for y in (-.68, .14, .90): rivets(-.2, y, y, 2, -.003); rivets(.2, y, y, 2, -.003); screws([(-.07, y), (.07, y)], .008, -.003, .0035)
panel('edge', .12, 2.62, 240); base(-.004); box(-.04, .04, -1.27, 1.27, -.02, 0, .004); rivets(0, -1.22, 1.22, 13)
panel('head', 2.14, .32, 1500); sheet(2.14, .32); screws([(-1.02 + i*.17, y) for i in range(13) for y in (-.143, .143)], .007, 0, .003); weld(-.36, -.12, -.36, .12, -.004); weld(.36, -.12, .36, .12, -.004)
panel('cap', .61, .43, 500); sheet(.61, .43); screws([(x, y) for x in (-.285, 0, .285) for y in (-.197, .197)], .008, 0, .0035)
panel('sill', .61, .29, 500); sheet(.61, .29); screws([(x, y) for x in (-.285, 0, .285) for y in (-.127, .127)], .008, 0, .0035)

panel('door', .502, 2.186, 1000); base(-.010)                       # sliding leaf: rim, window lip, pressed fields, kick plate
wx0, wx1, wy0, wy1 = -.162, .162, -.542, .838
for q in ((-.251, .251, wy1, 1.2), (-.251, .251, -1.2, wy0), (-.251, wx0, wy0, wy1), (wx1, .251, wy0, wy1)): box(*q, -.02, 0, 0)
box(wx0 - .02, wx1 + .02, wy0 - .02, wy1 + .02, -.03, .0045, .003); ring(-.243, .243, -1.085, 1.085, .010, -.01, .0025, .002)
screws([(x, wy0 - .012 + i*(wy1 - wy0 + .024)/8) for i in range(9) for x in (wx0 - .011, wx1 + .011)], .0045, .0045, .0012)
# pressed fields: a groove frame around a raised pillow
for y0, y1 in ((-.80, -.60), (.885, 1.045)): ring(-.205, .205, y0, y1, .012, -.004, .0035, .003); box(-.185, .185, y0 + .02, y1 - .02, -.004, .002, .006)
box(-.235, .235, -1.075, -.835, -.004, .0022, .0015); screws([(x, y) for x in (-.222, -.074, .074, .222) for y in (-1.06, -.85)], .005, .0022, .0014)

panel('cabin', 2.92, .84, 1800); base(-.010)                         # dado: two fluted fields, a service hatch between them, skirting with vents
box(-1.6, 1.6, -.5, -.325, -.02, .002, .003)
for c in (-.973, .973): [box(c + k*.028 - .008, c + k*.028 + .008, -.40, -.352, .0005, .0055, .002) for k in range(-7, 8)]
for i in range(3):
    x = -.973 + i*.973; ring(x - .478, x + .478, -.318, .412, .045, -.02, 0, .003); ring(x - .425, x + .425, -.265, .359, .010, -.02, .0035, .003)
    if i != 1: box(x - .408, x + .408, -.248, .342, -.02, -.0075, .004); [box(x - .396 + k*.0528, x - .396 + k*.0528 + .040, -.232, .326, -.02, -.0005, .006) for k in range(15)]
    else:                                                            # hatch: hinge, two turn locks, louvres, stiffening frame
        box(x - .408, x + .408, -.248, .342, -.02, -.004, .004); box(x - .33, x + .33, -.19, .29, -.02, .006, .004); ring(x - .30, x + .28, .02, .26, .012, .004, .011, .004)
        [box(x - .24, x + .24, -.155 + k*.026, -.155 + k*.026 + .013, .004, .015, .005) for k in range(5)]
        for k in range(12): box(x - .352, x - .334, -.18 + k*.039, -.18 + k*.039 + .034, -.006, .0055, .003)
        for y in (-.09, .20): disc(x + .306, y, .019, .004, .012, 28); box(x + .302, x + .310, y - .014, y + .014, .010, .018, .001)
        screws([(x + a, y) for a in (-.315, .27) for y in (-.172, .275)], .007, .006, .003)
    screws([(x + s*.455, y) for s in (-1, 1) for y in (-.295, -.06, .17, .39)], .006, 0, .0016)
screws([(-1.36 + i*.34, -.375) for i in range(9)], .006, .002, .0016)
panel('trim', 2.92, .20, 1800); base(-.004); box(-1.6, 1.6, -.075, .075, -.02, 0, .004); box(-1.6, 1.6, -.062, -.052, 0, .0035, .002); [box(c + k*.022 - .006, c + k*.022 + .006, -.030, .040, -.002, .004, .002) for c in (-1.0, 0, 1.0) for k in range(-9, 10)]; screws([(-1.33 + i*.38, y) for i in range(8) for y in (-.055, .055)], .006, 0, .0016)
panel('jamb', .51, 2.34, 900); base(-.006); ring(-.255, .255, -1.17, 1.17, .04, -.02, 0, .003); box(-.205, .205, -1.12, -.36, -.02, -.001, .010); box(-.205, .205, -.33, 1.12, -.02, -.001, .010)
ring(-.185, .185, -1.10, -.38, .010, -.002, .003, .002); [box(-.150, .150, -1.06 + k*.045, -1.06 + k*.045 + .022, -.002, .0045, .004) for k in range(14)]; ring(-.185, .185, .62, 1.10, .010, -.002, .003, .002)
screws([(x, -1.1 + i*.275) for i in range(9) for x in (-.235, .235)], .006, 0, .0016)

panel('ceil', 2.93, 1.51, 1500); base(-.012)                         # half a ceiling, its middle line at the lower border; lamp trough round it
# the strips run 16-21 cm from the back, 34-39 from the front and 16-21 from the side
T = [(-1.31, -1.24), (1.06, 1.13)]; ys = (.55, .60)
box(-1.6, -1.325, -.9, .9, -.03, 0, .003); box(1.145, 1.6, -.9, .9, -.03, 0, .003); box(-1.33, 1.15, .62, .9, -.03, 0, .003)
for i in range(3):
    a, b = -1.225 + i*.758, -1.225 + (i + 1)*.758 - .008
    if i == 2:                                                       # way out through the roof, across the middle line
        box(a, b, -.20, .535, -.03, 0, .003); ring(a, b, -1.4, -.20, .035, -.03, .001, .003); box(a + .045, b - .045, -1.4, -.245, -.03, -.002, .004); ring(a + .075, b - .075, -1.4, -.275, .012, -.004, .002, .003)
        for x in (a + .20, b - .20): box(x - .055, x + .055, -.262, -.215, -.01, .005, .003); [disc(x + q, -.238, .008, .004, .008, 16) for q in (-.035, .035)]
        ring(a + .30, b - .30, -.46, -.36, .014, -.004, .010, .004); screws([(x, y) for x in (a + .017, b - .017) for y in (-.65, -.42)] + [(x, y) for x in (a + .03, b - .03) for y in (-.13, .15, .50)], .006, 0, .0016)
    elif i != 1: box(a, b, -.9, .535, -.03, 0, .003); screws([(x, y) for x in (a + .03, b - .03) for y in (-.65, -.25, .15, .50)], .006, 0, .0016)
    else:
        box(a, b, -.20, .535, -.03, 0, .003); ring(a, b, -1.4, -.20, .03, -.03, 0, .003); [box(a + .04, b - .04, -.72 + k*.03, -.72 + k*.03 + .016, -.03, -.004, .003) for k in range(17)]; screws([(x, y) for x in (a + .03, b - .03) for y in (-.13, .15, .50)], .006, 0, .0016)
panel('rubber', .97, 1.0, 1200); base(-.0030); [box(-.6, .6, -.5 + i*.025 + .004, -.5 + i*.025 + .019, -.01, 0, .0016) for i in range(40)]
box(-.6, -.478, -.6, .6, -.01, -.0005, .001); box(.478, .6, -.6, .6, -.01, -.0005, .001)

panel('shaft', 3.10, .90, 1900)                             # concrete lift of one line: joint, ties, bracket behind the guide, conduit
def concrete(w):
    box(-w, w, -.442, .442, -.03, 0, .006); base(-.012)
    for x in (-w*.36, -w*.12, w*.12, w*.36):
        for y in (-.27, .27): disc(x, y, .022, -.002, .0004, 20); disc(x, y, .012, 0, .0012, 16)
    for i in range(1, 4): weld(-w/2 + i*w/4, -.44, -w/2 + i*w/4, .44, -.0016, .0022)
concrete(3.10); box(-.13, .13, -.40, -.30, -.01, .012, .002); box(-.13, .13, .30, .40, -.01, .012, .002); screws([(x, y) for x in (-.10, .10) for y in (-.35, .35)], .012, .012, .008)
for x in (1.12, 1.17): sweep([(x + .017*math.cos(a), .017*math.sin(a)) for a in [math.pi*i/12 for i in range(13)][::-1]], -.6, .6)
box(1.08, 1.21, .15, .18, -.01, .021, .002); box(1.08, 1.21, -.18, -.15, -.01, .021, .002)
panel('shaftb', 3.20, .90, 1900); concrete(3.20)
for x in (-.98, 1.10): sweep([(x + .024*math.cos(a), .024*math.sin(a)) for a in [math.pi*i/12 for i in range(13)][::-1]], -.6, .6); box(x - .05, x + .05, .20, .23, -.01, .027, .002); box(x - .05, x + .05, -.23, -.20, -.01, .027, .002)

panel('weight', .50, 1.14, 760); base(-.012)
for i in range(15):
    y = -.57 + i*.076; [box(x, x + .160, y + .0025, y + .0735, -.03, random.uniform(-.004, 0), .004) for x in (-.246, -.080, .086)]
box(-.025, .025, -.6, .6, -.01, .008, .002); rivets(0, -.5, .5, 7, .008)
panel('ribs', .78, 2.62, 600); sweep([(-.45 + i*.0325, 0 if (i//2) % 2 else -.02) for i in range(29)], -1.4, 1.4, 'x', .004)
panel('dark', .37, 1.76, 480); base(-.004); ring(-.185, .185, -.88, .88, .02, -.02, 0, .002); box(-.155, .155, -.85, .85, -.02, 0, .003)
for y in (.52, -.72): [box(-.10, .10, y + k*.028, y + k*.028 + .013, -.01, .006, .003) for k in range(8)]
box(.10, .125, -.06, .10, 0, .012, .003); ring(-.10, .06, .20, .32, .008, -.001, .003, .001)
panel('blue', .32, .30, 480); base(0); [box(-.2, .2, -.15 + k*.025 + .008, -.15 + k*.025 + .017, -.01, .008, .002) for k in range(12)]
panel('blueend', .46, .46, 480); base(-.02); disc(0, 0, .225, -.02, 0, 48); disc(0, 0, .17, 0, .006, 48); disc(0, 0, .06, .006, .016, 32); screws([(.195*math.cos(a), .195*math.sin(a)) for a in [math.pi*k/4 for k in range(8)]], .010, 0, .006); [box(x - .004, x + .004, -.12, .12, .004, .009, .001) for x in (-.12, -.09, .09, .12)]
panel('red', .46, .46, 480); base(-.02); disc(0, 0, .225, -.02, 0, 48); disc(0, 0, .18, 0, .005, 48); disc(0, 0, .075, .005, .02, 32); screws([(.12*math.cos(a), .12*math.sin(a)) for a in [math.pi*k/3 for k in range(6)]], .012, .005, .006)
panel('base', .73, .36, 600); base(-.004); box(-.355, .355, -.17, .17, -.02, 0, .005); screws([(x, y) for x in (-.32, .32) for y in (-.135, .135)], .013, 0, .007); ring(-.20, .20, -.09, .09, .02, -.001, .004, .002)
panel('plate', .17, .32, 420); base(-.002); box(-.081, .081, -.156, .156, -.01, 0, .003); disc(0, 0, .058, -.001, .003, 40); disc(0, 0, .049, .003, .0005, 40); screws([(x, y) for x in (-.068, .068) for y in (-.142, .142)], .006, 0, .0014)
panel('bplate', .24, .66, 480); base(-.002); box(-.115, .115, -.325, .325, -.01, 0, .003); [disc(0, y, .060, -.001, .003, 40) for y in (.16, -.01, -.18)]; ring(-.106, .106, -.316, .316, .004, -.001, .0015, .001); screws([(x, y) for x in (-.098, .098) for y in (-.308, .308)], .007, 0, .0016)
panel('brass', 2.2, .10, 1400); base(-.002); box(-1.2, 1.2, -.044, .044, -.01, 0, .003); screws([(-1.0 + i*.25, 0) for i in range(9)], .006, 0, .0014)
panel('steel', 1.0, .08, 900); base(-.001); box(-.6, .6, -.034, .034, -.01, 0, .002)
panel('light', .30, .60, 360); base(-.0004); box(-.2, .2, -.4, .4, -.01, 0, 0); weld(-.15, .285, .15, .285, 0, .002)
panel('teal', .30, .60, 360); base(-.0004); box(-.2, .2, -.4, .4, -.01, 0, 0); weld(-.15, .285, .15, .285, 0, .002)
panel('yellow', 1.0, .053, 900); base(-.002); box(-.6, .6, -.023, .023, -.01, 0, .002); [box(-.5 + k*.02 + .004, -.5 + k*.02 + .012, -.02, .02, 0, .0012, .0005) for k in range(50)]
panel('maker', .40, .10, 720); base(-.0015); box(-.195, .195, -.045, .045, -.01, 0, .002); screws([(x, 0) for x in (-.186, .186)], .004, 0, .001)
panel('notice', .24, .34, 480); base(-.0015); box(-.116, .116, -.166, .166, -.01, 0, .002); screws([(x, y) for x in (-.106, .106) for y in (-.156, .156)], .004, 0, .001)
panel('post', .06, 1.30, 700); base(-.004); box(-.022, .022, -.66, .66, -.01, 0, .002); [box(x - .004, x + .004, -.66, .66, -.01, .0015, .002) for x in (-.026, .026)]; screws([(0, -.60 + i*.20) for i in range(7)], .006, 0, .0018)
panel('phone', .20, .28, 700); base(-.002); box(-.096, .096, -.136, .136, -.01, 0, .004)     # emergency telephone: plate, cradle, handset
box(-.080, -.012, -.118, .072, -.002, .004, .004); box(-.062, -.030, -.100, .054, .003, .018, .010)
for y in (-.086, .040): disc(-.046, y, .027, .006, .020, 32, .004)
for i in range(3): box(.012, .076, .040 - i*.012, .040 - i*.012 + .005, -.002, .003, .001)
disc(.044, -.022, .020, 0, .004, 32); disc(.044, -.022, .014, .004, .009, 32); [box(.014 + k*.0085, .014 + k*.0085 + .005, -.106, -.070, -.001, .004, .001) for k in range(8)]
screws([(x, y) for x in (-.088, .088) for y in (-.128, .128)], .005, 0, .0014)
bpy.ops.wm.save_as_mainfile(filepath='panels.blend')
