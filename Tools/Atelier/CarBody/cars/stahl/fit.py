"""How the Stahl Vektor shell becomes the game car. Every colour is a real slot, as on the other cars: no picture is laid over the body.
The source keeps its own size up to finish(), which moves everything to the wheels, height and width the game already has."""
import sys
sys.path.insert(0,"../../Tools/Atelier")
import numpy as np
import AurochConfig
from AurochCabin import cabin
from detail import inside_of
from soup import *
from car import ARCH, ARCHZ, AXLES, DLO, RADIUS
from draw import inside
from extras import box, extras, joints, sweep, whole
from wheels import WHEELS as TURNED
import police_fleet as g

g.init("stahl")

NAMES = ["Body", "Front", "Rear", "Hood", "Boot"]
PAIRED = ("Front", "Rear")
LINING = "Bay242932"
FOLD_FOLLOWS = True
FOLD_BACK = True
JAMB = "onyx"
SLOT = ["paint", "Bay121820", "Bay27384C", "Bay131920", "aluminium", "ruby", "window"]
WHEELS = {"Roda_" + ("D","T")[i] + ("E" if s<0 else "D"): (a,s*g.T/2,g.R)
          for i,a in enumerate((g.F,g.A)) for s in (-1,1)}
HX, DX, BX, TX, TZ = 107, 92, -16, -176, 140
SHIFT, DOWN, FLOOR = 2., 14., 20.
PIVOTS = {"Body": (0,0,0), **WHEELS, "Hood": (HX,0,98),
          "Front-1": (DX,8-g.outer,70), "Front1": (DX,g.outer-8,70),
          "Rear-1": (BX,8-g.outer,70),"Rear1":(BX,g.outer-8,70),"Boot":(TX,0,TZ)}


def split(key, x):
    return [(key, x)]


def backed(centre):
    return np.ones(len(centre), bool)


def mapped(part, slot):
    return False


def inset(label,p):
    q=p.copy()
    if label=='Hood':
        q[:,2]-=2.2
    elif label=='Boot':
        q[:,0]+=3.5*np.clip((110-p[:,2])/12,0,1)
        q[:,2]-=2.0*np.clip((p[:,2]-90)/10,0,1)
    else:
        q[:,1]+=np.clip((108-p[:,2])*.27,1.8,8)
    return q

def twosided(t):
    back = t[:, ::-1].copy()
    back[:, :, 3:6] *= -1
    return np.vstack([t, back])


def under_roof(t, room=2.6):
    """The cabin of another body has other pillars: nothing of it may pass the new skin."""
    t = t.copy()
    p = t[:, :, :3].reshape(-1, 3)
    t[:, :, :3] = inside_of(inside_of(p, "top", room), "side", room).reshape(t[:, :, :3].shape)
    return t


def wells(fixed, shell, near):
    a, b = edges(shell).transpose(1, 0, 2)
    r = RADIUS
    for h, deep in zip(AXLES, (46, 49)):
        on = lambda p: (abs(np.hypot((p[:, 0] - h) * ARCHZ / ARCH, p[:, 2] - r) - ARCHZ) < near) & (p[:, 2] > r - 1) | (abs(abs(p[:, 0] - h) - ARCH) < near) & (p[:, 2] < r + 1)
        k = on(a) & on(b)
        A, B = a[k], b[k]

        def lip(p):
            q = p.copy()
            q[:, 1] = np.sign(p[:, 1]) * (g.outer - 17)
            return q

        def out(p, y):
            q = lip(p)
            d = p[:, [0, 2]] - [h, r]
            up = d[:, 1] > 0
            q[:, 0] = np.where(up, h + d[:, 0] * (ARCH + 4) / ARCH, h + np.sign(d[:, 0]) * (ARCH + 4))
            q[:, 2] = np.where(up, r + d[:, 1] * (ARCHZ + 4) / ARCHZ, p[:, 2])
            if y:
                q[:, 1] = np.sign(p[:, 1]) * y
            return q
        rings = [(A, B), (lip(A), lip(B)), (out(A, 0), out(B, 0)), (out(A, deep), out(B, deep))]
        for (c, d), (e, f) in zip(rings, rings[1:]):
            add(fixed, "Bay15181C", twosided(strip(c, d, f, e)))
        c, d = rings[-1]
        foot = lambda p: np.c_[p[:, :2], np.full(len(p), FLOOR)]
        add(fixed, "Bay131920", twosided(strip(c, d, foot(d), foot(c))))


def tub(border, top, foot, slot, fixed):
    """Walls from a panel opening down to a floor, so nothing under the panel is open."""
    a, b = border.transpose(1, 0, 2)
    add(fixed, slot, twosided(strip(top(a), top(b), foot(b), foot(a))))


def seats(items, lod):
    """The Auroch cabin, lowered into this body. Its roof, pillars, tailgate and bays stay behind."""
    fake = [(k, v, {}) for k, v in AurochConfig.PIVOTS.items()]
    cabin(fake, [(k, v, {}) for k, v in AurochConfig.BAY.items()], lod)
    main = items["Body"]
    for slot, t in fake[0][2].items():
        p = t[:, :, :3]
        pillar = (abs(p[:, :, 1]).min(1) > 70) & (p[:, :, 2].max(1) > 60) & (p[:, :, 0].max(1) < 0) & (p[:, :, 0].min(1) > -60)
        t = t[~pillar & (p[:, :, 2].min(1) < 145)].copy()
        t[:, :, 0] += SHIFT
        t[:, :, 2] -= DOWN
        t[:, :, 2] = np.maximum(t[:, :, 2], FLOOR + .2)  # before it is fitted inside the sill: lifted later it came out through it
        t=under_roof(t)
        y=t[:, :, 1]
        t[:, :, 1]=np.where(t[:, :, 2] < 40, np.clip(y, -86, 86), y)  # the door sills of the wider car stop inside ours
        x, y, z=[t[:, :, i].copy() for i in range(3)]
        for near, deep in ((z < 84) & (x < -101) & (x > -197), 46), ((z < 84) & (x > 101), 43):  # nothing of it stands in a wheel arch
            t[:, :, 1]=np.where(near, np.clip(t[:, :, 1], -deep, deep), t[:, :, 1])
        add(main, slot, t)
    for i, name in ((6, "Front-1"), (7, "Front1"), (8, "Rear-1"), (9, "Rear1")):
        for slot, t in fake[i][2].items():
            t = t.copy()
            t[:, :, 0] += SHIFT
            t[:, :, 1] -= np.sign(t[:, :, 1]) * 1.5
            t[:, :, 2] -= DOWN - 2
            add(items[name], slot, t)


def pillar(side):
    """Post between the doors, behind both of them."""
    R = [np.array([(x - 5, side * (y - 8), z), (x + 5, side * (y - 8), z), (x + 5, side * y, z), (x - 5, side * y, z)], float)
         for x, y, z in ((BX, 86, FLOOR), (BX + 1, 88, 60), (BX - 5, 78, 98), (BX - 10, 65, 118), (BX - 14, 54, 138))]
    out = []
    for p, q in zip(R, R[1:]):
        mid = (p.mean(0) + q.mean(0)) / 2
        for i in range(4):
            j = (i + 1) % 4
            out.append(faces([[p[i], p[j], q[j]], [p[i], q[j], q[i]]], mid))
    return np.vstack(out)


def engine(under, lod):
    B = lambda slot, lo, hi: add(under, slot, box(lo, hi))
    B("Bay252D38", (142, -22, 60), (200, 22, 83))
    for s in (-1, 1):
        y = lambda a, b: sorted((s * a, s * b))
        lo, hi = y(26, 40)
        B("Bay121820", (144, lo, 58), (190, hi, 78))
        lo, hi = y(5, 17)
        B("Bay414D59", (148, lo, 83), (194, hi, 85))
        if lod < 2:
            for x in range(150, 188, 6):
                lo, hi = y(28, 38)
                B("Bay414D59", (x, lo, 78), (x + 2, hi, 79))
        lo, hi = y(24, 26)
        B("Bay9EAAB6", (146, lo, 74), (196, hi, 77))
    B("Bay9EAAB6", (150, -3, 83), (190, 3, 85.6))
    B("Bay242932", (200, -40, 54), (207, 40, 74))
    B("BayB7252C", (138, 30, 78), (143, 36, 82))




def finish(body,groups,shell,lod):
    main=body['Body']
    # the painted strip under a shut line would show as a white line in the dark frame of the windows
    strip_=main['paint']
    c=strip_[:,:,:3].mean(1)[:,[0,2]]
    dark=inside(c-[0,1.4],DLO)&inside(c+[0,1.4],DLO)  # not the painted ledge along the foot of the windows
    main['paint']=strip_[~dark]
    add(main,'onyx',strip_[dark])
    # at the sharp ends of a shut line the dark strip under it reaches past the skin
    for part in ('Body','Boot'):
        t=body[part]['onyx']
        c=t[:,:,:3].mean(1)
        k=(c[:,0]<-168)&(abs(c[:,1])>54)&(abs(c[:,1])<72)&(c[:,2]>77)
        p=t[k][:,:,:3].reshape(-1,3)
        t[k,:,:3]=inside_of(inside_of(p,'rear',.3),'top',.3).reshape(-1,3,3)
    if lod<2:
        for t in joints(shell):
            add(main,'onyx',t)
    for part,slot,t in whole(lod):
        add(body[part],slot,t)
    wells(main,shell,2.4 if lod==2 else 1.1)
    for name in ('Front','Rear'):
        for side in (-1,1):
            half=groups[name][groups[name][:,:,1].mean(1)*side>0]
            e=edges(half)
            e=e[(e[:,:,2].max(1)<97)&(abs(e[:,:,0].mean(1)-BX)>4)]
            def sill(p):
                q=p.copy()
                q[:,1]=side*65
                return q
            tub(e,lambda p:p-[0,1.5*side,0],sill,LINING,main)
    for side in (-1,1):
        add(main,LINING,under_roof(pillar(side),5))
    add(main,'Bay131920',np.vstack([box((-190,-46,17),(125,46,19)),box((123,-44,17),(214,44,19)),
                                    box((AXLES[1]+ARCH,-88,17),(AXLES[0]-ARCH,88,19))]))
    seats(body,lod)
    under={}
    # bonnet: its walls go inwards first, the wheel stands right beside the bay
    limit=(HX+3,g.L/2-32,-43,43)
    def drop(p,h=None):
        q=p.copy()
        q[:,0]=np.clip(p[:,0],*limit[:2])
        q[:,1]=np.clip(p[:,1],*limit[2:])
        q[:,2]=p[:,2]-3 if h is None else h
        return q
    def under_edge(p):
        q=p-[0,0,1.2]
        q[:,0]-=3*(p[:,0]>190)
        q[:,1]-=np.sign(p[:,1])*np.minimum(abs(p[:,1]),1.5)
        return inside_of(q,'front',2.5)
    e=edges(groups['Hood'])
    e=e[np.linalg.norm(e[:,0,:2]-e[:,1,:2],axis=1)>.2]
    tub(e,under_edge,drop,LINING,under)
    tub(e,drop,lambda p:drop(p,50),LINING,under)
    add(under,LINING,box((limit[0]-1,limit[2]-1,49),(limit[1]+1,limit[3]+1,50)))
    # tailgate: a frame round the glass, a closed luggage bay below the shelf
    e=edges(groups['Boot'])
    high=e[:,:,2].min(1)>99
    frame=lambda p:under_roof((p+np.c_[np.full(len(p),5.),-np.sign(p[:,1])*4*(abs(p[:,1])>48),-4*np.clip((p[:,2]-128)/6,0,1)])[:,None],2.6)[:,0]
    start=lambda p:inside_of(p+np.c_[np.full(len(p),1.4),-np.sign(p[:,1])*np.minimum(abs(p[:,1]),1.),np.full(len(p),-.6)],'rear',2.5)
    tub(e[high],start,frame,LINING,under)
    def bay_(p,h=None):
        q=np.c_[np.clip(p[:,0]+9,-226,-134),np.clip(p[:,1],-56,56),p[:,2]]
        if h is not None:
            q[:,2]=h
        return q
    tub(e[~high],start,bay_,LINING,under)
    tub(e[~high],bay_,lambda p:bay_(p,42),LINING,under)
    add(under,LINING,box((-227,-57,41),(-132,57,42)))
    for s in (-1,1):
        lo,hi=sorted((s*56,s*57.4))
        add(under,LINING,box((-214,lo,41),(-132,hi,99)))
    add(under,LINING,box((-133.4,-57,41),(-132,57,99)))
    add(under,'Bay252D38',box((-226,-57,98),(-132,57,99.6)))
    # the same shelf goes on to the side of the car, under the last window
    side=under_roof(sweep([[(x,56,97),(x,90,97),(x,90,99),(x,56,99)] for x in np.linspace(-206,-122,15)]),6)
    add(main,'Bay252D38',np.vstack([side,flip(side)]))
    engine(under,lod)
    bay=[('Body',(0,0,0),under)]
    for s in (-1,1):
        for label,z,w in (('base',56,1.1),('rod',92,.6)):
            h=HX+21
            bay.append((label+str(s),(h,s*44,z),{'aluminium':box((h-w,s*44-w,56),(h+w,s*44+w,82 if label=='base' else z))}))
    def register(items):
        result=[]
        for name,pivot,slots in items:
            if name in WHEELS:
                side=1 if pivot[1]>0 else -1
                made={}
                for slot,p,n in TURNED['Roda_DE']:
                    t=np.concatenate([p,n,np.full((*p.shape[:2],2),-1.)],2)
                    add(made,slot,(flip(t) if side>0 else t)+np.r_[pivot,np.zeros(5)])
                result.append((name,pivot,made))
                continue
            for t in slots.values():
                t[:,:,:3]=g.register(t[:,:,:3].reshape(-1,3)).reshape(-1,3,3)
            result.append((name,g.register(np.array([pivot],float))[0] if name!='Body' else pivot,slots))
        return result
    return ((g.car,register([(k,pv,body[k]) for k,pv in PIVOTS.items()])),(g.car+'Bay',register(bay)))
