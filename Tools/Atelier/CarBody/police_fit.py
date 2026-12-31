"""Panel folds, mechanical pivots and interior for the three measured bodies."""
import sys
sys.path.insert(0,"../../Tools/Atelier")
import numpy as np
import AurochConfig
from AurochCabin import cabin
from detail import inside_of
from soup import *
from car import ARCH, AXLES, RADIUS
from extras import extras, wheel, g, atlas

NAMES = ["Body", "Front", "Rear", "Hood", "Boot"]
PAIRED = ("Front", "Rear")
LINING = "Bay242932"
FOLD_FOLLOWS = True
FOLD_BACK = True
JAMB = "onyx"
SLOT = ["paint", "Bay121820", "Bay27384C", "Bay131920", "aluminium", "ruby", "window"]
WHEELS = {"Roda_" + ("D","T")[i] + ("E" if s<0 else "D"): (a,s*g.T/2,g.R)
          for i,a in enumerate((g.F,g.A)) for s in (-1,1)}
HX,DX,BX,TX,TZ = g.choose((107,92,-16,-176,140),(114,92,-12,-116,145),(108,86,-22,-193,111))
SHIFT = g.choose(2.,6.,-3.)
DOWN = g.choose(14.,11.,14.)
PIVOTS = {"Body": (0,0,0), **WHEELS, "Hood": (HX,0,98),
          "Front-1": (DX,8-g.outer,70), "Front1": (DX,g.outer-8,70),
          "Rear-1": (BX,8-g.outer,70),"Rear1":(BX,g.outer-8,70),"Boot":(TX,0,TZ)}

def split(key,x):
    if key=='Bay121820':
        # The dark frame is a trim material around the real opening. Remove
        # pale pixels of the closed glass that extended beyond the cutout.
        q=x[:,:,:3].mean(1)
        # The Blitz rear glass extends past the general trim cutoff at its
        # centre. Its upper trim slot contains only the drawn window surrounds.
        frame=q[:,2]>97
        if g.car!='adler':
            frame&=np.abs(q[:,0])<190
        return [('Bezel',x[frame]),('Outer',x[~frame])]
    return [('window' if key=='window' else 'Outer',x)]

def backed(centre):
    return np.ones(len(centre),bool)

def mapped(part,slot):
    return slot not in ('glass','window')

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

def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    T, N = [], []
    for a in range(3):
        for side, w in ((-1, lo), (1, hi)):
            u, v = [i for i in range(3) if i != a]
            q = []
            for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[a], p[u], p[v] = w[a], (lo, hi)[i][u], (lo, hi)[j][v]
                q.append(p)
            n = np.zeros(3)
            n[a] = side
            T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            N += [[n] * 3] * 2
    return pack(T, N)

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
        foot = lambda p: np.c_[p[:, :2], np.full(len(p), g.choose(19.,24.,21.))]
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
        t[:, :, 2] = np.maximum(t[:, :, 2], 17.5)
        add(main, slot, under_roof(t))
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
         for x, y, z in ((BX, 82, 18), (BX, 82, 60), (BX, 79, 98), (BX-5, 67, 118), (BX-10, 54, 139))]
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




def project(t):
    p=t[:,:,:3].copy()
    n=t[:,:,3:6].copy()
    p[:,:,1]=abs(p[:,:,1])
    n[:,:,1]*=np.sign(t[:,:,1])
    chart,_=atlas.charts(p,n)
    x,y,z=p.mean(1).T
    # Match the end-cap and side sheets across the corners of the bumpers.
    chart[(y>g.outer-15)&(z<102)&(abs(x)<g.L/2-26)]=0
    chart[(x>g.L/2-30)&(y<g.outer-18)&(z<95)]=2
    chart[(x<-g.L/2+27)&(y<g.outer-17)&(z<107)]=3
    if g.car=='stahl':
        chart[(x>198)&(y<87)&(z<83)&(z>59)]=2
        chart[(x>175)&(y>=87)&(z<94)&(z>58)]=0
    for i,view in enumerate(atlas.CHARTS):
        mask=chart==i
        t[mask,:,6:]=atlas.uv(view,p[mask].reshape(-1,3)).reshape(-1,3,2).clip(.0005,.9995)

def finish(body,groups,shell,lod):
    main=body['Body']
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
    add(main,'Bay131920',np.vstack([box((-177,-61,21),(125,61,23)),box((123,-44,21),(207,44,23)),
                                    box((AXLES[1]+ARCH,-80,21),(AXLES[0]-ARCH,80,23))]))
    seats(body,lod)
    # Keep the borrowed cabin and the floor above the model's sill.
    floor=g.choose(20.,24.,21.)
    for key,t in main.items():
        if key.startswith("Bay") and key!="Bay121820":
            t[:,:,2]=np.maximum(t[:,:,2],floor)

    under={}
    for name,z,limit in (('Hood',50,(HX+3,g.L/2-30,-47,47)),('Boot',38,(-g.L/2+19,-149,-55,55))):
        def drop(p,h=None):
            q=p.copy()
            q[:,0]=np.clip(p[:,0],*limit[:2])
            q[:,1]=np.clip(p[:,1],*limit[2:])
            q[:,2]=p[:,2]-3 if h is None else h
            return q
        e=edges(groups[name])
        e=e[np.linalg.norm(e[:,0,:2]-e[:,1,:2],axis=1)>.2]
        tub(e,lambda p:p-[0,0,1.2],drop,LINING,under)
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
                result.append((name,pivot,wheel(g.fx if pivot[0]>0 else g.ax,pivot[1],lod)))
                continue
            for key,t in slots.items():
                if key=='Outer':project(t)
                elif key=='Bezel':t[:,:,6:]=atlas.texel(7)
                elif key=='Mirror':
                    # Use a clean painted texel for the cap. The window behind the
                    # mirror is visible on the side chart around its exact outline.
                    t[:,:,6:]=atlas.uv('side',np.array([[2,0,60]]))[0]
                elif key=='paint':t[:,:,6:]=atlas.uv('side',np.array([[2,0,60]]))[0]
                t[:,:,:3]=g.register(t[:,:,:3].reshape(-1,3)).reshape(-1,3,3)
            result.append((name,g.register(np.array([pivot],float))[0] if name!='Body' else pivot,slots))
        return result
    return ((g.car,register([(k,pv,body[k]) for k,pv in PIVOTS.items()])),(g.car+'Bay',register(bay)))

