"""CaveHome, 2048 x 2048: bed, sofa, wardrobe, rug, small things. python sheet.py from this folder. Follows ../conceito/cama.png and sofa.png."""
import sys; sys.path.insert(0, '..')
from folha import *  # noqa: F401,F403
P = {}; OLIVE, RED, CREAM, TAN = [.245, .255, .165], [.245, .082, .075], [.66, .60, .48], [.270, .165, .105]; DARKWOOD, PINE = [.195, .125, .088], [.40, .325, .24]


def cloths():
    p = Panel('rug', 4.3, 2.7, 1720, 1); p.H += .0016*np.sin(p.Y/.012*2*np.pi) + .0008*p.soft((.003, .015)) + p.soft((.25, .3))*.0015; p.save(); h, w = 1080, 1720
    y, x = np.mgrid[0:h, 0:w]/400.; e = np.minimum(np.minimum(x, 4.3 - x), np.minimum(y, 2.7 - y)); u, v = abs(x - 2.15), abs(y - 1.35); c = field(h, w, RED, .10, .05, .05)
    t = np.cos(u*21)*np.cos(v*21) + .55*np.cos(u*42 + 1.1)*np.cos(v*42 + .6) + .35*np.cos((u + v)*30); c = mix(c, (t > 1.05)*.85, [.40, .30, .20]); c = mix(c, (t < -.95)*.8, [.10, .105, .15]); c = mix(c, (abs(t - .62) < .06)*.6, [.17, .05, .05])
    m = np.hypot(u/1.35, v/.82); star = m + .06*np.cos(np.arctan2(v, u)*8); c = mix(c, (star < .50)*.75, [.13, .055, .065]); c = mix(c, ((star > .47) & (star < .505))*.9, [.50, .38, .23]); c = mix(c, (star < .50)*(np.cos(u*34)*np.cos(v*34) > .55)*.8, [.47, .30, .17]); c = mix(c, (star < .13)*.9, [.42, .14, .09])
    run = np.where(e == np.minimum(x, 4.3 - x), y, x); band = (e > .10) & (e < .40); q = np.cos(run*17)*np.cos((e - .25)*21) + .5*np.cos(run*34 + 1)*np.cos((e - .25)*42); c = np.where(band[..., None], field(h, w, [.155, .115, .115], .1, .06, .05), c); c = mix(c, band*(q > .62)*.95, [.40, .305, .205]); c = mix(c, band*(q < -.72)*.9, [.28, .09, .08])
    for a, b, k in ((.085, .10, [.50, .38, .23]), (.40, .415, [.50, .38, .23]), (.44, .455, [.12, .12, .16]), (0, .03, [.17, .05, .05])): c = mix(c, ((e >= a) & (e < b))*.9, k)
    worn = np.clip(.5*soft(90, h, w) + .25*soft(14, h, w) + .75*np.exp(-((x - 2.2)**2/.9 + (y - .75)**2/.25)) - .55, 0, .6); c = mix(c, worn, [.33, .22, .18]); P['rug'] = rgba(c*(1 + .10*np.sin(y/.012*np.pi))[..., None])
    p = Panel('fringe', 1.2, .08, 640, 2); p.H += .004*abs(np.sin(p.X/.013*np.pi + 1.5*p.soft((.04, .01)))); p.save(); c = field(64, 640, [.52, .43, .31], .05, .05, .06); X = np.arange(640)/640*92; P['fringe'] = rgba(c*(.45 + .55*abs(np.sin(X*np.pi)))[None, :, None])
    p = Panel('blanket', 1.5, 1.1, 1000, 3); threads(p, 2.2, .006); p.H += .0050*np.sin((p.X*.8 + p.Y*.7)*2*np.pi*3.2 + 1.9*p.soft((.13, .2))) + p.soft((.07, .10))*.0036 + p.soft((.02, .05))*.0009; p.save(); Y, X = grid(733, 1000); c = cloth(733, 1000, OLIVE, 1.5); c = mix(c, (abs(X - .06) < .008)*.8 + (abs(X - .085) < .004)*.7, [.45, .42, .30]); P['blanket'] = rgba(wear(c, rim(Y, X, .02)*.35, [.36, .36, .25]))
    p = Panel('mattress', 2.0, .84, 1100, 4); threads(p); [p.H.__isub__(.011*np.exp(-(np.hypot(p.X - .2 - i*.4, p.Y - .16 - j*.26)/.030)**2)) for i in range(5) for j in range(3)]; p.H += p.soft((.12, .16))*.005; p.save(); Y, X = grid(462, 1100)
    def ticking(h, w, m): x = np.arange(w)/w*m; a = (x % .055); return ((a < .016)*1. + ((a > .024) & (a < .028)) + ((a > .038) & (a < .042)))[None]*np.ones((h, 1))
    c = cloth(462, 1100, CREAM, .8); s = np.arange(462)/462*.84; q = (s % .06); t = ((q < .017)*1. + ((q > .027) & (q < .031)) + ((q > .044) & (q < .048)))[:, None]*np.ones((1, 1100)); c = mix(c, t*.62, [.23, .28, .34]); c = mix(c, np.clip(soft(40, 462, 1100) - 1.0, 0, 1)*.35, [.42, .33, .20]); P['mattress'] = rgba(wear(c, rim(Y, X, .03)*.4, [.36, .32, .25]))
    p = Panel('ticking', 2.0, .16, 1100, 5); threads(p); seam(p, 'y', .012); seam(p, 'y', .148); p.H += p.soft((.04, .05))*.0025; p.save(); P['ticking'] = rgba(mix(cloth(88, 1100, CREAM, .8), ticking(88, 1100, 2.)*.62, [.23, .28, .34]))
    p = Panel('pillow', .72, .46, 520, 6); d = p.rect(0, .72, 0, .46); a = np.arctan2(p.Y - .23, p.X - .36); threads(p, .6); p.H += .0065*np.exp(-d/.05)*np.sin(a*14 + 1.6*p.soft(.06)) + p.soft((.06, .05))*.0038 - .012*np.exp(-(((p.X - .33)/.16)**2 + ((p.Y - .22)/.10)**2)); p.save(); Y, X = grid(332, 520); P['pillow'] = rgba(wear(cloth(332, 520, [.62, .57, .46], .6), .28*np.exp(-(((X - .46)/.25)**2 + ((Y - .5)/.25)**2)) + rim(Y, X, .03)*.2, [.46, .39, .27]))
    p = Panel('jacket', .52, .80, 460, 7); threads(p, 1.6, .005); p.H += .0085*np.sin(p.X*2*np.pi*9 + 1.5*p.soft((.16, .05)))*(.5 + .5*p.Y/.8) + p.soft((.03, .02))*.0022; p.groove('x', .26, .010, .006); p.up(.05, .19, .52, .66, .009, .004); p.up(.33, .47, .52, .66, .009, .004); p.H += .003*(p.Y > .74); p.save(); Y, X = grid(708, 460); c = cloth(708, 460, [.215, .205, .165], 1.4); c = mix(c, (abs(X - .5) < .008)*.8, [.46, .38, .22]); P['jacket'] = rgba(wear(c, rim(Y, X, .03)*.5 + .25*(Y > .92), [.33, .31, .25]))
    p = Panel('canvas', .60, .32, 560, 8); threads(p, 1.6); p.H += p.soft((.05, .06))*.0045 + .003*np.sin(p.X*50 + 2*p.soft(.07))*np.exp(-abs(p.Y - .06)/.05); [p.up(x - .018, x + .018, 0, .32, .006, .003) for x in (.15, .45)]; p.save(); c = cloth(299, 560, [.355, .31, .195], 1.3); Y, X = grid(299, 560); c = mix(c, ((abs(X - .25) < .03) | (abs(X - .75) < .03))*.8, [.19, .125, .08]); P['canvas'] = rgba(c)


def leather():
    for n, w, h, s in (('seat', .66, .62, 11), ('back', .66, .50, 12), ('arm', 1.6, .34, 13), ('front', 1.6, .26, 14)):
        px = round(w*800); p = Panel(n, w, h, px, s); hide(p); H = p.H.shape[0]
        if n in ('seat', 'back'): d = p.rect(0, w, 0, h); a = np.arctan2(p.Y - h/2, p.X - w/2); p.H += .0045*np.exp(-d/.05)*np.sin(a*16 + 1.6*p.soft(.05)) - .010*np.exp(-(((p.X - w/2)/.20)**2 + ((p.Y - h*.5)/.16)**2)) + .0011*np.sin((p.X*.4 + p.Y)*70 + 3*p.soft(.08))*np.exp(-(((p.X - w/2)/.22)**2 + ((p.Y - h*.45)/.14)**2)); d_ = abs(d - .012); p.H += .004*np.sqrt(np.clip(1 - (d_/.006)**2, 0, 1))
        else: seam(p, 'y', .02); seam(p, 'y', h - .02); p.H += p.soft((.06, .10))*.0020
        if n == 'front': [p.disc(x, .045, .006, .003) for x in np.arange(.02, 1.6, .035)]
        if n == 'arm': p.up(.10, .27, .05, .17, .0016, .002)
        p.save(); Y, X = grid(H, px); c = field(H, px, TAN, .10, .06, .02); c = mix(c, np.clip(soft((22, 2), H, px) - 1.1, 0, 1)*.4 + np.clip(soft((2, 22), H, px) - 1.2, 0, 1)*.4, [.12, .07, .045])
        if n in ('seat', 'back'): c = wear(c, .55*np.exp(-(((X - .5)/.27)**2 + ((Y - .5)/.27)**2)) + rim(Y, X, .02)*.5, [.43, .295, .20])
        else: c = wear(c, .35*np.exp(-Y/.12) + .2*np.exp(-(1 - Y)/.05), [.42, .285, .19])
        if n == 'arm': c = mix(c, ((X*w > .10) & (X*w < .27) & (Y*h > .05) & (Y*h < .17))*.9, [.43, .36, .27])
        P[n] = rgba(c)
    p = Panel('boot', .34, .30, 340, 15); hide(p, 1.3); [p.up(.10, .24, y, y + .007, .004, .002) for y in np.arange(.03, .20, .026)]; p.groove('x', .17, .012, .006); p.save(); c = field(300, 340, [.20, .135, .085], .1, .08, .03); Y, X = grid(300, 340); P['boot'] = rgba(wear(c, .7*np.clip((Y - .55)/.4, 0, 1) + .25*np.exp(-(1 - X)/.2), [.36, .295, .205]))
    p = Panel('case', .62, .42, 520, 16); hide(p, .6); p.H += .008*Panel.edge(p.rect(.003, .617, .003, .417), .012); [p.up(x - .02, x + .02, 0, .42, .0125, .004) for x in (.14, .48)]; [p.up(x - .025, x + .025, .13, .19, .017, .003) for x in (.14, .48)]; [p.up(*q, .014, .004) for q in ((0, .07, 0, .07), (.55, .62, 0, .07), (0, .07, .35, .42), (.55, .62, .35, .42))]; p.save()
    Y, X = grid(352, 520); x, y = X*.62, Y*.42; c = field(352, 520, [.33, .25, .165], .08, .05, .03); strap = (abs(x - .14) < .02) | (abs(x - .48) < .02) | ((np.minimum(x, .62 - x) < .07) & (np.minimum(y, .42 - y) < .07)); c = mix(c, strap*.85, [.19, .11, .065]); c = mix(c, ((abs(x - .14) < .025) | (abs(x - .48) < .025))*(abs(y - .16) < .03)*.95, [.50, .41, .23]); P['case'] = rgba(wear(c, rim(Y, X, .02)*.6, [.55, .44, .30]))


def woods():
    for n, w, h, s in (('wdoor', .60, 1.90, 21), ('wside', .56, 1.90, 22)):
        p = Panel(n, w, h, round(w*700), s); p.H += .012; a = .075
        for y0, y1 in (((.075, .62), (.70, 1.20), (1.28, 1.80)) if n == 'wdoor' else ((.09, .90), (.99, 1.80))): p.cut(a, w - a, y0, y1, .011, .006); p.up(a + .035, w - a - .035, y0 + .035, y1 - .035, .008, .018)
        p.groove('x', a, .002, .0012); p.groove('x', w - a, .002, .0012); grain(p); p.H -= np.clip(p.soft((.07, .0009)) - 2.6, 0, 1)*.0012; p.save(); H, W_ = p.H.shape; Y, X = grid(H, W_); c = wood(H, W_, DARKWOOD, True); P[n] = rgba(wear(c, rim(Y, X, .012)*.55 + (.45*np.exp(-((X - (.90))/.08)**2 - ((Y - .53)/.08)**2) if n == 'wdoor' else 0), [.34, .235, .16]))
    p = Panel('plank', 2.4, .20, 1600, 23); p.H += p.soft((.0015, .11))*.0004; [p.H.__isub__(.003*np.clip(1 - (p.rect(0, 2.4, y0, y0 + .10)/.002)**2, 0, 1)*(p.rect(0, 2.4, y0, y0 + .10) > -.002)) for y0 in (0, .10)]; p.H -= np.clip(p.soft((.0012, .06)) - 2.2, 0, 1)*.0018; [p.disc(x, y, .005, -.002) for x in np.arange(.06, 2.4, .39) for y in (.03, .07, .13, .17)]; p.save(); P['plank'] = rgba(mix(wood(133, 1600, PINE, k=1.3), np.clip(soft((6, 30), 133, 1600) - 1.2, 0, 1)*.5, [.20, .145, .10]))
    p = Panel('dark', 2.4, .16, 1600, 24); grain(p, .0002, False); p.H += p.soft((.02, .3))*.0004; p.save(); P['dark'] = rgba(wood(107, 1600, DARKWOOD, k=.9))
    p = Panel('crate', 1.0, .85, 820, 25)                                                       # frame with steel edges, three boards behind, rope hole
    p.H += .004; [p.H.__isub__(.005*np.clip(1 - ((p.Y - y)/.003)**2, 0, 1)) for y in (.29, .56)]; grain(p, .0004, False); p.up(0, 1, 0, .11, .020, .003); p.up(0, 1, .74, .85, .020, .003); p.up(0, .11, 0, .85, .022, .003); p.up(.89, 1, 0, .85, .022, .003)
    for q in ((0, 1, 0, .028), (0, 1, .822, .85), (0, .028, 0, .85), (.972, 1, 0, .85)): p.up(*q, .025, .002)
    screws(p, [(x, y) for x in (.014, .986) for y in np.arange(.06, .85, .12)] + [(x, y) for y in (.014, .836) for x in np.arange(.10, 1, .16)] + [(x, y) for x in (.055, .945) for y in (.055, .15, .70, .795)]); p.save(); h, w = p.H.shape; y, x = p.Y, p.X; c = wood(h, w, PINE); t = np.where(y < .29, .92, np.where(y < .56, 1.06, .97)); c *= t[..., None]; fr = (np.minimum(x, 1 - x) < .11) | (np.minimum(y, .85 - y) < .11); c = np.where(fr[..., None], wood(h, w, [.36, .275, .19]), c); st = np.minimum(np.minimum(x, 1 - x), np.minimum(y, .85 - y)) < .028; c = np.where(st[..., None], field(h, w, [.25, .26, .275], .08, .08, .03), c)
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); d.rectangle((560, 470, 690, 590), outline=255, width=7); d.line((625, 575, 625, 495), fill=255, width=9); d.polygon([(600, 515), (650, 515), (625, 484)], fill=255); d.rectangle((120, 520, 300, 536), fill=255); d.rectangle((120, 552, 250, 568), fill=255); k = np.asarray(im)/255.*np.clip(.75 + .35*soft(2.5, h, w), 0, 1); c = mix(c, k*.75, [.09, .08, .075]); c = mix(c, np.clip(soft(20, h, w) - 1.3, 0, 1)*.4 + .35*np.clip((y - .72)/.13, 0, 1), [.17, .13, .095]); P['crate'] = rgba(c)


def steels():
    p = Panel('locker', .38, 1.80, 330, 31); p.H += .006*Panel.edge(p.rect(.012, .368, .012, 1.788), .004)
    for y0 in (.16, 1.42):
        for i in range(6): y = y0 + i*.034; d = p.rect(.09, .29, y, y + .018); p.H = np.where(d > 0, p.H + .009*np.clip((y + .018 - p.Y)/.018, 0, 1) - .002, p.H)
    p.up(.13, .25, .46, .52, .009, .002); p.up(.315, .345, .82, 1.0, .013, .004); p.H += p.soft((.10, .09))*.0018 - .012*np.exp(-((p.X - .12)**2 + (p.Y - 1.18)**2)/.004); p.save()
    p = Panel('lside', .50, 1.80, 300, 32); p.H += .003*Panel.edge(p.rect(.01, .49, .01, 1.79), .004) + p.soft((.12, .1))*.002; screws(p, [(x, y) for x in (.03, .47) for y in (.05, .6, 1.2, 1.75)]); p.save()
    p = Panel('safe', .48, .46, 460, 33); p.H += .010*Panel.edge(p.rect(.004, .476, .004, .456), .006); p.cut(.045, .435, .045, .415, .006, .003); p.up(.053, .427, .053, .407, .014, .005); [p.up(.028, .062, y, y + .07, .022, .008) for y in (.08, .31)]; p.disc(.27, .20, .045, .006, .004); p.disc(.27, .20, .032, .008, .003); p.disc(.27, .32, .028, .005, .003); p.save()
    p = Panel('fridge', .62, 1.55, 420, 34); p.H += .02*Panel.edge(p.rect(.004, .616, .004, 1.546), .05); p.H -= .014*np.clip(1 - ((p.Y - .42)/.006)**2, 0, 1); p.up(.06, .13, .47, .72, .034, .012); p.up(.06, .13, .26, .37, .034, .012); p.H += p.soft((.12, .12))*.001; p.save()
    p = Panel('green', 2.4, .10, 1600, 35); p.H += p.soft(.004)*.00025 + p.soft(.03)*.0004; p.save(); p = Panel('zinc', 1.2, .30, 800, 36); p.H += p.soft((.03, .03))*.0011; seam(p, 'y', .06, .008); seam(p, 'y', .22, .006); p.groove('x', .6, .006, .003); p.save()
    p = Panel('mat', .90, .55, 720, 37); a = .036; q = np.maximum(abs((p.X % a) - a/2), abs((p.Y % a) - a/2)); p.H += .010*(q > .0125) + .012*(p.rect(0, .9, 0, .55) < .025); p.save()
    p = Panel('hose', 1.2, .16, 800, 38); r = (p.Y % .032)/.016 - 1; p.H += .016*np.sqrt(np.clip(1 - r*r, 0, 1)) + .0002*p.soft(.002); p.save(); c = field(107, 800, [.29, .275, .175], .05, .05, .02); P['hose'] = rgba(mix(c, (abs(np.arange(107)/107*.16 % .032 - .016) < .0016)[:, None]*np.ones((1, 800))*.7, [.46, .40, .20]))
    p = Panel('rad', .60, .62, 420, 39); q = abs((p.X % .06) - .03); p.H += .022*np.sqrt(np.clip(1 - (q/.026)**2, 0, 1)); p.H = np.where((p.Y < .06) | (p.Y > .55), np.maximum(p.H, .018), p.H) + p.soft(.004)*.0002; p.save()
    p = Panel('radio', .34, .22, 460, 40); p.H += .010*Panel.edge(p.rect(.002, .338, .002, .218), .012); p.cut(.02, .20, .055, .20, .004, .002); k = (p.X > .022) & (p.X < .198) & (p.Y > .057) & (p.Y < .198); p.H = np.where(k, .006 + .003*(np.sin(p.Y/.008*2*np.pi) > 0), p.H); p.cut(.02, .32, .018, .046, .003, .002); [p.disc(x, y, r, .010, .003) for x, y, r in ((.265, .10, .030), (.245, .175, .012), (.29, .175, .012))]; p.save(); c = field(298, 460, [.23, .135, .085], .06, .05, .03); x, y = np.meshgrid(np.arange(460)/460*.34, np.arange(298)/298*.22)
    c = np.where(((x > .02) & (x < .20) & (y > .055) & (y < .20))[..., None], np.array([.36, .325, .23])*(1 - .45*(np.sin(y/.008*2*np.pi) < 0))[..., None], c); c = np.where(((x > .02) & (x < .32) & (y > .018) & (y < .046))[..., None], np.array([.58, .50, .32])*(1 - .5*((x % .02) < .0022))[..., None], c); c = mix(c, (abs(x - .21) < .0016)*(y > .018)*(y < .046)*1., [.7, .1, .06]); P['radio'] = rgba(mix(c, (np.hypot(x - .265, y - .10) < .030)*.9, [.50, .45, .33]))


def pictures():
    h, w = 540, 800; y, x = np.mgrid[0:h, 0:w]/np.array([h, w])[:, None, None]; e = soft((60, 60), h, w)*.055 + soft(14, h, w)*.012; land = y - .58 - .20*np.sin(x*5.2 + 2.6) + e + .5*np.exp(-((x - .12)/.13)**2); land = -land; c = np.where((land > 0)[..., None], np.array([.50, .47, .32]), np.array([.21, .335, .345])*(1 + .5*np.exp(land/.06))[..., None]); c = mix(c, (abs(land) < .004)*1., [.17, .15, .11])
    hill = soft((38, 45), h, w); c = mix(c, (land > .012)*(abs((hill*2.6) % 1 - .5) < .045)*.45, [.33, .26, .16]); c = mix(c, (land > 0)*np.clip(hill*.4, 0, .4), [.31, .355, .21]); a = x*.92 + y*.39; b = -x*.39 + y*.92; town = np.hypot((x - .47)/.20, (y - .37)/.24) + e*3 < 1; blocks = ((a*30) % 1 > .16) & ((b*21) % 1 > .2); c = mix(c, town*(land > .015)*blocks*.8, [.46, .30, .255]); c = mix(c, town*(land > .015)*(~blocks)*.8, [.62, .56, .42])
    im = rgba(c); d = ImageDraw.Draw(im)
    for r, k in ((((60, 60), (210, 150), (330, 190), (470, 210), (640, 130), (790, 90)), 5), (((380, 0), (372, 110), (330, 190), (300, 262)), 4)): d.line(r, fill=(150, 62, 40, 255), width=k, joint='curve')
    for i in range(1, 8): d.line((i*100, 0, i*100, h), fill=(70, 74, 66, 70), width=1)
    for i in range(1, 6): d.line((0, i*96, w, i*96), fill=(70, 74, 66, 70), width=1)
    d.rectangle((30, 420, 210, 515), fill=(176, 160, 118, 255), outline=(50, 44, 34, 255), width=2); [d.line((44, 440 + i*14, 44 + q, 440 + i*14), fill=(60, 54, 44, 255), width=3) for i, q in enumerate((120, 146, 90, 134, 70))]; d.ellipse((690, 415, 760, 485), outline=(60, 54, 44, 255), width=3); d.polygon([(725, 405), (734, 450), (725, 495), (716, 450)], fill=(60, 54, 44, 255)); d.rectangle((8, 8, w - 9, h - 9), outline=(50, 44, 34, 255), width=3)
    c = np.asarray(im.convert('RGB'))/255.; c = mix(c, .30 + .10*soft(60, h, w), [.42, .35, .23]); [c.__imul__((1 - .22*np.exp(-(abs(x - q)/.004)))[..., None]) for q in (.25, .5, .75)]; c *= (1 - .22*np.exp(-(abs(y - .5)/.005)))[..., None]; P['map'] = rgba(mix(c, rim(y, x, .03)*.45, [.27, .21, .13])*1.42)
    p = Panel('map', 1.5, 1.0, 800, 51); p.H += p.soft((.16, .07))*.004 + p.soft(.002)*.0001; [p.groove('x', q, .012, .0035) for q in (.375, .75, 1.125)]; p.groove('y', .5, .012, .0035); p.save()
    p = Panel('cork', 1.10, .70, 800, 52); p.H += p.soft(.0016)*.0005; n = 509; im = Image.new('RGB', (800, n)); c = field(n, 800, [.36, .265, .175], .05, .06, .10); im = rgba(mix(c, np.clip(soft(1.8, n, 800) - 1.2, 0, 1)*.5, [.20, .12, .07])); d = ImageDraw.Draw(im); q = np.random.default_rng(6); pins = []
    for i, (cx, cy, a, k) in enumerate(((95, 130, -7, 0), (215, 95, 4, 1), (330, 120, 6, 0), (180, 265, -4, 0), (640, 120, 3, 2), (470, 235, -5, 3), (320, 340, 5, 0), (560, 380, -3, 1), (690, 290, 6, 1), (95, 400, 5, 3), (440, 400, -6, 0))):
        s = ((92, 108), (74, 70), (150, 104), (96, 120))[k]; t = Image.new('RGBA', s, (206, 200, 180, 255) if k != 1 else (178, 164, 92, 255)); e = ImageDraw.Draw(t)
        if k in (0, 2):
            v = np.mgrid[0:s[1], 0:s[0]]; g = np.clip(.42 - .25*v[0]/s[1] + .10*np.sin(v[1]/11. + i) + .10*(v[0] > s[1]*(.45 + .1*np.sin(v[1]/14. + i*2))), .05, .8); ph = Image.fromarray((np.dstack([g, g*.98, g*.9])*255).astype('u1')); b = (7, 7, s[0] - 7, s[1] - (20 if k == 0 else 7)); t.paste(ph.crop(b), b[:2]); [e.rectangle((b[0] + 8 + j*17, b[1] + 26 + int(q.integers(0, 16)), b[0] + 20 + j*17, b[3] - 5), fill=(int(q.integers(22, 66)),)*3 + (255,)) for j in range((s[0] - 24)//17)]
        else: [e.line((9, 14 + j*11, int(q.integers(s[0]//2, s[0] - 8)), 14 + j*11), fill=(64, 62, 58, 255), width=3) for j in range((s[1] - 18)//11)]
        r = t.rotate(a, expand=True, resample=Image.BICUBIC); at = (cx - r.width//2, cy - r.height//2); sh = Image.new('RGBA', r.size, (0, 0, 0, 0)); sh.putalpha(r.getchannel('A').point(lambda v: v//2)); im.alpha_composite(sh, (at[0] + 4, at[1] + 5)); im.alpha_composite(r, at); m = Image.new('L', (800, n)); m.paste(r.getchannel('A'), at); p.H += .0016*(np.asarray(m.resize((800, p.H.shape[0])))/255.); pins.append((cx, cy - s[1]//2 + 8))
    d = ImageDraw.Draw(im)
    for a, b in ((0, 2), (2, 5), (5, 4), (5, 8), (3, 5), (6, 5), (8, 7), (10, 5)): d.line((pins[a], pins[b]), fill=(148, 26, 20, 255), width=4)
    for a, b in pins: d.ellipse((a - 7, b - 7, a + 7, b + 7), fill=(170, 34, 26, 255)); p.disc(a/800*1.1, b/800*1.1, .009, .006)
    p.save(); P['cork'] = im
    for n_, z in (('clock', 360), ('alarm', 200)):
        im = Image.new('RGBA', (z, z), (30, 32, 34, 255)); d = ImageDraw.Draw(im); o = z/2; r = o*.86; d.ellipse((o - r, o - r, o + r, o + r), fill=(186, 180, 160, 255))
        for i in range(60): a = i*np.pi/30; k = .74 if i % 5 == 0 else .80; d.line((o + r*k*np.sin(a), o - r*k*np.cos(a), o + r*.9*np.sin(a), o - r*.9*np.cos(a)), fill=(34, 34, 36, 255), width=max(1, z//(50 if i % 5 == 0 else 160)))
        for a, k, t in ((-55, .46, 26), (62, .70, 38)): a = np.radians(a); d.line((o, o, o + r*k*np.sin(a), o - r*k*np.cos(a)), fill=(24, 24, 26, 255), width=z//t)
        d.ellipse((o - z*.03,)*2 + (o + z*.03,)*2, fill=(24, 24, 26, 255)); P[n_] = im
    im = Image.new('RGBA', (400, 260), (74, 78, 70, 255)); d = ImageDraw.Draw(im); d.rounded_rectangle((14, 14, 386, 246), 22, outline=(116, 118, 104, 255), width=7)                      # tray with cards, and coins of light
    for i, (x_, a) in enumerate(((230, 14), (262, 2), (296, -12), (326, -24))): t = Image.new('RGBA', (58, 84), (196, 190, 170, 255)); e = ImageDraw.Draw(t); f = (150, 30, 24, 255) if i % 2 else (28, 28, 30, 255); e.polygon([(29, 22), (44, 42), (29, 62), (14, 42)], fill=f); e.rectangle((5, 5, 11, 15), fill=f); e.rectangle((47, 69, 53, 79), fill=f); r = t.rotate(a, expand=True, resample=Image.BICUBIC); im.alpha_composite(r, (x_ - r.width//2, 130 - r.height//2))
    P['tray'] = im


def main():
    cloths(); leather(); woods(); steels(); pictures(); mean = lambda n: list(np.asarray(P[n].convert('RGB')).mean((0, 1))/255); of = lambda n, s, base=MATTE, **k: base | dict(paint=P[n], colour=mean(n), seed=s) | k; flat = lambda c, **k: dict(flat=True, paint=one(c), **k); LEATHER = dict(rough=.42, shade=.8, grime=.45, grain=.03, edge=.25)
    pack(HERE, 'CaveHome', (2048, 2048), {
        'rug': ((840, 527), of('rug', 1, rough=.97, grime=.15)), 'fringe': ((512, 34), of('fringe', 2, tile='x')), 'blanket': ((560, 410), of('blanket', 3, shade=.8)), 'mattress': ((600, 252), of('mattress', 4)), 'ticking': ((600, 48), of('ticking', 5)), 'pillow': ((280, 179), of('pillow', 6)), 'jacket': ((250, 385), of('jacket', 7, shade=.9)), 'canvas': ((280, 150), of('canvas', 8, shade=.8)),
        'seat': ((330, 310), of('seat', 11, **LEATHER)), 'back': ((330, 250), of('back', 12, **LEATHER)), 'arm': ((660, 140), of('arm', 13, **LEATHER)), 'front': ((660, 107), of('front', 14, **LEATHER)), 'boot': ((170, 150), of('boot', 15, rough=.66, shade=.9)), 'case': ((270, 183), of('case', 16, rough=.5, shade=.7, edge=.3)),
        'wdoor': ((240, 760), of('wdoor', 21, WOOD, rough=.44)), 'wside': ((160, 543), of('wside', 22, WOOD, rough=.46)), 'plank': ((1100, 92), of('plank', 23, WOOD, tile='x', rough=.8)), 'dark': ((900, 60), of('dark', 24, WOOD, tile='x', rough=.46)), 'crate': ((430, 366), of('crate', 25, WOOD, rough=.78, shade=.9)),
        'locker': ((168, 796), METAL | dict(colour=[.275, .305, .245], seed=31, chip=.22)), 'lside': ((120, 432), METAL | dict(colour=[.265, .295, .235], seed=32, chip=.14)), 'safe': ((280, 268), METAL | dict(colour=[.135, .185, .145], seed=33, chip=.22)), 'fridge': ((220, 550), METAL | dict(colour=[.60, .57, .465], seed=34, chip=.07, rough=.32, grime=.35)), 'green': ((900, 38), METAL | dict(tile='x', colour=[.135, .205, .145], seed=35, chip=.32, rust=.55)),
        'zinc': ((360, 90), METAL | dict(tile='x', colour=[.40, .415, .42], seed=36, metal=.35, chip=.03)), 'mat': ((330, 202), MATTE | dict(colour=[.105, .095, .085], seed=37, shade=1, rough=.9)), 'hose': ((420, 56), of('hose', 38, rough=.55, shade=1, tile='x')), 'rad': ((280, 290), METAL | dict(colour=[.255, .27, .275], seed=39, chip=.10, shade=1)), 'radio': ((230, 149), of('radio', 40, rough=.4, shade=.7)),
        'map': ((520, 347), of('map', 51, rough=.95)), 'cork': ((520, 331), of('cork', 52, rough=.95)), 'clock': ((180, 180), dict(flat=True, paint=P['clock'], rough=.3)), 'alarm': ((90, 90), dict(flat=True, paint=P['alarm'], rough=.3)), 'tray': ((240, 156), dict(flat=True, paint=P['tray'], rough=.45)),
        'brass': ((44, 44), flat((.50, .385, .19), rough=.34, metal=.4)), 'black': ((44, 44), flat((.075, .08, .085), rough=.5)), 'steel': ((44, 44), flat((.42, .43, .44), rough=.35, metal=.4)), 'mug': ((44, 44), flat((.55, .52, .44), rough=.3)), 'glow': ((44, 44), flat((1, .80, .52), rough=.5)), 'dull': ((44, 44), flat((.30, .27, .22), rough=.7)), 'dkcloth': ((44, 44), flat((.05, .05, .045), rough=.95)), 'inside': ((44, 44), flat((.55, .52, .44), rough=.3))})


if __name__ == '__main__': main()
