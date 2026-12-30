"""Verify the offline geometry, source fit and clearance against the root survey.

Run with desktop Python -B and NumPy. No Blender, editor or game is started.
"""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
import detail_quay as installer

HERE = Path(__file__).resolve().parent
PORTO = HERE.parent
ROOT = PORTO.parents[2]
RIVER = PORTO/'River'
INVENTORY = ROOT/'output/porto-renew-29/inventory.json'
OUT = ROOT/'output/porto-quaydetail-team29'
sys.path.insert(0,str(PORTO))
from Districts import plan


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surface(data):
    raw = np.asarray(data['positions']).reshape(-1,3)[:, [0,2,1]]
    triangles = raw[np.asarray(data['indices']).reshape(-1,3)]
    layer = np.fromfile(RIVER/'surfaces.bin','u1')
    terrain = triangles[layer==0]
    with (RIVER/'streets.bin').open('rb') as f:
        roads = [np.fromfile(f,'<f4',int.from_bytes(f.read(4),'little')*9).reshape(-1,3,3)
                 for _ in range(6)]
    return terrain, np.concatenate([terrain,*roads])


def interpolate(tri, pts):
    """Sample triangular faces in the first two axes, returning the third."""
    a,b,c = tri.transpose(1,0,2)
    u,v = b-a,c-a
    denom = u[:,0]*v[:,1]-u[:,1]*v[:,0]
    denom[abs(denom)<1e-10] = np.nan
    dx = pts[:,0,None]-a[:,0]
    dy = pts[:,1,None]-a[:,1]
    h = (dx*v[:,1]-dy*v[:,0])/denom
    k = (u[:,0]*dy-u[:,1]*dx)/denom
    mask = (h>=-1e-6)&(k>=-1e-6)&(h+k<=1.000001)
    assert mask.any(axis=1).all(), pts[~mask.any(axis=1)][:3]
    z = a[:,2]+h*u[:,2]+k*v[:,2]
    return np.where(mask,z,-np.inf).max(axis=1)


def inspect_level(level):
    stream = np.concatenate([np.asarray(a).reshape(-1,3,8) for a in level.values()])
    assert np.isfinite(stream).all()
    a,b,c = stream.transpose(1,0,2)
    u,v = b-a,c-a
    n = np.cross(v[:,:3],u[:,:3])
    area = np.linalg.norm(n,axis=1)
    assert area.min()>.002
    # Unreal winding and exported normals must describe the same exposed face.
    assert np.min(np.sum(n*a[:,3:6],axis=1)/area)>.999
    assert np.max(abs(np.linalg.norm(stream[:,:,3:6],axis=2)-1))<.0001
    assert abs(u[:,6]*v[:,7]-v[:,6]*u[:,7]).min()>1e-9
    xyz = stream[:,:,:3]/100.
    assert len({tuple(sorted(map(tuple,s))) for s in xyz})==len(xyz)
    return xyz


def in_lot(lot, origin, yaw, vertices, ground, report):
    source = plan.LOTS[lot]
    assert not source['interior'] and not source['accessible'] and lot not in plan.outlines()
    a,b,c = np.asarray(source['p'][:3])
    assert np.allclose((a+c)/2,origin[:2],atol=.0002)
    expected = math.degrees(math.atan2(*(b-a)[::-1])) + (180 if lot==458 else 0)
    assert abs(math.remainder(yaw-expected,360))<.001
    angle = math.radians(yaw)
    rotation = np.array([[math.cos(angle),math.sin(angle)],[-math.sin(angle),math.cos(angle)]])
    outline = np.asarray(source['p'][:4])
    world = vertices[:,:2]@rotation+origin[:2]
    # Check every local extremity against all four surveyed property lines.
    margins = []
    for p,q in zip(outline,np.roll(outline,-1,axis=0)):
        tangent = (q-p)/np.linalg.norm(q-p)
        normal = np.array([-tangent[1],tangent[0]])
        margins.append(((world-p)@normal*np.sign((origin[:2]-p)@normal)).min())
    assert min(margins)>.025, (lot,margins)
    meta = read(PORTO/'Cellars/lots.json')[str(lot)]
    assert vertices[:,2].max()<meta['letter_bottom']-.5
    width,depth = meta['width'],meta['depth']
    clear = 1.45+depth/2-vertices[:,1].max()-.42
    assert clear>.55
    # Reuse the Porto08 survey at the centreline of each staggered gate.
    bays = {39:5,458:1,459:2}[lot]
    x = (np.arange(bays)-(bays-1)/2)*width/bays
    pts = np.column_stack((x, np.full(bays,depth/2+.24)))@rotation+origin[:2]
    local = ground[((ground[:,:,:2].max(axis=1)>=pts.min(0))&
                    (ground[:,:,:2].min(axis=1)<=pts.max(0))).all(axis=1)]
    height = interpolate(local,pts)
    gate = origin[2]+{39:-8.62+(x+30)*.0595,458:-8.02,459:-5.16}[lot]-.15
    burial = height-gate
    assert np.all((burial>.07)&(burial<.35)), (lot,burial)
    report[str(lot)] = dict(boundary_margin_cm=round(float(min(margins)*100),2),
                            front_capsule_margin_cm=round(float(clear*100),2),
                            gate_burial_cm=(burial*100).round(2).tolist())


def wall(name, record, tris, terrain, boats, report):
    origin = np.asarray(record['position'])
    side = int(np.sign(origin[1]))
    world = tris+origin
    x,y,z = world.reshape(-1,3).T
    assert z.max()<4 and z.min()>=-.16001
    assert x.min()>=-280 and x.max()<=-40
    assert (x.max()<=-196 or x.min()>=-152)
    # The signed projection counts the face once. Sealed brackets, timber
    # and grilles cancel. A doubled or missing wall changes the result.
    a,b,c = world.transpose(1,0,2)
    projected = side*np.cross(b-a,c-a)[:,1].sum()*.5
    assert abs(projected-np.ptp(x)*4.157)<.001, (name,projected)
    source = terrain[(terrain[:,:,0].min(axis=1)<=x.max())&
                     (terrain[:,:,0].max(axis=1)>=x.min())&
                     (terrain[:,:,2].max(axis=1)>-.16)&(terrain[:,:,2].min(axis=1)<4)&
                     (terrain[:,0,1]*side>90)&(terrain[:,0,1]*side<150)]
    # Independently compare every vertex and centroid against the actual bank.
    check = np.vstack([world.reshape(-1,3),world.mean(axis=1)])
    offset = side*(interpolate(source[:,:,[0,2,1]],check[:,[0,2]])-check[:,1])
    assert offset.min()>-.119 and offset.max()<.23, (name,offset.min(),offset.max())
    bank = np.asarray([p for p in plan.DATA['banks'][0] if -281<p[0]<-39 and -145<p[1]<-110])
    assert len(bank)==7
    gap = np.interp(x,bank[:,0],-bank[:,1])-abs(y)
    assert gap.max()<2.65
    for quay in read(RIVER/'game.json')['cais']:
        assert abs(x-quay['x']).min()>21.
    lower,upper = world.min(axis=1),world.max(axis=1)
    clearance = []
    for boat in boats:
        # A lower bound from the full surveyed boat AABB against each triangle box.
        delta = np.maximum(0,np.maximum(lower-boat['center'],boat['center']-upper)-boat['ext'])
        clearance.append(float(np.linalg.norm(delta,axis=1).min()))
    assert min(clearance)>.5, (name,clearance)
    if name=='GaiaWest':
        assert all(row['kind']=='Drain' for row in record['fittings'])
    report[name] = dict(projected_area_m2=round(float(projected),3),
                        min_boat_box_gap_m=round(min(clearance),4),
                        max_out_from_bank_face_cm=round(float(offset.max())*100,2),
                        max_out_from_quay_edge_m=round(float(gap.max()),3))
    seam = world.reshape(-1,3)
    return {tuple(p.round(4)) for p in seam[np.isclose(seam[:,0],-96)]}


def main():
    data = installer._records()
    archive = HERE/'geometry.json.gz'
    assert sha(archive)==data['geometry_sha256']
    for path, digest in data['sources'].items():
        assert sha(PORTO/path)==digest, path
    for path in installer.MATERIALS.values():
        assert (ROOT/'Content'/path.removeprefix('/Game/')).with_suffix('.uasset').is_file(), path
    inventory = read(INVENTORY)
    boats = [a for a in inventory if 'Porto06' in a['tags']]
    assert len(boats)==5
    links = PORTO/'StreetLinks'
    lots = {39,458,459}
    assert not lots.intersection(a['lot'] for a in read(links/'fronts.json.gz'))
    assert not any(lots.intersection(r['lots']) for r in read(links/'groups.json.gz'))
    assert not any(-280<x<-40 and 85<abs(y)<145 for r in read(links/'paths.json.gz')
                   for x,y,z in r['walk'])
    terrain, ground = surface(read(RIVER/'terrain.json'))
    geo = read(archive)
    assert tuple(geo)==installer.NAMES
    lodges,walls,seams,parts = {},{},{},Counter()
    for name,row in data['meshes'].items():
        host, = [a for a in inventory if a['label']==row['host']]
        assert host['mesh']==row['mesh'] and host['solid']
        assert host['scale']==[1,1,1] and row['yaw']==host['yaw']
        assert list(geo[name][0])==row['slots'] and set(row['slots'])<=set(installer.MATERIALS)
        parts.update(row['parts'])
        for lod, level in enumerate(geo[name]):
            tris = inspect_level(level)
            assert len(tris)==row['triangles'][lod] and set(level)<=set(row['slots'])
            if 'fittings' in row:
                assert host['loc']==[0,0,0]
                seam = wall(name,row,tris,terrain,boats,walls if not lod else {})
                if seam:
                    key = 'Gaia' if name.startswith('Gaia') else 'Ribeira'
                    assert seams.setdefault(key,seam)==seam, (name,lod)
            else:
                assert row['position']==host['loc']
                in_lot(int(name[6:]),np.asarray(row['position']),row['yaw'],tris.reshape(-1,3),
                       ground,lodges if not lod else {})
        counts = row['triangles']
        assert counts[0]>counts[1]>counts[2]>0
    assert len(seams)==2 and len(lodges)==3 and len(walls)==6 and parts['gate']==8
    totals = np.sum([row['triangles'] for row in data['meshes'].values()],axis=0).tolist()
    report = dict(geometry_sha256=sha(archive), inventory_sha256=sha(INVENTORY),
                  map_sha256=sha(ROOT/'Content/Pryors/Maps/PortoGaia.umap'),
                  triangles=totals, parts=dict(parts), cellars=lodges, walls=walls,
                  matching_seam_vertices={k:len(v) for k,v in seams.items()})
    OUT.mkdir(exist_ok=True)
    (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
