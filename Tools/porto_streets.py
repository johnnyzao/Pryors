"""Bake the approved streets against the original Porto triangle planes (Shapely >= 2.1)."""
import json
from pathlib import Path
import numpy as np
import shapely as s
from shapely.ops import substring

ROOT = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/River'


def design(plan):
    roads = [(s.LineString(r['p']), r['w']*.32, r['kind']) for r in plan['roads']
             if r['kind'] in ('street', 'ramp', 'avenue', 'quay')]
    bands = [line.buffer(w) for line,w,_ in roads]
    asphalt = s.union_all(bands).buffer(3,quad_segs=5).buffer(-3,quad_segs=5).simplify(.035)
    paint, iron, repairs, raised, drops = [], [], [], [], []
    mouths = [s.Point(a['p'][0]).buffer(a['w']*.48) for a in plan['access']]
    for deck in plan['roads']:
        if deck['kind'] in ('lower','upper'):
            mouths.extend(s.Point(deck['p'][j]).buffer(deck['w']*.48) for j in (0,-1))
    protected = s.union_all(mouths + [s.Polygon(a['p']) for a in plan['squares']])
    # Keep an apron clear across the front of the mapped garage.
    for site in plan['buildings']:
        if site['name']=='Garage':
            a,b = np.asarray(site['p'][:2])
            direction = (b-a)/np.linalg.norm(b-a)
            apron = s.LineString([(a+b)/2,(a+b)/2+direction[::-1]*[-20,20]])
            mouths.append(apron.buffer(3.2))
    drops.extend(mouths)
    for i,(line,w,kind) in enumerate(roads):
        others = s.union_all([b for j,b in enumerate(bands) if j!=i and b.distance(line)<w+12])
        for leg in s.get_parts(line.difference(others.buffer(4))):
            if leg.length<22:
                continue
            def tile(at, offset, length, width):
                p,q = leg.interpolate(at-.25),leg.interpolate(at+.25)
                dx,dy = (q.x-p.x)/p.distance(q),(q.y-p.y)/p.distance(q)
                c = leg.interpolate(at)
                return s.Polygon([(c.x+dx*a-dy*b,c.y+dy*a+dx*b)
                                  for a,b in [(u*length/2,offset+v*width/2)
                                              for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]])
            for start in [True,False]:
                end = leg.interpolate(0 if start else leg.length)
                at = 5 if start else leg.length-5
                strip = tile(at,0,3.2,2*w+2)
                if (others.distance(end)>4.1 or strip.intersects(protected)
                    or tile(at,0,4,w*1.94).difference(asphalt).area>.1
                    or tile(at,0,4,w*2+2).intersection(others).area>.01):
                    continue
                target = raised if kind=='street' else drops
                target.append(strip)
                paint.extend(tile(at,j,3.1,.48) for j in range(-int(w-.55),int(w-.55)+1))
            for a in np.arange(9,leg.length-11,9):
                paint.append(substring(leg,a,a+3).buffer(.07,cap_style='flat'))
            for side in (-1,1):
                edge = substring(leg,8,leg.length-8).offset_curve(side*(w-.54))
                paint.append(edge.buffer(.06,cap_style='flat'))
                for at in np.arange(12,leg.length-8,43):
                    for j in range(-3,4):
                        iron.append(tile(at+j*.093,side*(w-.21),.056,.32))
            for at in np.arange(17,leg.length-12,66):
                centre = tile(at,1.35,1,1).centroid
                iron.append(centre.buffer(.34,quad_segs=5))
                repairs.append(tile(at+5,-1.7,2.1,1.18))
    print('Roads, tables, level crossings, metal details, patches:',len(roads),len(raised),len(drops)-len(mouths),len(iron),len(repairs),flush=True)
    return [asphalt,asphalt.buffer(.32),s.union_all(paint),s.union_all(iron),
            s.union_all(repairs),s.union_all(raised),s.union_all(drops)]


APPROACH = 5.4


def ramp_profile(distance):
    """Blend the road into the raised table with level tangents at both ends."""
    t = np.clip(distance / APPROACH, 0, 1)
    return (1-t)**2 * (1+2*t)


def bake():
    data = json.loads((ROOT/'terrain.json').read_text())
    layers = np.fromfile(ROOT/'surfaces.bin','u1')
    xyz = np.asarray(data['positions']).reshape(-1,3)[:,[0,2,1]]
    src = xyz[np.asarray(data['indices']).reshape(-1,3)[layers>0]]
    faces = s.polygons(src[:,:,:2])
    shapes = design(json.loads((ROOT/'layout.json').read_text(encoding='utf8')))
    road,kerb,paint,metal,patch,table,drop = shapes
    # Node all cuts together. Each resulting triangle belongs to one source plane.
    # Sample the profile explicitly even where the terrain has large triangles.
    rings = [table.buffer(APPROACH*i/5, quad_segs=3).boundary for i in range(1,6)]
    lines = [*s.boundary(faces),*(a.boundary for a in shapes),*rings,
             drop.buffer(1).boundary,kerb.buffer(1).boundary]
    network = s.node(s.multilinestrings(s.get_parts(lines)))
    cells = s.get_parts(s.polygonize(s.get_parts(network)))
    idx,owner = s.STRtree(faces).query(s.point_on_surface(cells),predicate='within')
    tris,parents = s.get_parts(s.constrained_delaunay_triangles(cells[idx]),return_index=True)
    keep = s.area(tris)>1e-8
    tris,parents = tris[keep],parents[keep]
    assert abs(s.area(tris).sum()-s.area(faces).sum())<.05
    xy = s.get_coordinates(s.orient_polygons(tris,exterior_cw=True)).reshape(-1,4,2)[:,:3]
    centre = s.points(xy.mean(axis=1))
    for geom in shapes:
        s.prepare(geom)
    inside = s.contains(road,centre)
    slots = np.where(inside,0,np.where(s.contains(kerb,centre),2,1))
    for n,geom in [(5,patch),(4,metal),(3,paint)]:
        slots[inside & s.contains(geom,centre)] = n
    base = src[owner[parents]]
    slopes = np.linalg.solve(base[:,1:,:2]-base[:,:1,:2],(base[:,1:,2]-base[:,:1,2])[...,None])
    z = base[:,:1,2]+((xy-base[:,:1,:2])@slopes)[:,:,0]
    points,inverse = np.unique(xy.reshape(-1,2),axis=0,return_inverse=True)
    pts = s.points(points)
    def distance(shape):
        parts = s.get_parts(s.segmentize(shape.boundary,3))
        coords = [s.get_coordinates(part) for part in parts]
        tree = s.STRtree(s.linestrings(np.concatenate([np.stack([c[:-1],c[1:]],axis=1) for c in coords])))
        return tree.query_nearest(pts,all_matches=False,return_distance=True)[1]
    d = distance(road)
    lip = np.where(s.contains(road,pts),0,np.clip(d/.28,0,1)*np.clip(1.32-d,0,1))
    lip *= np.where(s.contains(drop,pts),0,np.minimum(distance(drop),1))
    ramp = np.where(s.contains(table,pts),1,ramp_profile(distance(table)))
    height = .09*np.maximum(lip,ramp)
    # Pin every outer boundary to the unchanged bank.
    boundary = s.coverage_union_all(faces)
    height *= np.minimum(1,distance(boundary))
    z += height[inverse].reshape(z.shape)
    out = np.dstack((xy,z))
    assert np.isfinite(out).all()
    # Cull sub-millimetre slivers that collapse when stored as engine floats.
    stored = out.astype('<f4').astype(float)
    normals = np.cross(stored[:,1]-stored[:,0],stored[:,2]-stored[:,0])
    valid = normals[:,2] < 0
    assert s.area(tris[~valid]).sum() < .01
    with (ROOT/'streets.bin').open('wb') as f:
        for slot in range(6):
            batch = stored[valid & (slots==slot)]
            print(slot,len(batch),flush=True)
            f.write(len(batch).to_bytes(4,'little'))
            f.write(batch.astype('<f4').tobytes())


if __name__=='__main__':
    bake()
