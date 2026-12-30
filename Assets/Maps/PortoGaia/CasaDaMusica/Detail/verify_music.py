"""Run from the root with python -B. No editor import, asset writes or live map edits."""
import gzip
import hashlib
import json
import math
from pathlib import Path
import runpy
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fit_music import ROOT, HOST, FIT
from gallery_music import circuits, lift
plan = runpy.run_path(str(ROOT/'Assets/Maps/PortoGaia/Districts/plan.py'))
assert plan['SITES'][22][1:4] == FIT
FIT = np.array(FIT)
assert hashlib.sha256(HOST.read_bytes()).hexdigest() == '45e0b4b117026657747036c68d2778fcbd5e29c3f773ae79462bfca6f9441440'
BASE, OLD_BOXES = json.loads(gzip.decompress(HOST.read_bytes()))
HALL, BOXES, SLOPES = json.loads(gzip.decompress((HERE/'MusicHall.json.gz').read_bytes()))
DETAIL = json.loads(gzip.decompress((HERE/'MusicDetail.json.gz').read_bytes()))
CONTACTS = json.loads((HERE/'interior.json').read_bytes())
LIGHTS = json.loads((HERE/'lights.json').read_bytes())
BOX = np.array(BOXES)/100*np.tile(FIT,2)
RADIUS, HALF = .42,.96
assert BOXES[:len(OLD_BOXES)-12] == OLD_BOXES[12:]
assert (BOX[:,3:]>BOX[:,:3]).all() and not SLOPES
assert len(HALL)==len(BASE)==len(DETAIL)==3
assert len(CONTACTS['routes'])>=2 and len(CONTACTS['loot'])>=3


def rows(mapping):
    return np.concatenate([np.asarray(data).reshape(-1,3,8) for data in mapping.values()])


def bounds(pts):
    return np.hstack((pts.min(axis=1),pts.max(axis=1)))


def mesh(row):
    spans = dict(Concrete=3.,stone=.8,steel=1.,lamp=1.,glass=1.6,pane=1.,wood=1.2,tube=1.)
    count = 0
    for key,buf in row.items():
        data = np.asarray(buf).reshape(-1,3,8)
        assert np.isfinite(data).all() and len(data)
        xyz,normals,uv = data[:,:,:3],data[:,:,3:6],data[:,:,6:]
        edge = xyz[:,1:]-xyz[:,:1]
        normal = np.cross(edge[:,0],edge[:,1])
        area = np.linalg.norm(normal,axis=1)
        assert area.min()>.01 and np.min((normal[:,None,:]*normals).sum(axis=2)/area[:,None])>.999, key
        a = np.linalg.norm(np.cross(edge[:,0]*FIT/100,edge[:,1]*FIT/100),axis=1)
        u = np.abs(np.linalg.det(uv[:,1:]-uv[:,:1]))*spans[key]**2
        if key=='wood':
            u *= .5
        assert np.allclose(a,u,rtol=.009,atol=1.e-7), (key,(u/a).min(),(u/a).max())
        count += len(data)
    return count


def floor_at(p):
    ok = np.all((BOX[:,:2]-1e-6 <= p[:2]) & (BOX[:,3:5]+1e-6 >= p[:2]),axis=1)
    heights = BOX[ok & (BOX[:,5] <= p[2]+.235),5]
    assert len(heights) and abs(max(heights)-p[2]) < .232, ('missing step',p)
    return max(heights)


def capsule(p,solids,step=False):
    """Sweep a vertical segment dilated by 42 cm. Rise onto a step before advancing."""
    dx = np.maximum(0,np.maximum(solids[:,:2]-p[:2],p[:2]-solids[:,3:5]))
    d2 = np.sum(dx**2,axis=1)
    foot = p[2]
    if step:
        # Advance at the higher step when the leading edge reaches a riser.
        heel = solids[(d2<=RADIUS**2) & (solids[:,5]<=foot+.21),5]
        if len(heel):
            foot = max(foot,max(heel))
    dz = np.maximum(0,np.maximum(foot+RADIUS-solids[:,5],solids[:,2]-foot-2*HALF+RADIUS))
    blocked = d2 + dz**2 < (RADIUS-1e-5)**2
    assert not blocked.any(), ('blocked',p,solids[blocked])
    return foot


def path(route,solid,ground=True):
    points = np.array(route)*FIT
    count,highest = 0,0.
    previous = None
    for a,b in zip(points,points[1:]):
        n = math.ceil(np.linalg.norm(a-b)/.045)
        for t in range(int(previous is not None),n+1):
            p = a+(b-a)*t/n
            h = floor_at(p) if ground else p[2]
            if t==n or t==0:
                assert abs(h-p[2])<.0001, ('point not on floor',p,h)
            if previous is not None:
                highest = max(highest,abs(previous-h))
            p[2]=h
            capsule(p,solid,True)
            previous=h
            count+=1
    assert highest<.21,highest
    return count,round(float(highest),6)


def district_sweep(route,solid):
    """Reproduce Districts/interiors.py sample intervals and centre height."""
    points = np.array(route)*FIT
    previous = None
    sweeps = 0
    for a,b in zip(points,points[1:]):
        n = math.ceil(np.linalg.norm(b-a)/.13)
        for i in range(int(previous is not None),n+1):
            point = a+(b-a)*i/n
            point[2] = floor_at(point)
            if previous is not None:
                # The segment's whole swept rectangle is conservative at corners.
                hi = max(previous[2],point[2])+1.11-HALF
                span = solid.copy()
                span[:,:2] -= abs(point[:2]-previous[:2])*.5
                span[:,3:5] += abs(point[:2]-previous[:2])*.5
                midpoint = (point+previous)*.5
                midpoint[2] = hi
                capsule(midpoint,span)
                sweeps += 1
            previous = point
    return sweeps


def check():
    reports,extra = [],[]
    for i,(before,base,detail) in enumerate(zip(BASE,HALL,DETAIL)):
        assert list(base)==list(before)
        reports.append([mesh(base),mesh(detail)])
        xyz = rows(detail)[:,:,:3]/100
        x,y,z = xyz.reshape(-1,3).T
        assert abs(x).max()<9.236 and y.min()>-6.65 and y.max()<12.57 and z.min()>.025
        assert np.all(z<lift(12.2)+2.18*x*.4/9.03+.001), 'detail above the raking crown'
        # No added part may enter the original landing, treads or guard boxes.
        shapes = bounds(xyz*FIT)
        for box in BOX[1:len(OLD_BOXES)-12]:
            overlap = np.all((shapes[:,3:]>box[:3]+.0001) & (shapes[:,:3]<box[3:]-.0001),axis=1)
            assert not overlap.any(), ('stair overlap',i,box,shapes[overlap][:2])
        spa = rows(base)[:,:,:3]/100
        # The side and end portals are actually cut through every visual level.
        aabbs = bounds(spa*FIT)
        for l,r,y,low,high in ((-2.04,1.39,-6.40,1.865,4.39),(-1.45,1.45,10.60,.03,2.63)):
            lo,hi = np.array((l,y-.12,low))*FIT,np.array((r,y+.12,high))*FIT
            for boxes in (aabbs,shapes,BOX):
                mask = np.all((boxes[:,3:]>lo)&(boxes[:,:3]<hi),axis=1)
                assert not mask.any(), ('sealed entrance',i,boxes[mask][:2])
        # Every light must sit below a matching physical diffuser.
        tubes = bounds(np.array(detail['tube']).reshape(-1,3,8)[:,:,:3]/100)
        for point in LIGHTS:
            p = np.array(point)
            hits = (tubes[:,:2]<=p[:2]).all(axis=1)&(tubes[:,3:5]>=p[:2]).all(axis=1)
            assert hits.any() and abs(tubes[hits,2].min()-p[2]-.136)<.0001, point
            for boxes in (shapes,aabbs):
                assert not ((boxes[:,:3]<p*FIT+.07)&(boxes[:,3:]>p*FIT-.07)).all(axis=1).any(),point
        extra.extend(shapes)
    assert all(a>b>c for a,b,c in zip(*reports))
    # Add the visual fittings as conservative bounds, including the handrails.
    all_boxes = np.vstack((BOX,np.array(extra)))
    tables = []
    for pos in CONTACTS['loot']:
        p = np.array(pos[:3])*FIT
        assert abs(floor_at(p)-p[2]) < .0001
        table = np.r_[p-[.46,.74,0],p+[.46,.74,1.20]]
        for x in (-.36,.36):
            for y in (-.62,.62):
                assert abs(floor_at(p+[x,y,0.])-p[2])<.0001
        for x in (table[0],table[3]):
            for y in (table[1],table[4]):
                assert abs(floor_at([x,y,p[2]])-p[2])<.0001
        assert not ((all_boxes[:,:3]<table[3:]) & (all_boxes[:,3:]>table[:3]+.0001)).all(axis=1).any(),pos
        tables.append(table)
    # Test every alternative at once, more restrictive than one active table.
    solids=np.vstack((all_boxes,tables))
    indoor = solids[solids[:,2]<5.5]
    # Broad sheets of horizontal trim are only mm above their walkable substrate.
    mission = np.array(CONTACTS['mission'])*FIT
    assert abs(floor_at(mission)-mission[2]) < .0001
    capsule(mission,indoor)
    walks = [path(route,indoor) for route in CONTACTS['routes']]
    sweeps = [district_sweep(route,BOX) for route in CONTACTS['routes']]
    for side in (-1,1):
        path([[side*3.0,2.78,GROUND],CONTACTS['mission']],indoor)
    for table in tables:
        centre = (table[:3]+table[3:])/2
        assert np.linalg.norm(centre[:2]-mission[:2]) > 1.35
        centre[0] -= math.copysign(1.08,centre[0])
        centre[2] = table[2]
        assert abs(floor_at(centre)-centre[2])<.0001
        capsule(centre,indoor)
    # The outer guard and the original city access polyline stay outside the new work.
    outside = path([(11.,12.5,0),(11.,-16.,0),(0,-16.,0)],solids,False)
    # Districts/access keeps the original 12-step street approach.
    approach = [[0,-12.5,GROUND]]
    for i in range(12):
        approach.append([0,-11.94+.31*(i+.5),GROUND+(1.86-GROUND)*(i+1)/12])
    approach.extend([[0,-8.,1.86],[0,-6.8,1.86]])
    stairs = path(approach,indoor)
    heights = []
    for y,z in [(-6.40,1.86),(10.60,GROUND)]:
        above = BOX[(BOX[:,0]<0)&(BOX[:,3]>0)&(BOX[:,1]<=y*FIT[1]+1e-6)&
                    (BOX[:,4]>=y*FIT[1]-1e-6)&(BOX[:,2]>z*FIT[2])]
        clearance = min(above[:,2])-z*FIT[2]
        assert clearance>=3.3
        heights.append(round(float(clearance),5))
    balcony = [path(route,solids) for route in circuits()]
    upper_sweeps = [district_sweep(route,BOX) for route in circuits()]
    return dict(gallery=balcony,gallery_sweeps=upper_sweeps,levels=reports,boxes=len(BOXES),inclined=len(SLOPES),routes=walks,external=outside,
                tables=len(tables),mission=True,lights=len(LIGHTS),scale=FIT.tolist(),district_sweeps=sweeps,
                capsule_metres=[RADIUS,HALF],threshold_clearance_m=heights,approach=stairs)


GROUND = .025
if __name__ == '__main__':
    print(json.dumps(check(),indent=2))
