"""Porto V3 shared frontage layout. Dimensions in metres, local fronts face +Y."""
from pathlib import Path

from math import atan2, cos, sin, dist, degrees
from collections import defaultdict
import json
DOORS=json.loads(Path(__file__).with_name("doors.json").read_text())

# Ordered by the original bay traversal. Each foot is 75 mm below the
# minimum terrain height under the full plinth. The top stays at the eaves.
CELLARS={int(k):v for k,v in json.loads(Path(__file__).with_name("cellar-grade.json").read_bytes()).items()}

TOWN='/Game/Pryors/Art/Town/MI_Town_'
FOZ='/Game/Pryors/Art/Foz/'

# These gameplay subsystems replace the original HISM batches on world start.
# Keep C1 out of game.json reservations because the cafe uses the source roof.
RUNTIME_SITES={
    15:"Cafe", 40:"N1", 50:"Electronics", 154:"T2", 210:"W1",
    340:"Gallery", 356:"RibeiraMarket", 365:"J2", 402:"D2", 431:"F2",
    492:"D1", 509:"W2", 555:"HotelT3",
}

def active_lots(bodies,reserved):
    return set(bodies).difference(reserved,RUNTIME_SITES)

# Exclude the dedicated shells and removed district footprints even during
# intermediate rebuilds, before the district and runtime replacements run.
SPECIAL={39,79,81,88,90,*range(213,220),*range(221,226),*range(227,232),
         236,237,241,253,260,262,288,295,357,360,*range(385,389),422,453,
         454,458,459,464,*range(467,473),474,475,476,477,480,481,485,486}
PAINTED=active_lots({int(k.split('/')[0]) for k in DOORS},
                    json.loads((Path(__file__).parent.parent/'game.json').read_bytes())['reserved'])-SPECIAL

def parts(i,b):
    a,c,e=b['p'][:3]
    x,y=[(p+q)/2 for p,q in zip(a,e)]
    theta=atan2(c[1]-a[1],c[0]-a[0])
    w,d=dist(a,c),dist(c,e)
    base=b['base']
    top=base+3.35*b['floors']+.55
    low=b['low']-1
    cellar='cellar' in b['name'].lower()
    feet=iter(CELLARS.get(i,{}).get("feet",()))
    # Preserve the non-colliding footprint used by StreetLinks and the removal
    # passes. The uninterrupted plaster cube already extends a metre below grade.
    cap=low+.15 if i in PAINTED else base+.69
    yield 'Stone_granite',(x,y,(low+cap)/2,w+.09,d+.09,cap-low,degrees(theta))
    yield 'Gable',(x,y,top,d,w,1.3,degrees(theta)+90)
    yield 'Trim_cloud',(x,y,top-.24,w+.28,d+.28,.23,degrees(theta))
    for side in range(4):
        angle=theta+side*1.5707963267948966
        span,depth=(d,w) if side%2 else (w,d)
        def put(name,u,h,sx=1,sy=.55,sz=1,offset=.025):
            v=depth/2+offset
            return name,(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),base+h,sx,sy,sz,degrees(angle))
        bays=max(1,int(span/(5.4 if cellar else 4.1 if side%2==0 else 6.2)))
        stride=span/bays
        entry,drop=DOORS.get(f"{i}/{side}",(-1,0))
        for j in range(bays):
            u=(j+.5)*stride-span/2
            if side%2 and (j!=bays//2 or cellar): continue
            if cellar and j%2==0:
                foot=next(feet) if i in CELLARS else base
                yield put('Pier',u-stride/2+.24,foot-base,1,1,(base+6.98-foot)/6.98,.05)
            if not cellar and base-low>4.5 and j!=entry and j%2==0:
                yield put('Vent',u,-1.62,1,.85,1,.05)
            for k in range(b['floors']):
                if k==0 and j==entry and side%2==0:
                    yield put('Door0',u,drop,1.3 if cellar else 1,.63,1,.05)
                    continue
                if cellar and k==0:
                    yield put('Vent',u,1.6,1.32,.9,1.24,.05)
                    continue
                if cellar and k>0:
                    yield put('Window1',u,k*3.35+.85,1.12,.6,.87)
                    continue
                if side%2 and k==0:continue
                # Stable per opening, independent of placement order or nearby replacements.
                key=((i+1)*73856093 ^ (side+1)*19349663 ^ (j+1)*83492791 ^ (k+1)*2654435761) & 0xffffffff
                key=((key ^ (key>>16))*0x45d9f3b) & 0xffffffff
                key=(key ^ (key>>16))%100
                balcony=not cellar and entry>=0 and not side%2 and k==1 and (j-entry)%4==0 and i%3!=0
                kind=('Window3' if key<10 else 'Window0' if key<23 else 'Window4' if key<31
                      else 'Window5' if key<39 else 'Window2' if key<65 else 'Window1')
                if balcony:
                    yield put('Balcony',u,k*3.35+.1,.82,.92,1,0)
                    kind='Window1'
                yield put(kind,u,k*3.35+(.29 if balcony else .87),1,.53,1.29 if balcony else 1)
