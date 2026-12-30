"""Run geometric checks against the packed export and report the third-person space."""
import json
from pathlib import Path
import math
import sys
import numpy as np

sys.dont_write_bytecode = True
from walk import (CITY, HERE, OUT, R, sx, sy, sz, geo, scale, tables, deck, turns, bays, solid, floor, routes,
                  xy, objective, lines, hall, world, plan, plan_links, lot, angle, cx, cy, base)

def band(low, high):
    return geo.union_all([q for role,q,b,t in solid if b-deck<high and t-deck>low])

body = band(0,1.92)
inside = floor.difference(body)
safe = inside.buffer(-R,quad_segs=64)
islands = sorted(geo.get_parts(safe), key=lambda q:q.area, reverse=True)
assert sum(q.area for q in islands[1:]) < .02
arena = islands[0]
result = dict(floor=floor.area,unobstructed=inside.area,reachable=arena.area,
              old=834.79559885,growth=arena.area/834.79559885,
              routes=[round(l.length,3) for l in lines[:len(routes)]])
assert arena.contains(xy(objective))
assert arena.area > 1.8*result['old']
# Fixed lens at horizontal aim. Repeat both shoulders at every degree.
camera = band(1.46,1.86)
yaw = np.radians(np.arange(360))
forward = np.stack([np.cos(yaw),np.sin(yaw)],axis=1)
def framing(pt):
    pt = np.asarray(pt[:2])
    outcomes = []
    for d,w in [(1.95,.62),(.9,.64)]:
        for side in (-1,1):
            offset = forward[:,::-1]*[-1,1]*side*w
            pts = np.stack([np.broadcast_to(pt,offset.shape),pt+offset,
                            pt+offset-forward*d,np.broadcast_to(pt,offset.shape)],axis=1)
            lengths = geo.distance(geo.linestrings(pts),camera)
            outcomes.append(int((lengths>.14).sum()))
    assert arena.contains(xy(pt))
    return dict(pos=pt.tolist(),radius=round(xy(pt).distance(inside.boundary)-R,3),clear=outcomes)

result['loot'] = [framing(pt[:2]+axis) for pt,axis in zip(tables,[(1.08,0),(0,1.08),(-1.08,0)])]
result['mission'] = framing(objective)
result['retreat'] = framing(objective[:2]-[0,1.105])
pivots = [(0,3.8),(0,-5.2),(0,-21.6),(0,-25.5)]
for sign in (-1,1):
    pivots.extend([(sign*x,y) for x,y in [(12.084,-1.65),(19,-1.65),(21.2,5.45),(12.084,4.615),
                                        (19,-8.5),(7.7,-10.7),(7.7,-14.5),(12.084,-22.2),
                                        (19,-22.2),(19,-29.1)]])
result['pivots'] = [framing(p) for p in pivots]
result['clear_turns'] = sum(min(p['clear'])==360 for p in result['pivots'])
assert result['clear_turns'] >= 16
assert min(q['clear'][2] for q in result['loot'])==360
assert min(result['mission']['clear'][2:])==360
# Check the actual geometric rays. Each side compares two opposing rows,
# with a 42 cm margin between the sample centre and each timber jamb.
result['sight'] = []
for height in (1.20,1.43,1.60,1.64):
    mask = band(height,height)
    endpoints = []
    for y in (-1.27,-17.09):
        a = np.array([(-18.15*sx,y*sy+delta) for delta in np.linspace(-1.08,1.08,91)])
        b = a*[-1,1]
        endpoints.extend([a,b])
        grid = np.stack([np.repeat(a,len(b),axis=0),np.tile(b,(len(a),1))],axis=1)
        crossing = int(np.sum(geo.disjoint(geo.linestrings(grid),mask)))
        shots = np.vstack([a,b])
        targets = np.stack([shots,np.broadcast_to(objective[:2],shots.shape)],axis=1)
        exposed = int(np.sum(geo.disjoint(geo.linestrings(targets),mask)))
        result['sight'].append([height,y,crossing,exposed])
    print('SIGHT',result['sight'][-2:])
print('METRICS',json.dumps(result,default=float))
# District perimeter, checks against all lot outlines and road faces.
worldfoot = geo.Polygon([world(x,y) for x,y in ((-27.64,-33.28),(27.64,-33.28),(27.64,10.94),(-27.64,10.94))])
outlines=plan.outlines()
gaps=[]
for i,row in enumerate(plan.LOTS):
    pts=outlines.get(i,row['p'])
    if i!=lot and pts:
        gaps.append((worldfoot.distance(geo.Polygon(pts)),i))
result['nearest_lot']=min(gaps)
assert min(gaps)[0]>2.0
with (CITY/'River/streets.bin').open('rb') as f:
    road=np.fromfile(f,'<f4',int.from_bytes(f.read(4),'little')*9).reshape(-1,3,3)
    close=road[np.linalg.norm(road[:,:,:2].mean(1)-[cx,cy],axis=1)<85]
    result['road_gap']=float(geo.distance(geo.polygons(close[:,:,:2]),worldfoot).min())
    assert result['road_gap']>1
# Existing station_walk links remain at the same pose. Test two potential
# continuations on the old cobbles. No new paving is required to pass.
from station_walk import WEST,EAST,EXIT
pts = []
for s,u in ((-1,WEST),(1,EAST)):
    link = geo.LineString([(u,EXIT),(u,-17.09*sy),(s*16.4*sx,-17.09*sy)])
    assert link.distance(body)>R
    pts.extend([world(*link.interpolate(i*.1).coords[0]) for i in range(math.ceil(link.length*10)+1)])
terrain=plan_links.Ground().sample(pts)
assert terrain is not None and np.max(np.abs(terrain-base))<.005
result['side_link_samples']=len(pts)
print('FIT',result['nearest_lot'],result['road_gap'],len(pts))
(OUT/'combat.json').write_text(json.dumps(result,indent=2,default=float)+'\n',encoding='utf8')
