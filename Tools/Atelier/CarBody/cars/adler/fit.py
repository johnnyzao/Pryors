"""How the Adler Blitz shell becomes the game car. Every colour is a real slot, as on the other cars: no picture is laid over the body.
The source keeps its own size up to finish(), which moves everything to the wheels, height and width the game already has."""
import sys
sys.path.insert(0,"../../Tools/Atelier")
import numpy as np
import AurochConfig
from AurochCabin import cabin
from detail import inside_of
from soup import *
from car import ARCH, AXLES, DLO, RADIUS
from draw import inside
from extras import box, extras, joints, whole
from wheels import WHEELS as TURNED
import police_fleet as g

g.init("adler")

NAMES = ["Body", "Front", "Rear", "Hood", "Boot"]
PAIRED = ("Front", "Rear")
LINING = "Bay242932"
FOLD_FOLLOWS = True
FOLD_BACK = True
JAMB = "onyx"
SLOT = ["paint", "Bay121820", "Bay27384C", "Bay131920", "aluminium", "ruby", "window"]
WHEELS = {"Roda_" + ("D","T")[i] + ("E" if s<0 else "D"): (a,s*g.T/2,g.R)
          for i,a in enumerate((g.F,g.A)) for s in (-1,1)}
HX, DX, BX, TX, TZ = 108, 86, -22, -193, 111
SHIFT, DOWN, FLOOR = -3., 14., 22.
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
    r, wide = RADIUS, ARCH
    for h, deep in zip(AXLES, (46, 49)):
        on = lambda p: (abs(np.hypot(p[:, 0] - h, p[:, 2] - r) - wide) < near) & (p[:, 2] > r - 1) | (abs(abs(p[:, 0] - h) - wide) < near) & (p[:, 2] < r + 1)
        k = on(a) & on(b)
        A, B = a[k], b[k]

        def lip(p):
            q = p.copy()
            q[:, 1] = np.sign(p[:, 1]) * (g.outer-15)
            return q

        def out(p, y):
            q = lip(p)
            d = p[:, [0, 2]] - [h, r]
            up = d[:, 1] > 0
            n = np.maximum(np.hypot(*d.T), 1)
            q[:, 0] = np.where(up, h + d[:, 0] * (wide + 4) / n, h + np.sign(d[:, 0]) * (wide + 4))
            q[:, 2] = np.where(up, r + d[:, 1] * (wide + 4) / n, p[:, 2])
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
        t[:, :, 1]=np.where(t[:, :, 2] < 40, np.clip(y, -84, 84), y)  # the door sills of the wider car stop inside ours
        x, y, z=[t[:, :, i].copy() for i in range(3)]
        for near, deep in ((z < 76) & (x < -92) & (x > -179), 46), ((z < 76) & (x > 110), 43):  # nothing of it stands in a wheel arch
            t[:, :, 1]=np.where(near, np.clip(t[:, :, 1], -deep, deep), t[:, :, 1])
        add(main, slot, t)
    for side in (-1, 1):  # the cabin floor of the other car ends 9 cm before our sill: the street showed there through the windows. The width shrinks by 5 % in register
        add(main, "Bay131920", box((-88, min(side * 74, side * 88.5), 22.4), (108, max(side * 74, side * 88.5), 23.2)))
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
         for x, y, z in ((BX, 82, FLOOR), (BX, 82, 60), (BX, 79, 98), (BX-5, 67, 118), (BX-10, 54, 139))]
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
    dark=inside(strip_[:,:,:3].mean(1)[:,[0,2]],DLO)
    main['paint']=strip_[~dark]
    add(main,'onyx',strip_[dark])
    # dark strips and linings step back where the light car would let them through: the lid line, the corner of the bonnet, the lip under the vents
    places=((('Body','Boot'),'onyx',lambda x,y,z:(x<-196)&(y<76)&(z>54)&(z<108),('rear',),.45),
            (('Body','Boot'),'onyx',lambda x,y,z:(x<-204)&(y>56)&(y<74)&(z>99),('top',),.45),
            (('Body','Boot'),LINING,lambda x,y,z:(x<-196)&(y<78)&(z>54)&(z<92),('rear',),1.4),
            (('Body',),LINING,lambda x,y,z:(x>74)&(x<92)&(y>64)&(y<84)&(z>94),('top','side'),1.),
            (('Body',),LINING,lambda x,y,z:(x>200)&(y>66)&(z<34),('front','side'),1.))
    for names,slot,where,sheets,room in places:
        for name in names:
            t=body[name].get(slot)
            if t is None: continue
            c=t[:,:,:3].mean(1)
            k=where(c[:,0],abs(c[:,1]),c[:,2])
            if k.any():
                q=t[k][:,:,:3].reshape(-1,3)
                for sheet in sheets: q=inside_of(q,sheet,room)
                t[k,:,:3]=q.reshape(-1,3,3)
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
    add(main,'Bay131920',np.vstack([box((-179,-61,20.5),(118,61,22)), box((116,-44,20.5),(207,44,22)),
                                    box((AXLES[1]+ARCH,-80,20.5),(AXLES[0]-ARCH,80,22))]))
    seats(body,lod)
    under={}
    for name,z,limit in (('Hood',50,(HX+3,g.L/2-30,-43,43)),('Boot',38,(-g.L/2+20,-171,-55,55))):
        def drop(p,h=None):
            q=p.copy()
            q[:,0]=np.clip(p[:,0],*limit[:2])
            q[:,1]=np.clip(p[:,1],*limit[2:])
            q[:,2]=p[:,2]-3 if h is None else h
            return q
        e=edges(groups[name])
        e=e[np.linalg.norm(e[:,0,:2]-e[:,1,:2],axis=1)>.2]
        if name=='Boot':
            add(main,LINING,under_roof(box((-187,-60,101),(-140,60,103)),3))  # shelf under the fixed rear window
        def under_edge(p):  # below the edge the skin may step back, as under the tail lamp: the wall starts well inside it
            q=p-[0,0,1.2]
            q[:,0]+=np.where(p[:,0]<0,3,-3)*(abs(p[:,0])>190)
            q[:,1]-=np.sign(p[:,1])*np.minimum(abs(p[:,1]),1.5)
            return inside_of(q,'rear' if name=='Boot' else 'front',2.5)
        tub(e,under_edge,drop,LINING,under)
        tub(e,drop,lambda p:drop(p,z),LINING,under)
        add(under,LINING,box((limit[0]-1,limit[2]-1,z-1),(limit[1]+1,limit[3]+1,z)))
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
