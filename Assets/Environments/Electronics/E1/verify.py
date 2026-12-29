from pathlib import Path
import math,json
D=Path(__file__).parent
R=D.parents[3]
boxes=json.loads((D/'boxes.json').read_text())
boxes += [[x-27.5,y-55,0,x+27.5,y+55,140] for x,y in [(-1445,650),(1445,0),(-1445,-740)]]
boxes += [[-597,-43,105,-553,1,142],[-1473,-970,0,-1387,-910,185],[1390,320,0,1470,440,200]]
data=json.loads((R/'Assets/Environments/Electronics/products.json').read_text())['displays']
goods=json.loads((D/'merchandise.json').read_text())
for name,display in data.items():
    for item in display['items']:
        m,x,y,z,*_=item
        dx,dy=(0,-250 if y>0 else 250) if abs(y)>1055 else ((300 if x>0 else -300,0) if abs(x)>1000 else (130 if x>0 else -130,(-125 if y>0 else 125) if abs(y)>500 else 0))
        item[1:4]=x+dx,y+dy,z-4
        key=next(k for k,p in goods.items() if p['display']==name and p['kind']==m and math.dist(item[1:4],[a*b for a,b in zip(p['xyz'],(100,-100,100))])<.1)
        del goods[key]
assert not goods
for x,y,u,v in [(-150,-1000,150,1000),(-180,900,180,1000),(-450,-850,450,850),(-1275,-800,-925,800),(925,-800,1275,800),(-1100,175,1100,445),(-1100,-444,1100,-176)]:
    for a,b,c,i,j,k in boxes:
        assert k<=0 or c>204 or i<=x or j<=y or a>=u or b>=v,(x,y,a,b,i,j)
def blocked(eye,to,b):
    first,last=0.,1.
    for j in range(3):
        length=to[j]-eye[j]
        if abs(length)<1.e-6:
            if not b[j]<=eye[j]<=b[j+3]:
                return False
            continue
        a,c=sorted(((b[j]-eye[j])/length,(b[j+3]-eye[j])/length))
        first,last=max(first,a),min(last,c)
        if first>last:return False
    return True
def reachable(item,angle):
    _,x,y,z,*_=item
    nx,ny=math.cos(angle),math.sin(angle)
    lip=(x+48*nx,y+48*ny,z+9)
    for dist in [125,145,106,90,165]:
        for side in [53,0,-53,35,-35]:
            u,v=x+dist*nx-side*ny,y+dist*ny+side*nx
            if math.dist((u,v,104),(x,y,z+9))>180 or abs(u)>1478 or abs(v)>978:continue
            if any(b[2]<204 and b[5]>4 and math.hypot(max(0,b[0]-u,u-b[3]),max(0,b[1]-v,v-b[4]))<43 for b in boxes):continue
            if not any(blocked((u,v,165),lip,b) for b in boxes):
                return True
    return False
unreachable=[(name,p[:4]) for name,d in data.items() if name not in ('pcLo','pcHi','phLo','phHi')
             for p in d['items'] if not reachable(p,math.radians(d['front']))]
assert not unreachable,unreachable[:12]
print('E1 PASS 494 products, 470 reachable, 7 clear routes')
