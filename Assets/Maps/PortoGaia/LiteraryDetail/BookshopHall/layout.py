"""Fitted metres, X relative to the ornate central bay. Forward (+Y) faces the street."""
from pathlib import Path
from math import sin,pi
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
BASE=ROOT/'Assets/Environments/Porto11'
PG=ROOT/'Assets/Maps/PortoGaia'
SCALE=(1.,2.4,1.55)
SX,SY,SZ=SCALE
WIDTH,DEPTH=32.9,46.9
CX=-2.125*SX
L,R=-WIDTH/2-CX,WIDTH/2-CX
FRONT,BACK=23.23,-22.79
DECK=4.8
RISE=DECK/28
RUN=.36
TOP=6.9
LAND=TOP-14*RUN
END=LAND-2.85
CUT=END-5.0
OPEN=4.67
SIDE=4.53
STAIR=2.55
HALF=14*RUN
SIDE_BAYS=[(L+SIDE,-1),(R-SIDE,1)]
REAR_DOORS=(-6.,6.)
FRONT_CROSS,REAR_CROSS=9.52,-7.66
MISSION=(1.32,-17.35,0.)
LOOT=[(-9.65,14.4,0.,90),(12.32,14.9,0.,90),(-9.65,-14.5,0.,90),(11.55,-13.6,0.,0)]
NAME='SM_BookshopHall'

def local(p):
    x,y,z,*more=p
    return [round((x+CX)/SX,6),round(y/SY,6),round(z/SZ,6),*more]

def physical(p):
    x,y,z,*more=p
    return [round(x*SX-CX,6),round(y*SY,6),round(z*SZ,6),*more]

def tread(branch,i):
    u=(i+.5)/14
    if branch:
        return (branch*(2.92+.19*sin(pi*u)),LAND+RUN*(i+.5),(15+i)*RISE,2.44)
    return (0.,TOP-RUN*(i+.5),(i+1)*RISE,2.76+.38*(1-u)**3)

def side_step(x,s,i):
    return (x,s*(-HALF+RUN*(i+.5)),(i+1)*RISE,STAIR)

def circuit(z):
    return [(-5.95,FRONT_CROSS,z),(-5.95,REAR_CROSS,z),(5.95,REAR_CROSS,z),
            (5.95,FRONT_CROSS,z),(-5.95,FRONT_CROSS,z)]

def routes():
    # Keep the street approach, both side stairs and all rear exits independent.
    points={'threshold':[(0.,FRONT+1.63,0.),(0.,FRONT_CROSS,0.)],
            'lower_ring':circuit(0.),'upper_ring':circuit(DECK),
            'mission':[(-5.95,-17.35,0.),MISSION,(5.95,-17.35,0.)]}
    for s in (-1,1):
        steps=[tread(0,i)[:3] for i in range(14)]
        branch=[tread(s,i)[:3] for i in range(14)]
        points['grand_'+str(s)]=[(0.,FRONT_CROSS,0.),(0.,TOP+.18,0.),*steps,
            (0.,LAND-.18,DECK/2),(0.,LAND-1.42,DECK/2),
            (s*2.92,LAND-1.42,DECK/2),(s*2.92,LAND-.18,DECK/2),*branch,
            (s*2.92,TOP+.18,DECK),(s*2.92,FRONT_CROSS,DECK),(s*5.95,FRONT_CROSS,DECK)]
        points['to_back_'+str(s)]=[(0.,FRONT_CROSS,0.),(s*5.95,FRONT_CROSS,0.),
            (s*5.95,REAR_CROSS,0.),(s*6.,BACK-1.1,0.)]
    for x,s in SIDE_BAYS:
        a,b=(-HALF-1.7)*s,(HALF+1.7)*s
        y0,y1=(REAR_CROSS,FRONT_CROSS) if s==1 else (FRONT_CROSS,REAR_CROSS)
        points['stairs_'+str(s)]=[(s*5.95,y0,0.),(x,y0,0.),(x,a,0.),(x,s*(-HALF-.18),0.),
             *[side_step(x,s,i)[:3] for i in range(28)],(x,s*(HALF+.18),DECK),
             (x,b,DECK),(x,y1,DECK),(s*5.95,y1,DECK)]
        for z in (0.,DECK):
            xx=x+s*2.56
            points['outer_'+str(s)+'_'+str(z)]=[(s*5.95,FRONT_CROSS,z),(xx,FRONT_CROSS,z),
                 (xx,REAR_CROSS,z),(s*5.95,REAR_CROSS,z)]
        for z in (0.,DECK):
            for e in (-1,1):
                inner=FRONT_CROSS if e==1 else REAR_CROSS
                points[f'wing_{s}_{e}_{int(z)}']=[(s*5.95,inner,z),(s*5.95,19.7*e,z),
                       (xx,19.7*e,z),(xx,inner,z)]
    for z in (0.,DECK):
        points[f'rear_{int(z)}']=[(-5.95,-17.35,z),(5.95,-17.35,z)]
        points[f'front_{int(z)}']=[(-5.95,18.,z),(5.95,18.,z)]
    for i,(x,y,z,angle) in enumerate(LOOT):
        px,py=(x,y-1.08*(1 if y>0 else -1)) if angle else (x-1.08,y)
        side=1 if px>0 else -1
        points[f'loot_{i}']=[(5.95*side,py,0.),(px,py,0.)]
    return points

def spec():
    paths=routes()
    cover=[((-5.,12.12,1.52),(-1.5,12.12,1.52)),((5.,14.02,1.52),(1.5,14.02,1.52)),
           ((-5.,-13.35,1.52),(-1.35,-13.35,1.52)),((5.,-11.63,1.52),(1.35,-11.63,1.52)),
           ((8.,3.15,DECK+1.55),(10.7,3.15,DECK+1.55)),
           ((0.,-13.8,.85),(0.,-17.35,.85))]
    return dict(mission=local(MISSION),loot=[local(p) for p in LOOT],names=list(paths),
                cover=[[local(u),local(v)] for u,v in cover],
                routes=[[local(q) for q in route] for route in paths.values()])

if __name__=='__main__':
    import json
    print(json.dumps(spec(),indent=2))
