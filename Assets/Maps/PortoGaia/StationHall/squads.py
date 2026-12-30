"""Two players abreast on the same flank, with both possible table sites in the wings occupied."""
import sys
import json
import numpy as np
from itertools import combinations
sys.dont_write_bytecode=True
from walk import geo,scale,deck,R,sx,sy,OUT,solid,lines,routes

lanes=[]
doors=[]
offset=.55
for x in (-7.6,-2.8,2.8,7.6):
    for lateral in (-offset,offset):
        lanes.append(geo.LineString([(x*sx+lateral,k*sy) for k in (3.55,-22.62)]))
for x in (-7.6,0,7.6):
    for lateral in (-offset,offset):
        doors.append(geo.LineString([(x*sx+lateral,k*sy) for k in (7.30,3.55)]))
for y in (-1.27,-17.09):
    for s in (-1,1):
        for lateral in (-offset,offset):
            doors.append(geo.LineString([(s*k*sx,y*sy+lateral) for k in (18.15,12.)]))
obstacles=geo.union_all([shape for role,shape,b,t in solid if b < deck+2.08 and t > deck+.003])
report={'abreast':2,'runs':len(lanes),'door_probes':len(doors),'run_length':lanes[0].length,
        'sweeps':sum(len(p)-1 for p in routes)}
for key,segments in [('lanes',lanes),('thresholds',doors)]:
    path=geo.union_all(segments)
    gap=path.distance(obstacles)-R
    apart=min(a.distance(b)-2*R for a,b in combinations(segments,2))
    print(key,gap,apart)
    assert gap>0 and apart>0
    visual=[]
    for lod in range(3):
        data=np.load(OUT/f'triangles{lod}.npy')*scale
        pick=(data[:,:,2].max(1)>deck+.003)&(data[:,:,2].min(1)<deck+2.08)
        hull=geo.convex_hull(geo.multipoints(data[pick,:,:2]))
        clearance=float(geo.distance(hull,path).min()-R)
        assert clearance>0,(lod,key,clearance)
        visual.append(clearance)
    report[key]=dict(collision_gap=gap,player_gap=apart,visual_gap=visual)
print(json.dumps(report,indent=2))
(OUT/'squads.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
