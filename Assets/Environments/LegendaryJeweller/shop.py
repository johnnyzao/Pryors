"""Legendary jeweller. Local UE centimetres, +Y faces the street. Shared by Blender and Unreal."""
from math import cos, sin, pi, sqrt, atan2
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
REGIONS = json.loads((HERE.parent / 'Shared/SteelProps/regions.json').read_text())
MATS = dict(Stone='MI_Town_Stone_granite', Wall='MI_Town_Wall_ivory', Roof='MI_Town_Roof_terracotta',
            Floor='MI_Town_Trim_cloud', Metal='M_SteelProps', Glass='M_ShopGlass', Light='M_Town_Glow')


def sub(a,b):
    return tuple(i-j for i,j in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(a):
    s = sqrt(sum(i*i for i in a))
    return tuple(i/s for i in a)


def make(lod=0,layout=None):
    parts = {k: [] for k in MATS}
    collision = []
    near, middle = lod == 0, lod < 2

    def face(m, *p):
        n = unit(cross(sub(p[1],p[0]),sub(p[2],p[0])))
        slot = m if m in MATS else 'Metal'
        a = max(range(3),key=lambda j: abs(n[j]))
        u,v = [(1,2),(0,2),(0,1)][a]
        if slot=='Metal':
            x,y,w,h = REGIONS[m]
            base = [min(q[i] for q in p) for i in range(3)]
            span = [max(q[i] for q in p)-base[i] for i in range(3)]
            if (span[u] < span[v]) != (w < h):
                u,v = v,u
            def coords(q):
                return ((x+1+(w-2)*(q[u]-base[u])/span[u])/1024, (y+1+(h-2)*(q[v]-base[v])/span[v])/1024)
        else:
            tile = 200 if slot=='Roof' else 300
            def coords(q):
                return q[u]/tile, -q[v]/tile
        for i in range(1,len(p)-1):
            for q in [p[0],p[i],p[i+1]]:
                parts[slot].append((*q,*n,*coords(q)))

    def solid(x,y,z,w,d,h):
        collision.append((x,y,z+h*.5,w,d,h))

    def box(m,x,y,z,w,d,h,block=False):
        if block:
            solid(x,y,z,w,d,h)
        p = [(x+i*w/2, y+j*d/2, z+k*h) for k in (0,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for i in range(4):
            j = (i+1)%4
            face(m,p[i],p[j],p[j+4],p[i+4])
        face(m,*p[:4][::-1])
        face(m,*p[4:])

    def rod(m,a,b,r,t=None,k=8,caps=True):
        if t is None: t=r
        n=unit(sub(b,a))
        u=unit(cross(n,(1,0,0) if abs(n[0])<.9 else (0,1,0)))
        v=cross(n,u)
        def ring(o,rad):
            return [tuple(o[j]+rad*(u[j]*cos(i*2*pi/k)+v[j]*sin(i*2*pi/k)) for j in range(3)) for i in range(k)]
        low,high=ring(a,r),ring(b,t)
        for i in range(k):
            face(m,low[i-1],low[i],high[i],high[i-1])
        if caps:
            face(m,*low[::-1])
            face(m,*high)

    def column(m,x,y,z,h,r,t=None,k=10):
        rod(m,(x,y,z),(x,y,z+h),r,t,k)

    if layout:
        layout(lod,face,solid,box,rod,column)
        return parts, collision

    # Floor inlay, stops and continuous shell. Glass is closed to the floor at each shopfront.
    box('Floor',0,0,-2,900,1000,6,True)
    box('Wall',0,-490,4,900,20,366,True)
    box('Floor',0,0,336,860,960,14)
    box('Wall',0,0,350,860,960,20)
    solid(0,0,336,900,1000,34)
    box('Wall',0,490,282,860,20,88)
    box('Wall',0,490,240,160,20,42)
    solid(0,490,240,160,20,130)
    for s in (-1,1):
        box('Wall',s*440,0,4,20,960,366,True)
        box('Wall',s*440,490,4,20,20,366,True)
        solid(s*255,490,4,350,20,278)
        box('Wall',s*112,490,4,64,20,278)
        box('Wall',s*399,490,4,62,20,278)
        box('Stone',s*265,500,0,370,8,79)
        box('Wall',s*256,489,4,224,19,75)
        box('Stone',s*450,0,0,5,1000,64)
        box('Stone',s*437,0,350,30,1010,21)
        box('Stone',0,s*501,350,906,6,21)
        box('Stone',s*92,502,4,23.5,12,236)
        if middle:
            for j in range(6):
                w = 34 if j%2==0 else 49
                box('Stone',s*(450-w/2),504,79+j*45,w,9,44.5)
            box('Stone',s*441,491,0,28,30,79)
        # Side walls, skirting and cornice.
        box('walnut',s*429,0,4,3,960,13)
        box('Floor',s*427,0,324,7,960,12)
        box('Floor',0,s*477,324,847,7,12)
        box('p_char',s*302,0,4.12,5,814,.18)
        box('p_char',0,s*409,4.12,609,5,.18)
        if near:
            box('brass',s*297,0,4.15,1,811,.14)
            box('brass',0,s*404,4.15,593,1,.14)
        # Shop windows and walnut risers. A real opening under a segmented lintel.
        x = s*256
        box('Stone',x,493,78,246,41,9)
        box('Glass',x,494,87,224,1,148)
        box('black',x,494,87,227,9,5)
        box('black',x,494,231,227,9,6)
        for hand in (-1,1):
            box('black',x+hand*110,494,89,6,10,145)
            box('Stone',x+hand*120,501,87,14,9,148)
        steps=(16,10,6)[lod]
        def arch(i,offset=0,y=500):
            u=i*2/steps-1
            return (x+112*u,y,235+33*(1-u*u)+offset)
        for i in range(steps):
            for y in (480,500):
                p,q=arch(i,0,y),arch(i+1,0,y)
                panel=[p,q,(q[0],y,282),(p[0],y,282)]
                face('Wall',*(panel if y==480 else panel[::-1]))
            face('Wall', arch(i,0,480),arch(i,0,500),arch(i+1,0,500),arch(i+1,0,480))
            p,q=arch(i,0,494),arch(i+1,0,494)
            face('Glass',(p[0],494,232),p,q,(q[0],494,232))
            for z,h,m,y in ((-3,5,'black',499),(2,12,'Stone',506)):
                a,b,c,d=arch(i,z,y),arch(i,z+h,y),arch(i+1,z+h,y),arch(i+1,z,y)
                face(m,a,b,c,d)
                face(m,b,arch(i,z+h,y-7),arch(i+1,z+h,y-7),c)
                face(m,a,d,arch(i+1,z,y-7),arch(i,z,y-7))
        if middle:
            for hand in (-1,1):
                line=[(x,498,236),(x+hand*4,498,247)]
                for i in range(17):
                    t=pi-1.6*pi*i/16
                    r=14-i*.68
                    line.append((x+hand*(18+r*cos(t)),498,248+r*sin(t)))
                for a,b in zip(line,line[1:]):
                    rod('black',a,b,1.05,k=4,caps=False)
        box('walnut',x,456,4,229,50,82,True)
        box('brass',x,457,86,230,51,2)
        box('velvet',x,457,88,227,49,1)
        for j in (-1,0,1):
            box('walnut',x+j*68,458,89,56,40,9 if j else 19)
            box('brass',x+j*68,458,98 if j else 108,55,39,1)
        # Fascia hardware, stone banding, gutters and copper collars.
        if middle:
            column('p_char',s*441,514,8,363,5,k=8)
            for h in (18,132,256,343):
                column('steel',s*441,514,h,4,5.8,k=8)
            rod('p_char',(s*441,514,9),(s*441,523,6),5,k=8)
        rod('p_char',(-456,s*512,374),(456,s*512,374),7,k=8)
    box('Stone',0,-501,0,900,6,64)
    box('walnut',0,-479,4,859,3,13)
    box('Stone',0,501,240,208,12,20)
    box('Stone',0,502,1,177,47,3.35)
    box('p_char',0,505,287,389,12,53)
    for s in (-1,1):
        box('black',0,512,312+s*24,390,3,3)
        box('black',s*193,512,289,3,3,46)
        if near:
            for z in (294,333):
                rod('brass',(s*186,511,z),(s*186,514,z),2,k=8)
    # Hipped roof with ridge caps.
    for s in (-1,1):
        e=[(-464,s*516,377),(464,s*516,377),(0,s*52,566)]
        f=[(s*464,516,377),(s*464,-516,377),(0,-52,566),(0,52,566)]
        face('Roof',*(e[::-1] if s==1 else e))
        face('Roof',*(f[::-1] if s==1 else f))
        if middle:
            for t in (-1,1):
                rod('Roof',(t*464,s*516,379),(0,s*52,568),7,k=6)
    rod('Roof',(0,52,568),(0,-52,568),7,k=6)
    box('Stone',0,0,370,928,1032,7)
    # The key lies on a discrete steel pedestal fixed beside the door.
    box('p_char',-120,538,0,45,38,7)
    box('black',-120,538,7,24,25,86)
    box('brass',-120,538,93,45,38,3)
    box('velvet',-120,538,96,44,37,2)
    solid(-120,538,0,45,38,98)
    # Paired cabinets, one glass front and two shelves facing the central aisle.
    for s in (-1,1):
        for y in (-139,139):
            x=s*405
            box('walnut',x,y,4,50,268,71)
            box('black',x,y,4,51,269,8)
            box('brass',x,y,73,53,270,2)
            box('walnut',s*426,y,75,7,268,176)
            box('walnut',x,y,245,54,270,9)
            box('brass',x,y,242,51,269,3)
            box('walnut',x,y,254,58,272,7)
            solid(s*404,y,4,52,268,257)
            for i in (-1,0,1):
                box('walnut',x,y+i*131,75,49,6,170)
                if i and middle:
                    box('Glass',s*381,y+i*65,76,1,125,165)
                    box('brass',s*379,y+i*9,141,2,2,24)
                    box('walnut',s*379,y+i*65,16,3,121,52)
                    box('brass',s*376,y+i*14,40,4,2,3)
            for z in (75,151):
                box('walnut',x,y,z,48,263,4)
                box('velvet',x,y,z+4,45,260,1)
            if middle:
                box('Light',x,y,240,5,243,2)
        # Discreet plinth seams along the approach.
        if near:
            for i in range(1,5):
                box('p_grey',s*(94+70*i),504.2,1,.6,.5,76)
    # Tool wall, pierced worktop, foot pedals, an articulated lamp and a high stool.
    x,y=-181,-432
    solid(x,y,4,232,90,104)
    for s in (-1,1):
        X=x+s*80
        box('walnut',X,y,4,62,81,91)
        box('black',X,y,4,63,82,6)
        for z in range(12,86,20):
            box('wood',X,y+41,z,58,3,18)
            if near:
                box('black',X,y+44,z+9,21,3,2)
                for k in (-1,1):
                    box('brass',X+k*10,y+42.8,z+8,2,3,4)
        box('wood',x+s*80,y,95,72,88,7)
    box('wood',x,y-22,95,88,44,7)
    box('walnut',x,y-43,102,228,3,9)
    for i in range(16):
        # The bench pin projects from the curved cutout.
        a,b=i*pi/16,(i+1)*pi/16
        p,q=[(x+44*cos(t),y+44-44*sin(t),102) for t in (a,b)]
        polygon=[(q[0],y,102),(p[0],y,102),p,q]
        if i==7: polygon.pop(0)
        if i==8: polygon.pop(2)
        face('wood',*polygon)
        face('wood',p,(p[0],p[1],95),(q[0],q[1],95),q)
    box('walnut',x,y+8,98,9,21,3)
    if middle:
        box('walnut',x+28,-476,164,132,5,8)
        for j in range(9):
            X=x-27+j*14
            z=141+(j%3)*4
            if j%3==0:
                rod('steel',(X,-471,z),(X,-471,180),1.25,k=5)
                box('black',X,-471,172,13,5,5)
            else:
                for s in (-1,1):
                    rod('black' if j%2 else 'wood',(X+s*4,-471,z),(X,-471,165),1.4,k=5)
                    rod('steel',(X,-471,165),(X+s*2,-471,178),1.25,.5,k=5)
        for j in range(4):
            X=x+56+j*14
            column('steel' if j%2 else 'brass',X,-444,102,11,5)
            column('black',X,-444,113,.4,4.35)
            for k in (-1,1):
                rod('wood',(X+k,-444,113),(X+k*5,-444,121+j*3),1.1,k=5)
        for j in range(3):
            box('p_cream',x-67,-416,102+j*.45,30-j,22+j,.45)
        column('black',x-100,-442,102,6,9)
        for k in (-1,1):
            a=(x-100+k*2,-442,108)
            b=(x-102+k*2,-442,161)
            c=(x-49+k*2,-427,194)
            rod('black',a,b,1.3,k=6)
            rod('black',b,c,1.3,k=6)
        column('black',x-49,-427,174,19,15,4,14)
        column('Light',x-49,-427,173,1,13)
        column('black',x,-346,4,5,26,19,12)
        column('steel',x,-346,9,53,4)
        column('walnut',x,-346,62,5,25,k=14)
        column('p_char',x,-346,67,6,24,23,14)
    solid(x,-346,4,45,45,69)
    for y in (-208,209):
        column('brass',0,y,329,7,8,14)
        column('black',0,y,302,27,2)
        column('brass',0,y,298,5,21,8)
        column('Light',0,y,281,17,14,22,16)
        column('Light',0,y,276,5,7,14,16)
    return parts, collision


if __name__ == '__main__':
    for n in range(3):
        model, coll=make(n)
        print(n,{k:len(v)//3 for k,v in model.items()},len(coll))
