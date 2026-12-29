"""Sample the indexed river terrain under both ends of a doorstep."""
import json, math
from collections import defaultdict, Counter
from pathlib import Path

out=Path(__file__).parent
folder=out.parent
data=json.loads((folder/'terrain.json').read_text())
p=data['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
idx=data['indices']
grid=defaultdict(list)
for t in range(0,len(idx),3):
    a,b,c=[v[j] for j in idx[t:t+3]]
    X,Y,Z=zip(a,b,c)
    for x in range(math.floor(min(X)/10),math.floor(max(X)/10)+1):
        for y in range(math.floor(min(Y)/10),math.floor(max(Y)/10)+1):
            grid[x,y].append((a,b,c))
def height(x,y):
    for (a,b,c),(d,e,f),(g,h,i) in grid[x//10,y//10]:
        det=(e-h)*(a-g)+(g-d)*(b-h)
        if abs(det)<1e-8:continue
        u=((e-h)*(x-g)+(g-d)*(y-h))/det
        w=((h-b)*(x-g)+(a-g)*(y-h))/det
        if min(u,w,1-u-w)>=-1e-6:return u*c+w*f+(1-u-w)*i
    raise ValueError((x,y))
plan=json.loads((folder/'layout.json').read_text())
skip=set(range(len(plan['buildings'])))-{int(key.split('/')[0]) for key in json.loads((out/'doors.json').read_text())}
doors={}
counts=Counter()
for i,b in enumerate(plan['buildings']):
    if i in skip:continue
    for side in (0,2):
        a,c,e=b['p'][:3]
        angle=math.atan2(c[1]-a[1],c[0]-a[0])+side*math.pi/2
        w,d=math.dist(a,c),math.dist(c,e)
        bays=max(1,int(w/(5.4 if 'cellar' in b['name'].lower() else 4.1)))
        options=[]
        for j in range(bays):
            u=(j+.5)*w/bays-w/2
            levels=[height((a[0]+e[0])/2+(u+r)*math.cos(angle)-(d/2+.18)*math.sin(angle),(a[1]+e[1])/2+(u+r)*math.sin(angle)+(d/2+.18)*math.cos(angle)) for r in (-.8,0,.8)]
            drop=min(levels)-b['base']
            slope=max(levels)-min(levels)
            if slope<.24 and drop<=.18:
                options.append((slope+abs(drop)*.12+abs(j-(i+side*3)%bays)*.03,j,round(drop-.04,3)))
        doors[f'{i}/{side}']=min(options)[1:] if options else [-1,0]
(out/'doors.json').write_text(json.dumps(doors))
print('thresholds',sum(j>=0 for j,z in doors.values()),'omitted',sum(j<0 for j,z in doors.values()))
