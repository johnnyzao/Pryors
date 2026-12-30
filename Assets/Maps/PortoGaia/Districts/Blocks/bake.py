"""Rebuild blocks.json.gz offline with NumPy and Shapely 2.1 or later.

Fit the crossings, masonry and planting to the actual 06 ground planes.
The common survey protects the bridge exits, V3 doors, dedicated squares,
playable sites and stair approaches. Distances in metres, +Y to the south.
"""
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
PG = ROOT/'Assets/Maps/PortoGaia'
sys.path[:0] = [str(PG/'Districts'), str(PG/'StreetLinks')]
import plan
from plan_links import Layout, FEET, direction, normal, rect, yaw
from through_routes import clip, footprints


def nearest(idx, pts):
    pairs, ds = idx.query_nearest(pts, all_matches=False, return_distance=True)
    dist = np.zeros(len(pts))
    dist[pairs[0]] = ds
    return dist


class Survey:
    def __init__(self):
        city = Layout()
        self.ground = city.floor
        self.houses = city.houses
        self.bank = s.Polygon(plan.DATA["banks"][0]).buffer(-11)
        groups, paths = [json.loads(gzip.decompress(
            (PG/'StreetLinks'/f'{file}.json.gz').read_bytes())) for file in ('groups', 'paths')]
        # Keep new squares away from the existing paths, benches and doors.
        reserved = list(city.protected.geometries[1:]) + footprints(groups)
        reserved.extend(s.LineString([p[:2] for p in g['walk']]).buffer(1.16)
                        for g in groups + paths)
        reserved.extend(p.buffer(1.2) for p in city.poly)
        reserved.extend(s.Polygon(plan.footprint(site)).buffer(11) for site in plan.SITES)
        # Entire bespoke courts and axes, including the old stadium lots,
        # the avenue, the east stairs and the station's rear approaches.
        reserved.extend([s.box(18,-607,86,-511), s.box(428,-601,549,-485),
                         s.box(-72,-761,51,-509), s.box(-398,-655,-278,-552),
                         s.box(-242,-691,-106,-554), s.box(116,-696,213,-565),
                         s.box(-21,-373,22,-129), s.box(62,-377,174,-179)])
        reserved.extend(city.poly[i].buffer(11) for i in (241,454,475))
        # Existing tram, kiosk, mural and dedicated Porto35 benches.
        reserved.extend([s.box(281,-579,338,-530), s.Point(-129,-504).buffer(4),
                         s.Point(-171.5,-281.4).buffer(4), s.Point(-78,-190).buffer(4)])
        self.static = s.STRtree(s.get_parts(reserved))
        # Keep a paved strip to walk behind every installation along the kerb.
        streets = plan.DATA['roads'] + plan.DATA['access']
        self.kerbs = s.STRtree([s.LineString(r['p']).buffer(r['w']*.32+.35) for r in streets])
        self.roads = s.STRtree([s.LineString(r['p']).buffer(max(r['w']*.5, r['w']*.32+3.1))
                                for r in streets])
        self.aprons = []
        self.edges = []
        for i, r in enumerate(city.roads):
            if r['kind'] not in ('avenue','street','ramp','quay'):
                continue
            line = s.LineString(r['p'])
            for side in (-1, 1):
                rim = line.offset_curve(side*(r['w']*.32+3.55))
                for d in np.arange(2.,rim.length,3.):
                    p = rim.interpolate(d)
                    if p.y < 0:
                        self.aprons.append((np.array(p.coords[0]), i))
                        self.edges.append(p)
        self.stops = s.STRtree(self.edges)
        self.taken = []

    def candidates(self):
        x, y = np.meshgrid(np.arange(-554.,586.,2.), np.arange(-744.,-168.,2.))
        xy = np.column_stack([x.ravel(),y.ravel()])
        xy = xy[s.contains_xy(self.bank,*xy.T)]
        pts = s.points(xy)
        dh, dr = nearest(self.houses,pts), nearest(self.roads,pts)
        keep = (dh>6) & (dh<31) & (dr>4.5) & (dr<33)
        pts, xy = pts[keep], xy[keep]
        radius = np.minimum(nearest(self.static,pts),dr[keep])
        for i in np.argsort(-radius,kind='stable'):
            if radius[i] < 4.65:
                break
            c = xy[i]
            if any(np.linalg.norm(c-a)<30 for a in self.taken):
                continue
            houses = self.houses.query(pts[i],predicate='dwithin',distance=34)
            if len(houses) < 2:
                continue
            yield c, min(radius[i]-.16,11.8)

    def passage(self, c, r):
        """Join a pavement or a side street and keep a second way out."""
        p = s.Point(c)
        choices = []
        for idx in self.stops.query(p,predicate='dwithin',distance=37):
            end, street = self.aprons[idx]
            line = s.LineString([c,end])
            if (self.static.query(line,predicate='dwithin',distance=1.19).size
                or self.kerbs.query(line,predicate='dwithin',distance=1.68).size):
                continue
            choices.append((line.length, int(idx), direction(c,end), street))
        if not choices:
            return
        choices.sort()
        pairs = [(d+e+8*(u@v)+(12 if a==b else 0), i, j)
                 for d,i,u,a in choices for e,j,v,b in choices if i<j and u@v<-.6]
        if pairs:
            _, i, j = min(pairs)
            ends = [self.aprons[k][0] for k in (i,j)]
        else:
            _, i, u, _ = choices[0]
            # Continue through the open yard along the rear elevation.
            rear = c-u*r
            for k in np.arange(r+1.,2*r+7,1.):
                line = s.LineString([c,c-u*k])
                if (self.static.query(line,predicate='dwithin',distance=1.32).size
                    or self.kerbs.query(line,predicate='dwithin',distance=2.2).size):
                    break
                rear = c-u*k
            ends = [self.aprons[i][0],rear]
        return ends

    def court(self, c, r, index):
        """An open route, two flanks and staggered islands across the slope."""
        ends = self.passage(c,r)
        if not ends:
            return
        a, b = ends
        t = direction(a,b)
        n = normal(t)
        radius = min(r,10.)
        half = min(.75*radius,7.40)
        # Main band crosses the rounded plaza. Secondary bands frame the
        # footpaths on both sides, outside the return walls and the seats.
        gate = min(.46*half,2.4)
        head,tail = c-t*gate,c+t*gate
        lane = s.LineString([a,head,tail,b])
        if (self.static.query(lane,predicate='dwithin',distance=1.22).size or
            self.kerbs.query(lane,predicate='dwithin',distance=1.6).size):
            return
        form = ("garden", "terrace", "crossing", "yard")[index%4]
        wide = half + {"garden": .74, "terrace": .62, "crossing": .55, "yard": .38}[form]
        radius = {"garden": 1.94, "terrace": .61, "crossing": 1.36, "yard": .34}[form]
        plaza = rect(c,t,2*half,2*wide).buffer(-radius).buffer(radius,quad_segs=4)
        outer = plaza.union(lane.buffer(1.18,quad_segs=4,cap_style='flat'))
        if (self.static.query(outer,predicate='intersects').size or
            self.kerbs.query(outer,predicate='dwithin',distance=.35).size or
            not self.bank.contains(outer)):
            return
        parts, contacts = [], []
        def add(kind, q, z, turn, w=1, d=1, h=1):
            parts.append([kind,*[round(float(u),5) for u in (*q,z,turn,w,d,h)]])

        def stone(kind, q, low, top, turn, w, d):
            add(kind,q,(low+top)/2,turn,w,d,top-low)

        def sample(area):
            corners = s.get_coordinates(s.segmentize(area,.60))
            return self.ground.sample([*corners,area.centroid.coords[0]])

        def safe(area):
            return (area.distance(lane)>1.21 and plaza.contains(area)
                    and not self.roads.query(area,predicate='intersects').size
                    and all(area.distance(q)>.12 for q in contacts))

        def prop(kind, q, face):
            foot = rect(q,face,*FEET[kind])
            z = sample(foot)
            if safe(foot) and z is not None and np.ptp(z)<.042:
                add(kind,q,min(z)-.003,yaw(face))
                contacts.append(foot)

        def planting(q, axis, length, width, side, count):
            border = rect(q,axis,length+.06,width+.06)
            if not safe(border):
                return False
            z = sample(border)
            if z is None or np.ptp(z)>.60:
                return False
            turn, edge = yaw(axis), .228
            low = min(z)-.105
            top = max(z)+(.77 if side<0 else .60)
            soil = top-.14
            stone("Soil",q,low,soil,turn,length-2*edge,width-2*edge)
            for k,z0,z1,lip in (("Wall", low,top-.09,0),("Coping",top-.09,top,.03)):
                for sign in (-1,1):
                    stone(k,q+normal(axis)*sign*(width-edge)/2,z0,z1,
                          turn,length+2*lip,edge+2*lip)
                    stone(k,q+axis*sign*(length-edge)/2,z0,z1,
                          turn,edge+2*lip,width-2*(edge+lip))
            tree = side<0 or (index%3==0 and r>7)
            if tree:
                tree_kind = ('Olive','Cork','Oak')[index%3] if side<0 else 'Olive'
                size = .88 + (index%4)*.06
                add(tree_kind,q-.24*axis,soil,turn+index*47,size,size,size)
            for j in range(count):
                u = (length-1.11)*(j/(count-1)-.5)
                if tree and abs(u+.24)<.40:
                    continue
                pos = q + axis*u + normal(axis)*(-1)**j*.094
                size = .46 + .05*((index+j)%3)
                add('Shrub' if j%3==1 else 'Rosemary',pos,soil-.025,
                    turn+123*j+side*77,size,size,size)
            contacts.append(border)
            return True

        for side in (-1,1):
            # Alternate the opening of each walled yard to preserve diagonal
            # views and a route between the internal gardens and the houses.
            sign = side if index%2 else -side
            span = min(5.62, .89*half)
            if form=="yard" and side>0:
                span*=.70
            elif form=="garden" and side>0:
                span=min(6.6,span*1.35)
            width = 1.64 if half>5.08 else 1.32
            if form=="terrace" and side>0:
                width=1.28
            v = min(half-1.41, 3.28)
            offset = {"garden": .14, "terrace": .32, "crossing": .29, "yard": .23}[form]
            q = c + side*n*v + t*sign*(half*offset)
            built = False
            for axis, scale in ((t,1.),(t,.75),(n,.68)):
                length = max(2.32, span*scale)
                if planting(q,axis,length,width,side,max(3,round(length*.93))):
                    built = True
                    break
            if not built:
                continue
            # Set the seat outside the central walking lane, backed by stone.
            if v > 3 and axis is t:
                prop("Bench",q-n*side*(width/2+.54),-n*side)
            if (side<0 or form=="garden") and v>2.42 and axis is t:
                prop("Bench", q-t*sign*(length/2+.57),-t*sign)
            if half<4.96 or (form=="garden" and side>0):
                continue
            # Short independent returns above the downhill side of the court.
            pos = c+side*n*(v+.12)-t*sign*(half-1.48)
            foot = rect(pos,n,1.96,.43)
            z = sample(foot)
            if safe(foot) and z is not None and np.ptp(z)<.53:
                cap = max(z)+(.92 if side>0 else .66)
                stone("Wall", pos,min(z)-.10,cap-.10,yaw(n),1.90,.37)
                stone("Coping", pos,cap-.10,cap,yaw(n),1.96,.43)
                contacts.append(foot)
        if not contacts:
            return
        solids = s.union_all(contacts)
        flank = half+.57
        routes = [lane]
        for side in (-1,1):
            lateral = s.LineString([c-t*half,c-t*half+n*side*flank,
                                    c+t*half+n*side*flank,c+t*half])
            if lateral.distance(solids)<1.02:
                lateral = s.LineString([c-t*half,c-t*half+n*side*(flank+.58),
                                        c+t*half+n*side*(flank+.58),c+t*half])
                if (lateral.distance(solids)<1.02 or
                    self.static.query(lateral,predicate="dwithin",distance=1.0).size or
                    self.kerbs.query(lateral,predicate="dwithin",distance=1.5).size):
                    return
            routes.append(lateral)
        samples = []
        for route in routes:
            xy = s.get_coordinates(s.segmentize(route,.84))
            z = self.ground.sample(xy)
            if z is None or np.max(abs(np.diff(z))/np.linalg.norm(np.diff(xy,axis=0),axis=1))>.28:
                return
            samples.append(np.column_stack((xy,z)).round(4).tolist())
        # Two abutting granite courses at the thresholds of the court.
        core = outer.buffer(-.172,quad_segs=4)
        for side in (-1,1):
            if form in ("garden","crossing"):
                core = core.difference(rect(c+t*side*(half-.58), t,.185, 2*wide+.4))
            if form in ("terrace","crossing"):
                core = core.difference(rect(c+n*side*1.31, t,2*half,.155))
            if form=="yard":
                core = core.difference(rect(c+t*side*.96, t,.15, 2*wide+.4))
        site = dict(key=f"PortoCourt{index:02}",centre=c.tolist(),form=form,parts=parts,routes=samples)
        return site, outer, core, solids


def bake():
    world = Survey()
    sites, surfaces, plans = [], [], []
    mesh = dict(Walk=[],Granite=[])
    for c,r in world.candidates():
        if len(sites)>=34:
            break
        result = world.court(c,r,len(sites)+1)
        if not result:
            continue
        site, outer, core, solids = result
        if any(outer.distance(other)<1.4 for other in surfaces):
            continue
        if any(s.LineString([p[:2]for p in path]).distance(old)<1.40
               for path in site["routes"] for old in plans):
            continue
        trim = outer.difference(core)
        tiles, strips = clip(world.ground,core), clip(world.ground,trim)
        print(site["key"],c,round(outer.area),round(site["routes"][0][0][2],2),
              len(site["parts"]), "pieces", flush=True)
        mesh["Walk"].extend(tiles)
        mesh["Granite"].extend(strips)
        sites.append(site)
        surfaces.append(outer)
        plans.append(solids)
        world.taken.append(c)
    assert sites
    data = dict(sites=sites,mesh=mesh)
    print("Courts",len(sites),"paving",round(sum(p.area for p in surfaces)),"m2",
          "triangles",sum(len(rows)//3 for rows in mesh.values()),
          "kerb",min(nearest(world.kerbs,surfaces)),
          "buildings",min(nearest(world.houses,plans)),
          Counter(row[0] for site in sites for row in site["parts"]))
    (HERE/"blocks.json.gz").write_bytes(gzip.compress(
        json.dumps(data,separators=(',',':')).encode(),mtime=0))


if __name__ == "__main__":
    bake()
