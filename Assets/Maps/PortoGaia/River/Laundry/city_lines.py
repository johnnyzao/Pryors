"""Stable street-facing clothesline schedule. Coordinates in metres."""
import json
import math
import random
from collections import Counter
from laundry import RIVER, SITES, anchors, facades

EXCLUDED = {1,6,20,39,41,79,81,215,216,229,237,241,253,288,295,357,360,
            422,453,458,459,464, *range(467,477)}
RAIL = ('LaundryDenim','LaundryBath','LaundryEstiva')
WALL = ('LaundryBriefs','LaundrySparse','LaundryPegs','LaundryLinen',
        'LaundryMouzinho','LaundryMiragaia')
NEW = set(RAIL+WALL)-{v[2] for v in SITES.values()}
PLAN = RIVER/'Laundry/streets.json'


def candidates():
    data = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))
    reserved = json.loads((RIVER/'game.json').read_text(encoding='utf8'))['reserved']
    lots = {int(key.split('/')[0]) for key in facades.DOORS}
    for lot in sorted(facades.active_lots(lots,reserved)-EXCLUDED-set(SITES)):
        b = data['buildings'][lot]
        if b['kind']!='scenery' or 'cellar' in b['name'].lower() or b['interior']:
            continue
        a,end,c = b['p'][:3]
        centre = tuple((v+w)/2 for v,w in zip(a,c))
        x,y = centre
        if (-210<x<230 and 0<y<420) or (-110<x<110 and -340<y<0):
            continue
        angle = math.atan2(end[1]-a[1],end[0]-a[0])
        region = 'Gaia' if y>0 else 'River' if y>-370 or x<-360 else 'Centre'
        for kind,t in facades.parts(lot,b):
            px,py,z,_,_,_,yaw = t
            if abs(yaw-math.degrees(angle))>.001 or kind not in ('Window1','Balcony'):
                continue
            floor = int((z-b['base'])/3.35+.001)
            if not 1<=floor<=3 or z-b['base']<3.45-.001:
                continue
            if kind=='Window1' and abs(t[5]-1)>.001:
                continue
            off = .025 if kind=='Window1' else 0
            target = px+off*math.sin(angle),py-off*math.cos(angle),z,yaw
            yield region,lot,floor,centre,kind,t,target


def draft():
    rng = random.Random(29075)
    options = list(candidates())
    rng.shuffle(options)
    taken = {lot:(model,target) for lot,model,_,_,_,target in anchors()}
    rows = []
    for area,count in [('River',25),('Centre',22),('Gaia',25)]:
        for i in range(count):
            rail = i%3==0
            floor = 1 if rail else (1,2,3,1,2)[i%5]
            choices = list(RAIL if rail else WALL)
            rng.shuffle(choices)
            choices.sort(key=lambda m:sum(v[0]==m for v in taken.values())*(2 if m=='LaundryPegs' else 1))
            for region,lot,k,centre,kind,t,p in options:
                if region!=area or lot in taken or (kind=='Balcony')!=rail or floor!=k:
                    continue
                close = [(m,math.dist(p[:2],q[:2])) for m,q in taken.values()]
                if min(d for _,d in close)<23:
                    continue
                model = next((m for m in choices if all(d>85 or n!=m for n,d in close)),None)
                if model:
                    rows.append([lot,model,k,area,round(p[0],3),round(p[1],3)])
                    taken[lot]=model,p
                    break
            else:
                raise ValueError((area,i,floor,rail))
    # Keep both approach corridors clear without reshuffling the reviewed streets.
    rows = [r for r in sorted(rows) if r[0] not in (89,273)]
    PLAN.write_text('[\n'+',\n'.join('  '+json.dumps(r) for r in rows)+'\n]\n',encoding='utf8')


def extra():
    by_lot = {row[0]:row for row in json.loads(PLAN.read_text())}
    for region,lot,floor,centre,kind,t,p in candidates():
        if lot not in by_lot:
            continue
        _,model,k,area,x,y = by_lot[lot]
        if floor==k and area==region and math.dist(p[:2],(x,y))<.002 and model in (RAIL if kind=='Balcony' else WALL):
            yield lot,model,centre,kind,t,p


if __name__=='__main__':
    draft()
    rows=list(extra())
    assert len(rows)==len(set(r[0] for r in rows))==70
    print(Counter(r[1] for r in rows))
    print([r[0] for r in rows])
