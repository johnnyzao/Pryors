"""Build the approved park against the indexed Gaia ground. Requires Shapely 2.1+."""
from pathlib import Path
import math, json, gzip, random
from collections import defaultdict
from shapely import Polygon, Point, LineString, union_all, constrained_delaunay_triangles
from math import sin, cos, pi, hypot

here = Path(__file__).parent
river = here.parent/'River'
plan = json.loads((here/'paths.json').read_text())
park = Polygon([(-148,292),(-85,276),(-18,286),(-18,333),(-108,363),(-148,330)])
def terminal(x,y):
    return -124+x*cos(.365)-y*sin(.365),326+x*sin(.365)+y*cos(.365)
station=Polygon([terminal(x,y) for x,y in [(-9,-6),(9,-6),(9,6),(-9,6)]])
approach=Polygon([terminal(x,y) for x,y in [(-39,-4.4),(0,-4.4),(0,4.4),(-39,4.4)]])
clearance=union_all([station,approach])
lots = json.loads((river/'layout.json').read_text(encoding='utf8'))['buildings']
assert [i for i,b in enumerate(lots) if Polygon(b['p']).intersects(park)] == [467,468,469,470,471,472,474]
rng = random.Random(101)
def project(x,y):
    return -144+.99*(x-87)-.20*(y-100), 281+.415*y-.105*(x-135)
def route(points,width):
    return LineString(points).buffer(width/2)
w = plan['walk']
strips = [Polygon([project(*w[j:j+2]) for j in range(i,i+6,2)]) for i in range(0,len(w),6)]
links = [[(-148,319),(-140,312),terminal(-9,-9),terminal(9,-9),terminal(12,0),project(146,125)],
         [(-18,330),(-42,330),project(184,158),project(165,141)],
         [(-85,276),(-85,294),project(148,52)],
         [project(148,52),project(168,98),project(184,158)]]
walk = union_all([g for g in strips if g.is_valid]+[route(p,3.2) for p in links]+[Point(-85,294).buffer(6)]).intersection(park)
from shapely.ops import nearest_points
walk=walk.difference(station.buffer(.2))
parts=sorted([p for p in getattr(walk,'geoms',[walk]) if p.area>5],key=lambda p:-p.area)
walk=parts[0]
for other in parts[1:]:
    a,b=nearest_points(walk,other)
    walk=union_all([walk,other,route([a,b],2.6)]).intersection(park).difference(station.buffer(.2))
assert walk.geom_type=='Polygon' and not walk.intersects(station)
data = json.loads((river/'terrain.json').read_text())
p = data['positions']
v = list(zip(p[::3],p[2::3],p[1::3]))
idx = data['indices']
grid = defaultdict(list)
groups = defaultdict(lambda:defaultdict(list))
def tri(part,mat,a,b,c):
    for x,y,z in (a,b,c):
        groups[part][mat].append([round((x+85)*100,3),round((y-315)*100,3),round((z-35)*100,3),round((x+85)/2,4),round((y-315+z-35)/2,4)])
def plane(a,b,c):
    x,y,z=a
    u,v,h=b
    i,j,k=c
    det=(v-j)*(x-i)+(i-u)*(y-j)
    def sample(X,Y):
        s=((v-j)*(X-i)+(i-u)*(Y-j))/det
        t=((j-y)*(X-i)+(x-i)*(Y-j))/det
        return s,t,1-s-t,s*z+t*h+(1-s-t)*k
    return sample
area=0
for i in range(0,len(idx),3):
    abc=[v[j] for j in idx[i:i+3]]
    X,Y,Z=zip(*abc)
    if max(X)<-148 or min(X)>-18 or max(Y)<276 or min(Y)>363:continue
    tile=Polygon([(x,y) for x,y,z in abc])
    if tile.area<1e-7:continue
    sample=plane(*abc)
    for x in range(int(min(X)//5),int(max(X)//5)+1):
        for y in range(int(min(Y)//5),int(max(Y)//5)+1):grid[x,y].append(sample)
    piece=tile.intersection(park)
    if piece.area<1e-7:continue
    for mat,g in [('Grass',piece.difference(walk)),('Walk',piece.intersection(walk))]:
        for t in constrained_delaunay_triangles(g).geoms:
            if t.area<1e-6:continue
            area+=t.area
            points=list(t.exterior.coords)[:3]
            if t.exterior.is_ccw:points.reverse()
            tri('Ground',mat,*[(x,y,sample(x,y)[3]+.035) for x,y in points])
assert abs(area-park.area)<.1,(area,park.area)
def ground(x,y):
    for fn in grid[x//5,y//5]:
        s,t,r,z=fn(x,y)
        if min(s,t,r)>=-1e-5:return z+.035
    raise ValueError((x,y))
def quad(part,mat,a,b,c,d):
    tri(part,mat,a,c,b)
    tri(part,mat,a,d,c)
def beam(a,b,width,high):
    x,y=a
    u,v=b
    dx,dy=u-x,v-y
    size=hypot(dx,dy)
    if size<.01:return
    q,r=-dy*width/size/2,dx*width/size/2
    pts=[(x-q,y-r),(u-q,v-r),(u+q,v+r),(x+q,y+r)]
    if clearance.distance(Polygon(pts))<.8 or not park.contains(Polygon(pts)) or walk.intersects(Polygon(pts)):return
    top=[(i,j,ground(i,j)+high) for i,j in pts]
    quad('Stone','Granite',*top)
    for a,b in zip(top,top[1:]+top[:1]):
        quad('Stone','Granite',(*a[:2],a[2]-high-.32),(*b[:2],b[2]-high-.32),b,a)
for row in range(5):
    r=49-row*4.5
    for lo,hi in [(3.46,3.83),(3.91,4.29)]:
        path=[project(143+r*cos(a),90+r*sin(a)) for a in [lo+(hi-lo)*i/12 for i in range(13)]]
        for a,b in zip(path,path[1:]):beam(a,b,.64,.41)
wall=[project(*p) for p in plan['wall']]
for a,b in zip(wall,wall[1:]):beam(a,b,.5,.56)
for x in [-90,-88,-86,-84,-82]:beam((x,289),(x+2,289),.38,.8)
props=[]
def free(x,y,r):
    return park.contains(Point(x,y).buffer(r)) and walk.distance(Point(x,y))>r and all(hypot(x-a,y-b)>r+1 for _,a,b,*_ in props)
for x,y,h in plan['Palm']:
    x,y=project(x,y)
    if clearance.distance(Point(x,y))<5 or not free(x,y,1):continue
    z=ground(x,y)
    h*=.8
    for i in range(10):
        a,b=i*pi/5,(i+1)*pi/5
        def trunk(t,d,r):return x+r*cos(t),y+r*sin(t),z+d
        quad('Stone','Bark',trunk(a,-.2,.28),trunk(b,-.2,.28),trunk(b,h,.19),trunk(a,h,.19))
    for j in range(23):
        angle=j*2.4
        reach=rng.uniform(2.4,4.1)
        def frond(t,s):
            w=.43*sin(pi*t)*s
            return (x+reach*t*cos(angle)-w*sin(angle),y+reach*t*sin(angle)+w*cos(angle),z+h+1.1*sin(pi*t)+(j/8-1.6)*t-.16*abs(s))
        for i in range(7):
            a,b=i/7,(i+1)/7
            for sign in (-1,1):
                q=[frond(a,0),frond(a,sign),frond(b,sign),frond(b,0)]
                quad('Fronds','Grass',*q)
                quad('Fronds','Grass',*reversed(q))
    props.append(('Palm',x,y,z,1,0))
for name in ['Bench','StreetLamp','Oak']:
    for i,(u,v,*args) in enumerate(plan[name]):
        x,y=project(u,v)
        for dx,dy in [(0,0),(1.6,0),(-1.6,0),(0,1.8),(0,-1.8)]:
            a,b=x+dx,y+dy
            if clearance.distance(Point(a,b))>({'Oak':8,'Bench':1.5,'StreetLamp':1.2}[name]) and free(a,b,1.25 if name=='Bench' else .7):
                scale=args[0]*.78 if name=='Oak' else 1
                props.append((name,a,b,ground(a,b)-.06,scale,math.degrees(args[0]) if name=='Bench' else i*47))
                break
for i in range(45):
    x,y=project(rng.uniform(105,138),rng.uniform(78,119))
    if clearance.distance(Point(x,y))>1.5 and free(x,y,.5):props.append(('Rosemary',x,y,ground(x,y)-.05,1,i*37))
checks=[(x,y,ground(x,y)) for line in links for x,y in line[1:]]
for kind in sorted(set(p[0] for p in props)):
    print(kind,min(clearance.distance(Point(x,y)) for n,x,y,*_ in props if n==kind))
print(area,walk.area,{k:sum(map(len,g.values()))//3 for k,g in groups.items()})
from collections import Counter
print(Counter(p[0] for p in props))
with gzip.GzipFile(here/'garden.json.gz','wb',mtime=0) as f:
    f.write(json.dumps(dict(groups=groups,props=[p for p in props if p[0]!='Palm'],checks=checks),separators=(',',':')).encode())
