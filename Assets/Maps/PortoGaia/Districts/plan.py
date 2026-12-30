"""Centres, physical scales and exclusions for the last Porto scenery pass.
All layout dimensions in metres. The source lot table retains its stable indices.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE.parent/'River/layout.json').read_bytes())
LOTS = DATA['buildings']
REPLACE = (213,214,217,218,219,227,228,230,231,454,477,485)
REPLACE += (221,222,223,224,225,480,481,486,385,386,387,388)
# World pivots in metres and degrees. Preserve the authored floor offset above
# the pavement separately from the district orientation.
MOVED = {11:(354.36,-648.88,45.,-2.06),13:(-107.,-713.5,45.,172.22)}
STADIUM = (488.,-541.,45.05,-33.)
STADIUM_RADII = (33.,39.)
MUSIC = (148.369,608.356,45.,91.76783)
JUNCTION = (9.,-602.,45.)
# Original frontage lot, local width, depth and elevation factors, shift along
# and across the parcel. The north terrace of Serra do Pilar stays on its slope.
SITES = {
    2: (295,1.,1.,1.30,0.,0.),
    3: (236,1.14,1.12,1.44,0.,1.05),
    4: (453,1.30,1.30,1.36,5.,-1.6),
    5: (476,1.59,1.30,1.29,11.,-.6),
    9: (422,1.12,1.20,1.29,1.,0.),
    10:(229,2.24,2.14,1.72,0.,-10.),
    11:(475,1.0,2.4,1.55,0.,-11.8),
    12:(288,1.14,1.16,1.28,0.,1.),
    13:(237,1.08,1.22,1.27,.28,-.35),
    14:(357,1.23,1.26,1.32,0.,-1.),
    18:(81,1.045,1.045,1.045,0.,0.),
    22:(241,2.,1.75,1.32,0.,0.),
}


def offset(angle,x,y):
    a=math.radians(angle)
    return math.cos(a)*x-math.sin(a)*y, math.sin(a)*x+math.cos(a)*y


def axes(lot):
    a,b,c=LOTS[lot]['p'][:3]
    yaw=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    return (a[0]+c[0])/2,(a[1]+c[1])/2,yaw


def footprint(site):
    lot,sx,sy,sz,dx,dy=SITES[site]
    x,y,a=axes(lot)
    p,q,r=LOTS[lot]['p'][:3]
    w,h=math.dist(p,q),math.dist(q,r)
    if site in MOVED:
        x,y,_,a=MOVED[site]
        dx=dy=0.
    if site==11:
        w,h=34./sx,48./sy
    if site==4:
        w,h=26.,19.5
    if site==5:
        # Preserve the three street entrances and reserve the deeper rear hall.
        w,h=56./sx,45./sy
        dy-=11.5
    if site==14:
        w,h=26.5,13.2
        dx-=.5
        dy+=3.4
    if site==22:
        x,y,_,a=MUSIC
        w,h=19.7,29.7
    pts=[]
    for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
        u,v=offset(a,dx+i*w*sx/2,dy+j*h*sy/2)
        pts.append([round(x+u,4),round(y+v,4)])
    return pts


def outlines():
    data={i:[] for i in (*REPLACE,241)}
    for site,(lot,*_) in SITES.items():
        data[386 if site==22 else lot]=footprint(site)
    return data


def stadium_point(x,y):
    a,b,z,yaw=STADIUM
    u,v=offset(yaw,x,y)
    return a+u,b+v
