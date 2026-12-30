"""Offline clearance and cover checks against the actual installation shapes."""
import json, math, sys, gzip, hashlib
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
P=D.parents[1]
ROOT=P.parents[2]
RUN=ROOT/'output/porto-renew-29'
sys.dont_write_bytecode=True
sys.path[:0]=[str(RUN/'py'),str(P/'Districts')]
import shapely as s
import plan
from shapely.affinity import rotate

def load(name):return json.loads((D/(name+'.json')).read_bytes())
def geometry(meta):
    for x,y,z,w,d,h in meta['boxes']:
        assert min(w,d,h)>0
        yield s.box(x-w/2,y-d/2,x+w/2,y+d/2),z-h/2,z+h/2
    for key,x,y,z,yaw,a,b,c,collide in meta.get('props',[]):
        if not collide:continue
        w,d,h=(80,135,76) if key.endswith('SM_Table') else (36,36,72)
        yield rotate(s.box(x-a*w/2,y-b*d/2,x+a*w/2,y+b*d/2),yaw),z,z+h*c

def run():
    output={}
    problems=[]
    inventory=json.loads((RUN/'inventory.json').read_bytes())
    l=P/'StreetLinks'
    groups=json.loads(gzip.decompress((l/'groups.json.gz').read_bytes()))
    paths=json.loads(gzip.decompress((l/'paths.json.gz').read_bytes()))
    streets=P/'River/streets.bin'
    with streets.open('rb') as stream:
        roads=np.fromfile(stream,'<f4',int.from_bytes(stream.read(4),'little')*9).reshape(-1,3,3)
    terrain=json.loads((P/'River/terrain.json').read_bytes())
    ground=np.reshape(terrain['positions'],(-1,3))[:,[0,2,1]][np.reshape(terrain['indices'],(-1,3))]
    for site,layout in load('routes').items():
        tav=site=='Tavern'
        idx,number=(253,27) if tav else (360,28)
        a,=[r for r in inventory if r['label']==f'Porto{number}_'+site]
        assert a['scale']==[1,1,1] and number not in plan.SITES
        x,y,z=a['loc']
        yaw=a['yaw']
        def world(u,v):
            i,j=plan.offset(yaw,u/100,v/100)
            return x+i,y+j
        def local(v):
            c,b=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
            return (v-[x,y,z])@np.array([[c,-b,0],[b,c,0],[0,0,1]])*100
        meta=load(site)
        floor=layout['floor']
        shapes=list(geometry(meta))
        blockers=[q for q,low,high in shapes if high>floor+.1 and low<floor+200]
        body=s.union_all(blockers)
        gaps={}
        for name,points in layout['routes'].items():
            line=s.LineString(points)
            gap=line.distance(body)
            if gap<44:
                obs=min(blockers,key=line.distance)
                problems.append((site,name,round(gap,2),obs.bounds))
            gaps[name]=round(gap-42,2)
        anchors=[layout['anchors']['mission'],*layout['anchors']['stock']]
        approach=[round(body.distance(s.Point(p))-42,2) for p in anchors]
        if min(approach)<8:problems.append((site,'anchor',approach))
        # Two team members abreast, 6 cm between the circular capsule footprints.
        pair_margins=[]
        for i,(dx,dy,w) in enumerate(layout['doors']):
            paths_xy=[s.LineString([(dx+t,dy+k) if i else (dx+k,dy+t)
                                    for t in (-120,120)]) for k in (-45,45)]
            assert paths_xy[0].distance(paths_xy[1])>=2*42+6
            margin=min(body.distance(line) for line in paths_xy)-42
            if margin<12:problems.append((site,'paired ingress',i,margin))
            pair_margins.append(round(margin,2))
        for mode in ('cover','open'):
            for start,end,height in layout[mode]:
                ray=s.LineString([start,end])
                hit=any(ray.intersects(q) for q,low,high in shapes if low<floor+height<high)
                if hit!=(mode=='cover'):problems.append((site,mode,start,end))
        rect=(-1049,2,1049,1995) if tav else (-2450,0,1249,1559)
        lot=s.Polygon([world(*v) for v in s.box(*rect).exterior.coords])
        nearby=[s.Polygon(plan.outlines().get(i,r['p'])) for i,r in enumerate(plan.LOTS) if i!=idx and i not in plan.REPLACE]
        gaps_out={'lots':min(lot.distance(q) for q in nearby if not q.is_empty),
            'groups':min(lot.distance(s.box(*r['bounds'])) for r in groups),
            'walks':min(lot.distance(s.LineString([v[:2] for v in r['walk']])) for r in groups+paths),
            'roads':min(s.distance(lot,s.polygons(roads[:,:,:2])))}
        assert min(gaps_out.values())>1.1,gaps_out
        ext=local(ground)
        poly=s.polygons(ext[:,:,:2])
        dz=[]
        for i,(dx,dy,w) in enumerate(layout['doors']):
            for along in (-75,0,75):
                for out in (20,65,112):
                    p=(dx+along,-out) if i==0 else (dx+(out if tav else -out),dy+along)
                    t=ext[np.where(s.intersects(poly,s.Point(p)))[0][0]]
                    k,r,v=np.linalg.solve(np.column_stack((t[:,:2],np.ones(3))),t[:,2])
                    dz.append(float(floor-(k*p[0]+r*p[1]+v)))
        assert min(dz)>-1 and max(dz)<23,dz
        room=s.box(-870,115,1020,1580) if tav else s.box(-2425,33,1225,1535)
        assert math.prod(layout['size'])==room.area
        accessible=room.difference(body.buffer(42))
        regions=[g for g in s.get_parts(accessible)]
        network=max(regions,key=lambda g:g.area)
        for point in anchors:
            if not network.contains(s.Point(point)):problems.append((site,'isolated',point))
        assert not any(row['lot']==idx for row in json.loads(gzip.decompress((l/'fronts.json.gz').read_bytes())))
        for path in meta['materials'].values():assert (ROOT/'Content'/(path[6:]+'.uasset')).exists()
        output[site]=dict(footprint_m2=room.area/10000,connected_player_center_m2=round(network.area/10000,2),
                          capsule_margin_cm=gaps,other_gaps_m={k:round(v,2) for k,v in gaps_out.items()},
                          two_player_door_margins_cm=pair_margins,interaction_margins_cm=approach,
                          largest_step_cm=round(max(dz),2),lights=len(meta['lights']),triangle_counts=meta['triangles'],
                          cover_rays=len(layout['cover']),open_rays=len(layout['open']),
                          entry_points_m=[world(*row[:2]) for row in layout['doors']])
    if problems:raise AssertionError(problems)
    output['map_sha256']=hashlib.sha256((ROOT/'Content/Pryors/Maps/PortoGaia.umap').read_bytes()).hexdigest()
    return output
if __name__=='__main__':print(json.dumps(run(),indent=2))

