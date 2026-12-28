"""CaveWork, 1024 x 2048: benches, tool board, shelf and its load, stool, bin, reel, trolley. python sheet.py from this folder. Follows ../conceito/trabalho.png."""
import sys; sys.path.insert(0, '..')
from folha import *  # noqa: F401,F403
P = {}


def main():
    p = Panel('top', 1.56, .60, 900, 1); j = (p.Y/.10).astype(int); p.H += p.soft((.0015, .10))*.0005; [p.groove('y', y, .004, .003) for y in np.arange(.1, .6, .1)]; p.H -= np.clip(p.soft((.05, .0010)) - 2.2, 0, 1)*.0012 + np.clip(p.soft((.0010, .04)) - 2.0, 0, 1)*.0014; p.up(0, 1.56, .572, .60, .006, .002); p.save()
    h, w = p.H.shape; j = np.minimum((np.arange(h)/h*6).astype(int), 5); c = wood(h, w, [.325, .245, .17], k=1.2)*np.array([1., .9, 1.08, .95, 1.05, .92])[j][:, None, None]; Y, X = grid(h, w); c = wear(c, .45*np.exp(-(((X - .5)/.33)**2 + ((Y - .72)/.25)**2)), [.44, .345, .245]); c = mix(c, np.clip(soft(26, h, w) - 1.2, 0, 1)*.7, [.13, .09, .065])
    for x, y, r in ((.17, .3, .030), (.62, .22, .026), (.80, .55, .030), (.35, .66, .024)): d = np.hypot((X - x)*1.56, (Y - y)*.6); c = mix(c, (abs(d - r) < .0022)*.6 + (d < .008)*(x > .6)*.9, [.09, .06, .045])
    c = np.where((p.Y > .572)[..., None], field(h, w, [.27, .28, .29], .1, .08, .03), c); P['top'] = rgba(c)
    p = Panel('drawers', .42, .46, 460, 2); p.H += .004*Panel.edge(p.rect(.002, .418, .002, .458), .004)
    for y0, y1 in ((.02, .13), (.15, .26), (.28, .44)): p.up(.02, .40, y0, y1, .012, .004); y = (y0 + y1)/2 - .012; p.up(.13, .29, y, y + .022, .022, .007); p.up(.17, .25, y + .032, y + .046, .014, .001)
    p.save(); p = Panel('beam', 1.2, .08, 800, 3); p.up(0, 1.2, 0, .012, .004, .003); p.up(0, 1.2, .068, .08, .004, .003); screws(p, [(x, .04) for x in np.arange(.05, 1.2, .1)], .005); p.H += p.soft(.03)*.0005; p.save()
    p = Panel('post', .05, 1.0, 60, 4); p.H += .002; [p.cut(.017, .033, y, y + .026, .004, .003) for y in np.arange(.02, .98, .05)]; p.save()
    p = Panel('ammo', .44, .24, 460, 5); p.H += .006*Panel.edge(p.rect(.003, .437, .003, .237), .006); p.groove('y', .055, .006, .005); p.up(.18, .26, .035, .12, .015, .004); p.up(.05, .39, .13, .20, .009, .008); p.save()
    im, d = plate(230, 125, (64, 72, 46)); c = np.asarray(im.convert('RGB'))/255.; d.rectangle([v*S for v in (32, 74, 120, 80)], fill=(150, 136, 72, 255)); d.rectangle([v*S for v in (32, 86, 96, 92)], fill=(150, 136, 72, 255)); d.rectangle([v*S for v in (168, 72, 190, 94)], outline=(150, 136, 72, 255), width=2*S); P['ammo'] = im
    p = Panel('box', .44, .34, 420, 6); p.H += p.soft((.002, .06))*.0004 + p.soft((.06, .05))*.0022; p.up(.19, .25, 0, .34, .0025, .001); p.H -= .003*(abs(p.X - .22) < .0012)*(p.Y < .05); p.save(); h, w = p.H.shape; Y, X = grid(h, w); c = field(h, w, [.35, .28, .205], .07, .04, .025)*(1 + .03*np.sin(X*w/2.2))[..., None]; c = mix(c, (abs(X - .5) < .068)*.75, [.45, .38, .27]); im = rgba(mix(c, np.clip((Y - .8)/.2, 0, 1)*.35, [.20, .15, .10])); d = ImageDraw.Draw(im); d.rectangle((290, 200, 385, 262), fill=(168, 160, 138, 255)); [d.line((298, 212 + i*11, 298 + q, 212 + i*11), fill=(40, 38, 36, 255), width=3) for i, q in enumerate((70, 52, 76, 40))]; [d.polygon([(40 + i*34, 270), (52 + i*34, 250), (64 + i*34, 270)], fill=(48, 40, 32, 255)) for i in range(3)]; P['box'] = im
    p = Panel('jerry', .34, .46, 380, 7); p.H += .012*Panel.edge(p.rect(.003, .337, .003, .457), .03); x, y = p.X - .17, p.Y - .24; q = np.minimum(abs(x*.80 - y*.60), abs(x*.80 + y*.60)); k = (abs(x) < .125) & (abs(y) < .175); p.H += np.where(k, -.006*Panel.edge(np.minimum(.125 - abs(x), .175 - abs(y)), .01) + .009*np.clip(1 - (q/.014)**2, 0, 1), 0); p.save()
    p = Panel('tarp', .70, .20, 620, 8); threads(p, 1.4); r = (p.Y % .04)/.02 - 1; p.H += .012*np.sqrt(np.clip(1 - r*r, 0, 1)) + p.soft((.06, .01))*.003; p.save(); h, w = p.H.shape; c = cloth(h, w, [.20, .235, .155], 1.2); k = np.minimum((np.arange(h)/h*5).astype(int), 4); P['tarp'] = rgba(c*np.array([[1.1, 1, .85], [.75, .85, 1.15], [1, 1, 1], [1.35, 1.1, .85], [.85, .9, .95]])[k][:, None, :])
    p = Panel('bag', .60, .30, 560, 9); threads(p, 1.8, .005); p.H += p.soft((.05, .06))*.0045 + .003*np.sin(p.X*46 + 2*p.soft(.07)); p.up(0, .6, .02, .034, .004, .002); [p.up(x - .018, x + .018, 0, .30, .006, .003) for x in (.16, .44)]; p.save(); h, w = p.H.shape; Y, X = grid(h, w); c = cloth(h, w, [.085, .09, .10], 1.4); c = mix(c, ((abs(X - .267) < .03) | (abs(X - .733) < .03))*.6, [.15, .15, .15]); P['bag'] = rgba(mix(c, (abs(Y - .09) < .012)*.8, [.24, .23, .21]))
    # tool board: outlines painted, tools raised in the relief and coloured
    W, H, k = 1040, 640, 800; im = rgba(field(H, W, [.33, .26, .185], .06, .05, .05)); y, x = np.mgrid[0:H, 0:W]; c = np.asarray(im.convert('RGB'))/255.; hole = np.hypot(x % 26 - 13, y % 26 - 13) < 3; im = rgba(mix(c, hole*.9, [.05, .04, .03])); hm = Image.new('L', (W, H)); d, e = ImageDraw.Draw(im), ImageDraw.Draw(hm); shapes = []
    steel, red, wd, blk = (112, 116, 120), (132, 34, 24), (124, 84, 48), (34, 35, 38)
    def poly(pts, col, z=200): shapes.append((pts, col, z))
    bar = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for x0, big in ((70, 1), (170, 0)): L = 300 if big else 240; poly(bar(x0 - 9, 90, x0 + 9, 90 + L), wd); poly([(x0 - 44, 62), (x0 + 30, 56), (x0 + 40, 66), (x0 + 40, 92), (x0 + 30, 102), (x0 - 20, 98), (x0 - 48, 86)], steel if big else blk, 255)
    for i in range(6): x0 = 262 + i*48; L = 210 - i*22; a = 17 - i*1.6; poly(bar(x0 - a*.45, 80, x0 + a*.45, 60 + L), steel); poly([(x0 + a*np.cos(t), 74 + a*1.2*np.sin(t)) for t in np.linspace(-1.2, 4.34, 14)], steel, 230); poly([(x0 + a*np.cos(t), 60 + L + a*1.1*np.sin(t)) for t in np.linspace(0, 6.28, 14)], steel, 230)
    for i, col in enumerate((red, blk, (150, 118, 30))):                                       # pliers
        x0 = 300 + i*86; poly([(x0 - 9, 330), (x0 + 9, 330), (x0 + 15, 382), (x0 - 15, 382)], steel, 240)
        for s in (-1, 1): poly([(x0 + s*2, 380), (x0 + s*16, 376), (x0 + s*32, 440), (x0 + s*24, 520), (x0 + s*13, 520), (x0 + s*18, 440)], col, 220)
    poly([(610, 66), (960, 96), (960, 118), (604, 150)], steel, 160); poly([(604, 60), (560, 74), (548, 140), (604, 158), (622, 110)], wd, 230)                         # hand saw, pointing right
    for i, col in enumerate((red, (150, 118, 30), blk, red, (40, 70, 96))): x0 = 620 + i*52; poly(bar(x0 - 11, 230, x0 + 11, 310), col, 240); poly(bar(x0 - 4, 310, x0 + 4, 400 + (i % 3)*24), steel)
    poly(bar(900, 200, 918, 540), red, 230); poly([(886, 180), (956, 176), (956, 200), (930, 206), (930, 226), (956, 230), (952, 252), (886, 250)], steel, 255)                 # pipe wrench
    out = [(70, 420), (108, 420), (108, 452), (200, 452), (214, 470), (200, 488), (108, 488), (108, 520), (70, 520), (52, 470)]                                             # empty place: only the outline
    d.line(out + out[:2], fill=(196, 188, 164, 255), width=5)
    for pts, col, z in shapes: d.line(list(pts) + [pts[0]], fill=(182, 174, 150, 255), width=12)
    sh = Image.new('RGBA', (W, H)); s = ImageDraw.Draw(sh); [s.polygon([(a + 7, b + 9) for a, b in pts], fill=(0, 0, 0, 130)) for pts, _, _ in shapes]; im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3))); d = ImageDraw.Draw(im)
    for pts, col, z in shapes: d.polygon(list(pts), fill=(*col, 255)); e.polygon(list(pts), fill=z)
    P['board'] = im; p = Panel('board', 1.3, .8, 1040, 10); m = np.asarray(hm)/255.; p.H += .004 + .012*np.sqrt(np.clip(gaussian_filter(m, 2.6), 0, 1)) - .003*hole*(m < .1); p.save()
    for n, w_, h_, s in (('steel', 1.2, .10, 11), ('green', 1.2, .10, 12), ('dark', 1.2, .10, 13)): p = Panel(n, w_, h_, 760, s); p.H += p.soft(.004)*.00025 + p.soft(.03)*.0004; p.save()
    p = Panel('deck', 1.2, .30, 760, 14); [p.groove('y', y, .005, .004) for y in (.1, .2)]; p.H += p.soft((.0015, .1))*.0004; p.save(); P['deck'] = rgba(wood(190, 760, [.30, .235, .17], k=1.2))
    p = Panel('wire', .30, .30, 300, 15); u, v = (p.X + p.Y) % .025, (p.X - p.Y) % .025; q = np.minimum(np.minimum(u, .025 - u), np.minimum(v, .025 - v)); p.H += .008*(q < .0035); p.save(); P['wire'] = rgba(np.where((q < .0035)[..., None], [.30, .31, .32], [.045, .045, .05]))
    p = Panel('cable', .60, .16, 500, 16); r = (p.Y % .016)/.008 - 1; p.H += .008*np.sqrt(np.clip(1 - r*r, 0, 1)); p.save(); p = Panel('disc', .40, .40, 340, 17); r = np.hypot(p.X - .2, p.Y - .2); a = np.arctan2(p.Y - .2, p.X - .2); p.H += .008*np.clip(1 - ((r - .185)/.012)**2, 0, 1) + .005*(r < .05) - .006*((r > .08) & (r < .15) & (np.cos(a*4) > .55)); p.save()
    p = Panel('stool', .38, .38, 330, 18); p.H += p.soft((.0016, .1))*.0003 - .010*np.exp(-(((p.X - .19)/.12)**2 + ((p.Y - .19)/.10)**2)); p.save(); Y, X = grid(330, 330); P['stool'] = rgba(wear(wood(330, 330, [.33, .24, .16]), .5*np.exp(-(((X - .5)/.3)**2 + ((Y - .5)/.3)**2)), [.44, .34, .235])); p = Panel('paper', .2, .2, 160, 19); p.H += abs(p.soft(.012))*.006; p.save()
    of = lambda n, s, base=MATTE, **k: base | dict(paint=P[n], colour=list(np.asarray(P[n].convert('RGB')).mean((0, 1))/255), seed=s) | k; flat = lambda c, **k: dict(flat=True, paint=one(c), **k)
    pack(HERE, 'CaveWork', (1024, 2048), {
        'top': ((980, 377), of('top', 1, WOOD, rough=.6, shade=.6)), 'board': ((800, 492), of('board', 10, rough=.6, shade=.9, grime=.25)), 'drawers': ((250, 274), METAL | dict(colour=[.135, .195, .150], seed=2, chip=.25)), 'beam': ((760, 50), METAL | dict(tile='x', colour=[.135, .195, .150], seed=3, chip=.3)), 'green': ((640, 52), METAL | dict(tile='x', colour=[.135, .195, .150], seed=12, chip=.3)),
        'steel': ((640, 52), METAL | dict(tile='x', colour=[.36, .37, .38], seed=11, metal=.35, chip=.05)), 'dark': ((640, 52), METAL | dict(tile='x', colour=[.165, .195, .225], seed=13, chip=.18)), 'post': ((40, 640), METAL | dict(tile='', colour=[.15, .20, .255], seed=4, chip=.16)), 'deck': ((640, 160), of('deck', 14, WOOD, tile='x', rough=.8)),
        'ammo': ((250, 136), METAL | dict(paint=P['ammo'], colour=[.25, .28, .18], seed=5, chip=.22)), 'box': ((260, 200), of('box', 6, rough=.9, grime=.4)), 'jerry': ((210, 284), METAL | dict(colour=[.215, .235, .15], seed=7, chip=.2)), 'tarp': ((330, 94), of('tarp', 8, shade=1)), 'bag': ((330, 165), of('bag', 9, rough=.8, shade=.8)),
        'wire': ((150, 150), of('wire', 15, rough=.5, shade=1)), 'cable': ((260, 70), MATTE | dict(colour=[.055, .055, .06], seed=16, rough=.5, shade=1)), 'disc': ((190, 190), METAL | dict(colour=[.42, .155, .06], seed=17, chip=.25)), 'stool': ((180, 180), of('stool', 18, WOOD, rough=.45)), 'paper': ((80, 80), MATTE | dict(colour=[.55, .53, .47], seed=19, shade=1)),
        'red': ((40, 40), flat((.36, .07, .05), rough=.45)), 'black': ((40, 40), flat((.06, .06, .065), rough=.5)), 'chrome': ((40, 40), flat((.45, .46, .47), rough=.3, metal=.4)), 'pencil': ((40, 40), flat((.55, .36, .10), rough=.6)), 'dkcloth': ((40, 40), flat((.05, .05, .045), rough=.95))})


if __name__ == '__main__': main()
