"""Rebuild morro_walk.json.gz from River ground, streets and the approved park.

Offline only, with NumPy and Shapely 2.1 or later. Coordinates are world metres,
+Y south. Retain the six bridge piers, the park, quay and cellar approaches.
"""
from collections import Counter
import gzip
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
PG = ROOT/'Assets/Maps/PortoGaia'
sys.path[:0] = [str(PG/'Districts'), str(PG/'StreetLinks')]
import plan
from plan_links import Ground, porto_streets
from through_routes import footprints, rect, clip

# The elevated road has adequate headroom to y=310. The two outer
# passages continue beyond the low deck, on the garden and house sides.
PARK = s.Polygon([(-148,292),(-85,276),(-18,286),(-18,333),(-108,363),(-148,330)])
PARK_LOTS = {467,468,469,470,471,472,474}
EXTENT = s.Polygon([(-182,199),(-122,154),(116,165),(162,207),(156,266),
                    (133,280),(109,288),(96,347),(12,346),(-112,379),(-178,321)])
PIERS = s.union_all([s.box(x-1,y-1,x+1,y+1) for x in (-11.1,11.1) for y in (180,240,300)])
ARRABIDA = s.union_all([s.box(x-1.32,y-1.28,x+1.32,y+1.28) for x,y in [(-480,254),(-484,272)]])
# Width and centreline. Use larger aprons at the turns and near the stairs.
WALKS = [
    # Douro to the high street, under the span, or either flank.
    (5.4, [(0,164),(0,184),(-3.5,200),(-3.5,207),(3,222),(3,230),(-3,247),(-3,264)]),
    (3.3, [(-26,181),(-19,181),(-13,187),(3,187),(17,180),(17,166)]),
    (4.3, [(-26,200),(-3.5,200),(14,204),(28,202),(49,206.5)]),
    (2.9, [(-19,166),(-19,215),(-20,240),(-16,247),(-16,261)]),
    (3.9, [(-19.5,225),(3,225),(16,228),(29,238)]),
    (3.2, [(15.5,182),(15.5,214),(16,228),(15,237),(15,255),(11,265)]),
    (2.8, [(-16,247),(-3,247),(15,251)]),
    # Upper garden approaches. Western entrance to the cable station,
    # eastern entrance between the first pier and the park.
    (3.5, [(-170,321),(-162,318),(-152,318),(-148,319)]),
    (2.9, [(-175,291),(-176,310),(-162,318),(-146,333),(-118,364)]),
    (2.9, [(-153,319),(-152,299),(-151,285)]),
    (3.2, [(-18,330),(-16,327),(-16,304),(-16,290),(-12,279)]),
    (4.2, [(-16,306),(1,306),(19,304),(23,317),(24,341)]),
    (3.6, [(0,280),(0,293),(1,306)]),
    (3.0, [(21,283),(19,304)]),
    (2.7, [(23,323),(34,322)]),
    (3.2, [(-85,276),(-85,268)]),
    (2.7, [(-60.8,279.45),(-59,272)]),
    # Above the cellars and below the west steps.
    (4.6, [(-97,160),(-97,193),(-103,201),(-124,201),(-139,209),
           (-157,218),(-165,227),(-160,241),(-150,250)]),
    (3.2, [(-129,170),(-130,190),(-129,198),(-124,201),(-122,214),(-114,222)]),
    (2.8, [(-147,187),(-155,193),(-164,195),(-181,202)]),
    (3.0, [(-134,247.8),(-120,256),(-93,246),(-63,246),(-58,245),(-57,221)]),
    (2.8, [(-93,217),(-93,246)]),
    # East promenade and passages through the descending house blocks.
    (2.9, [(48,173),(48,188),(46,205),(49,206.5)]),
    (4.2, [(58,211.9),(70,216),(86,215),(98,224),(101,245),(101,268)]),
    (3.2, [(91,175),(91,205),(86,215)]),
    (3.1, [(98,224),(119,238),(136,240),(154,243),(144,254),(136,254)]),
    (3.4, [(78,233),(89,242),(101,245)]),
    (3.8, [(36,259),(54,270),(73,267),(92,272)]),
]


def large_parts(surface, threshold):
    return s.union_all([g for g in s.get_parts(surface) if g.area > threshold])


def zones():
    outlines = plan.outlines()
    houses = []
    for i, lot in enumerate(plan.LOTS):
        pts = outlines.get(i, lot["p"])
        if i not in PARK_LOTS and pts and s.Polygon(pts).distance(EXTENT)<5:
            houses.append(s.Polygon(pts))
    frontage = s.union_all(houses)
    square = s.union_all([s.Polygon(r["p"]) for r in plan.DATA["squares"]])
    _, kerb, _, _, _, tables, crossings = porto_streets.design(plan.DATA)
    steps = s.union_all([s.LineString(r["p"]).buffer(r["w"]/2)
                         for r in plan.DATA["roads"] if r["kind"]=="stairs"])
    links = json.loads(gzip.decompress((PG/'StreetLinks/groups.json.gz').read_bytes()))
    links = [g for g in links if EXTENT.distance(s.Point(g['parts'][0][1:3])) < 15]
    routes = json.loads(gzip.decompress((PG/'StreetLinks/paths.json.gz').read_bytes()))
    paths = [s.LineString([p[:2] for p in g["walk"]]).buffer(1.13) for g in links+routes
             if EXTENT.distance(s.Point(g['walk'][0][:2])) < 65]
    existing = s.union_all(paths+footprints(links))
    # Keep both the original stone at the station and the edge of Largo
    # Miguel Bombarda intact. No material on the asphalt or kerbs.
    reserved = s.union_all([kerb, square, PARK, steps, frontage, PIERS,
                            existing.buffer(.15),s.box(-14.35,310,14.35,353)])
    axes = [s.LineString(pts) for w,pts in WALKS]
    areas = [a.buffer(w/2,quad_segs=5) for a,(w,_) in zip(axes,WALKS)]
    for x,y,r in [(-3.5,201,5.6),(3,225,5.1),(-3,247,4.7),(-124,201,4.7),
                  (-157,218,4.1),(73,267,3.8),(86,215,4.4),(119,238,3.2),
                  (-162,318,3.7),(19,304,4)]:
        areas.append(s.Point(x,y).buffer(r,quad_segs=8))
    # Drainage margins and uniform aprons under the facades.
    ground = EXTENT.difference(reserved.buffer(.03))
    lanes = s.union_all(areas).intersection(ground)
    lanes = large_parts(lanes.simplify(.04),2)
    open_area = ground.difference(s.union_all([
        lanes.buffer(.36),kerb.buffer(4.05),steps.buffer(.74),frontage.buffer(2.42),
        PIERS.buffer(.72),existing.buffer(1),square.buffer(.85),PARK.buffer(.55),
        tables.buffer(2.25),crossings.buffer(2.25)]))
    green = open_area.buffer(-2.01,quad_segs=5).buffer(2.0,quad_segs=5)
    green = large_parts(green.simplify(.050),54)
    path = lanes.buffer(-.19,quad_segs=3)
    turf = green.buffer(-.16,quad_segs=3)
    edging = s.union_all([lanes.difference(path),green.difference(turf)])
    assert reserved.distance(turf) > .05 and path.distance(turf) > .12
    return dict(Grass=turf,Walk=path,Granite=edging), reserved




# Two distinct extensions. The higher block gathers on the flat ground by
# lot 440. The lower terraces descend from the Guarda steps into a long
# cross-slope promenade. Existing routes around the bridge stay unchanged.
COURTS = [
    (4.7, [(-52,444),(-38,444),(-25,443),(-10,438)]),
    (3.45,[(-97,431),(-82,432),(-69,427),(-57,427),(-51,433),(-52,444),
           (-48,451),(-48,462)]),
    (3.0, [(-43,385),(-44.5,403),(-44.4,415),(-44,429),(-51,433)]),
    (3.1, [(-48,455),(-61,459),(-71,466),(-77,471)]),
    (3.1, [(-48,456),(-34,459),(-24,452),(-11,448)]),
    (2.9, [(-34,459),(-26,463),(-24,477),(-20,496)]),
    (3.0, [(-97,431),(-96,415),(-93,398)]),
    (3.5, [(19,408),(23,418),(31,418),(40,424),(53,426),(58,421),(63,403)]),
    # East of the Guarda stairs, follow the contour rather than a grid.
    (4.3, [(105,332),(125,329),(141,337),(153,339),(168,336),(176,334)]),
    (3.3, [(130,298),(129,316),(125,329),(128,342),(135,357)]),
    (3.4, [(153,339),(151,350),(160,368)]),
    (3.1, [(135,357),(151,350)]),
    (3.1, [(109,333),(118,338),(128,342)]),
    (3.3, [(63,439),(80,452),(96,456)]),
    (3.4, [(72,347),(79,356),(82,368)]),
    (3.3, [(129,365),(121,378),(121,388)]),
    (3.9, [(124,372),(143,381),(156,392)]),
]
UPPER = s.union_all([
    s.Polygon([(-104,388),(-47,370),(-9,372),(0,432),(26,501),
               (-68,502),(-104,444)]),
    s.Polygon([(10,370),(78,399),(101,437),(68,482),(31,460)]),
    s.Polygon([(64,315),(94,294),(177,294),(177,350),(170,365),
               (184,411),(94,381),(64,355)])
]).difference(EXTENT.buffer(.15))


def upper_spaces():
    outlines = plan.outlines()
    houses = []
    for i,lot in enumerate(plan.LOTS):
        pts = outlines.get(i,lot['p'])
        if pts and i not in PARK_LOTS and UPPER.distance(s.Polygon(pts))<12:
            houses.append(s.Polygon(pts))
    frontage = s.union_all(houses)
    _,kerb,_,_,_,raised,crossings = porto_streets.design(plan.DATA)
    steps = s.union_all([s.LineString(r['p']).buffer(r['w']/2)
                         for r in plan.DATA['roads'] if r['kind']=='stairs'])
    links = json.loads(gzip.decompress((PG/'StreetLinks/groups.json.gz').read_bytes()))
    links = [g for g in links if UPPER.distance(s.Point(g['parts'][0][1:3])) < 15]
    routes = json.loads(gzip.decompress((PG/'StreetLinks/paths.json.gz').read_bytes()))
    paths = [s.LineString([p[:2] for p in g['walk']]).buffer(1.13) for g in links+routes
             if UPPER.distance(s.LineString(g['walk'])) < 4]
    existing = s.union_all(paths+footprints(links))
    # Keep every face of the shop and Serra terrace exposed.
    shop = s.Polygon(plan.LOTS[440]['p'])
    terrace = s.union_all([s.Polygon(plan.LOTS[i]['p']) for i in [295,7]])
    reserved = s.union_all([kerb,steps,frontage,existing.buffer(.18),PARK])
    ground = UPPER.difference(reserved.buffer(.04))
    main = [s.LineString(pts).buffer(w/2,quad_segs=5) for w,pts in COURTS]
    main += [s.Point(-51.5,444).buffer(5.35,quad_segs=6),
             s.Point(125,329).buffer(5.45,quad_segs=8),
             s.Point(151,350).buffer(4.5,quad_segs=7)]
    lanes = large_parts(s.union_all(main).intersection(ground).simplify(.04),2)
    open_area = ground.difference(s.union_all([
        lanes.buffer(.25),kerb.buffer(3.2),steps.buffer(.75),frontage.buffer(2.35),
        existing.buffer(.86),PARK.buffer(.55),terrace.buffer(5),shop.buffer(5.2),
        raised.buffer(2.1),crossings.buffer(2.1)]))
    green = open_area.buffer(-1.88,quad_segs=5).buffer(1.86,quad_segs=5)
    green = large_parts(green.simplify(.04),28)
    path = lanes.buffer(-.19,quad_segs=3)
    turf = green.buffer(-.16,quad_segs=3)
    edging = s.union_all([lanes.difference(path),green.difference(turf)])
    assert reserved.distance(turf) > .05 and path.distance(turf) > .12
    return dict(Grass=turf,Walk=path,Granite=edging),reserved


def decorate(terrain, surfaces, courts=False, pockets=False):
    """Fit the stone courses along contours, with hand-spaced shade and exits."""
    turf, walk = surfaces["Grass"], surfaces["Walk"]
    rng = random.Random(1837)
    parts, occupied, crowns, lamps = [], [], [], []
    s.prepare(turf)

    def heights(x,y):
        return float(terrain.sample([(x,y)])[0])

    def add(kind,x,y,z,yaw,w=1,d=1,h=1):
        parts.append([kind,*[round(float(u),5) for u in (x,y,z,yaw,w,d,h)]])

    def block(k,x,y,low,top,yaw,w,d):
        add(k,x,y,(low+top)/2,yaw,w,d,top-low)

    def spacing(p,d):
        return not occupied or s.distance(occupied,p).min()>d

    def direction_at(x,y):
        # Gradient from actual ground planes, rather than one slope per road.
        a,b,c,d = terrain.sample([(x+1,y),(x-1,y),(x,y+1),(x,y-1)])
        beta = math.atan2(b-a,c-d)
        return math.degrees(beta), np.array([math.cos(beta),math.sin(beta)])

    def candidates(g, step):
        points = []
        x,y,a,b = g.bounds
        for u in np.arange(x,a,step):
            for v in np.arange(y,b,step):
                p = s.Point(u+rng.random()*step,v+rng.random()*step)
                if g.contains(p):
                    points.append(p)
        rng.shuffle(points)
        return points


    if courts:
        # A low granite exedra around a single cork tree. The broad opening
        # faces the east lane. The two shorter arms can be passed independently.
        focus = np.array((-34.0,451.1))
        ring = s.Point(focus).buffer(3.92)
        assert turf.contains(ring)
        occupied.append(ring)
        z = heights(*focus)
        add("Cork",*focus,z-.04,55,1.75,1.75,1.75)
        crowns.append((tuple(focus),4.3))
        for i in range(-4,5):
            angle = 180+24*i
            a = math.radians(angle)
            normal = np.array([math.cos(a),math.sin(a)])
            centre = focus+3.1*normal
            top = z+(.49 if abs(i)>2 else .81 if abs(i)>0 else 1.10)
            block("Wall",*centre,z-.17,top-.10,angle+90,1.23,.54)
            block("Coping",*centre,top-.10,top,angle+90,1.275,.605)
            size = .82+.12*(i%3)
            add("Rosemary" if i%2 else "Shrub",*(focus+2.18*normal),z-.06,
                angle,size,size,size)
        for k in range(3):
            add("Shrub",*(focus+np.array((1.6,k-1))),z-.04,34*k,.71,.71,.71)

    courses = []
    if pockets:
        # Keep the trunk centred in the thin verge. The public footway
        # on the shop side remains open even at the ends of the beds.
        for patch in s.get_parts(turf):
            if not s.box(-69,495,-17,519).covers(patch) or patch.area<3.5:
                continue
            centre = s.maximum_inscribed_circle(patch,tolerance=.05)
            if centre.length < .57:
                continue
            x,y = centre.coords[0]
            if any(math.dist((x,y),a)<4.0 for a,r in crowns):
                continue
            size = 1.34 if y<503 else 1.19
            add("Oak",x,y,heights(x,y)-.04,rng.uniform(-180,180),size,size,size)
            occupied.append(s.Point(x,y).buffer(.43))
            crowns.append(((x,y),size*2.35))
            for u in (-3,-2,-1,1,2,3):
                if patch.contains(s.Point(x+u,y).buffer(.42)):
                    add("Rosemary",x+u,y,heights(x+u,y)-.05,u*41,.79,.79,.79)

    points = candidates(turf,2.1 if pockets else 1.14)
    points.sort(key=lambda p: p.distance(walk)+rng.random()*1.8)
    # Parallel pairs of granite courses on stepped terraces. Cover varies
    # from a seated ledge to 1.15 m. Space remains to pass on both sides.
    for p in points:
        if p.distance(walk)>4.4 or not spacing(p,12.5 if pockets else 7.95):
            continue
        x,y = p.coords[0]
        angle,t = direction_at(x,y)
        if courts and y>400:
            angle = min((2.25, -17.5, 68, 86), key=lambda a: abs(math.remainder(angle-a,180)))
            t = np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))])
        length = rng.uniform(4.0,8.35) if courts else rng.uniform(3.55,7.36)
        seat = rng.random()<(.72 if courts else .30) and abs(x)>15
        normal = np.array([-t[1],t[0]])
        side = -1 if walk.distance(s.Point(p.coords[0]-normal)) < walk.distance(s.Point(p.coords[0]+normal)) else 1
        back = np.array((x,y))+side*.86*normal
        while length>2.42:
            shape = rect(np.array((x,y)),t,length+.1,.63)
            if turf.contains(shape):
                break
            length -= .56
        else:
            continue
        foot = rect(back,t,2.18,1.12)
        seat = seat and turf.contains(foot)
        z = terrain.sample(np.array(shape.exterior.coords))
        top = max(z)+(rng.uniform(.74,1.03) if not seat else .83)
        bottom = min(z)-.085
        if top-bottom > 1.42 or abs(x)<15.8 and top>42.45:
            continue
        block("Wall",x,y,bottom,top-.10,angle,length,.49)
        block("Coping",x,y,top-.10,top,angle,length+.075,.575)
        occupied.append(shape)
        courses.append((np.array((x,y)),t,normal,side,length,angle,top))
        if seat:
            levels = terrain.sample(np.array(foot.exterior.coords))
            if np.ptp(levels)<.36:
                z = max(levels)+.043
                block("Wall",*back,min(levels)-.05,z,angle,2.18,1.12)
                add("Bench",*back,z,angle+side*90)
                occupied.append(foot)

    for p in points:
        x,y = p.coords[0]
        if (p.distance(walk)>2.0 or not spacing(p,1.6)
            or any(math.dist((x,y),a)<22.5 for a in lamps)):
            continue
        h = heights(x,y)
        if abs(x)<16.2 and h+5.25>43:
            continue
        if not turf.contains(p.buffer(.21)):
            continue
        end = walk.boundary.interpolate(walk.boundary.project(p))
        add("StreetLamp",x,y,h-.05,math.degrees(math.atan2(end.y-y,end.x-x)))
        lamps.append((x,y))
        occupied.append(p.buffer(.17))

    species = json.loads((ROOT/'Assets/Environments/Pipas/TreesV2/report.json').read_bytes())
    for p in points:
        x,y = p.coords[0]
        if not spacing(p,.83) or not turf.contains(p.buffer(.58)):
            continue
        size = rng.uniform(1.18,1.82)
        kind = rng.choice(["Oak","Oak","Oak","Cork","Olive"])
        if courts:
            kind = rng.choice(["Cork","Oak","Oak"] if y>390 else ["Olive","Olive","Oak"])
        bounds = species["SM_"+kind][0]["source_bounds_cm"]
        radius = max(abs(n) for a in bounds[:2] for n in a)*size/100
        h = heights(x,y)
        if (abs(x)-radius<14.4 and h+bounds[2][1]*size/100>43
            or any(math.dist((x,y),a)<radius+1 for a in lamps)
            or any(math.dist((x,y),a)<r+radius+(2.6 if pockets else .55) for a,r in crowns)):
            continue
        add(kind,x,y,h-.04,rng.uniform(-180,180),size,size,size)
        crowns.append(((x,y),radius))
        occupied.append(p.buffer(.3))

    # Turn one end of the masonry uphill where the grade permits a return,
    # leaving the uphill crossing open. Plant tight to the rear of the stone.
    shrubs = []
    beds = random.Random(1903)
    for centre,t,n,side,length,angle,top in courses:
        if beds.random() < .62:
            for end in (-1,1):
                depth = beds.uniform(1.34,2.38)
                p = centre + end*(length/2-.245)*t - side*(.245+depth/2)*n
                shape = rect(p,n,depth,.575)
                if not turf.contains(shape) or np.count_nonzero(s.distance(occupied,shape)<.16)!=1:
                    continue
                z = terrain.sample(np.array(shape.exterior.coords))
                lid = max(top-.19, max(z)+.42)
                if lid-min(z)>1.25 or abs(p[0])<15.8 and lid>42.45:
                    continue
                block("Wall",*p,min(z)-.067,lid-.1,angle+90,depth,.49)
                block("Coping",*p,lid-.1,lid,angle+90,depth,.575)
                occupied.append(shape)
                break
        for offset in np.arange(-length/2+.63,length/2-.41,.86):
            x,y = centre + offset*t - side*beds.uniform(.81,1.04)*n
            p = s.Point(x,y)
            if not turf.contains(p.buffer(.45)) or not spacing(p,.34):
                continue
            size = beds.uniform(.78,1.22)
            add(beds.choice(["Shrub","Shrub","Rosemary"]),x,y,heights(x,y)-.05,
                beds.uniform(-180,180),size,size,size)
            shrubs.append((x,y))

    # Mixed low rosemary and broadleaf clusters. Keep the centre of large
    # lawns open, and separate the trunks from the playable stone cover.
    for p in points:
        if not spacing(p,.72) or not turf.contains(p.buffer(.52)):
            continue
        if min(p.distance(walk),s.distance(occupied,p).min())>2.35:
            continue
        x,y = p.coords[0]
        if any(math.dist((x,y),a)<3.28 for a in shrubs):
            continue
        if rng.random()>(.23 if pockets else .43):
            continue
        for _ in range(rng.randrange(4,8)):
            a,b = x+rng.uniform(-1.85,1.85), y+rng.uniform(-1.55,1.55)
            q = s.Point(a,b)
            if not turf.contains(q.buffer(.45)) or not spacing(q,.22):
                continue
            if any(math.dist((a,b),c)<1.06 for c in shrubs):
                continue
            size = rng.uniform(.53,.98)
            add(rng.choice(["Rosemary","Rosemary","Shrub"]),a,b,heights(a,b)-.055,
                rng.uniform(-180,180),size,size,size)
            shrubs.append((a,b))

    print(Counter(q[0] for q in parts),flush=True)
    return parts


def checked_routes(terrain, parts, walks=WALKS, extent=EXTENT):
    """Sample a player capsule every 0.70 m and at each turn, both flanks included."""
    polys = []
    outlines = plan.outlines()
    for i,lot in enumerate(plan.LOTS):
        pts = outlines.get(i, lot["p"])
        if pts and i not in PARK_LOTS and s.Polygon(pts).distance(extent)<5:
            polys.append(pawn_front() if i==440 else s.Polygon(pts))
    houses = s.union_all(polys)
    links = json.loads(gzip.decompress((PG/'StreetLinks/groups.json.gz').read_bytes()))
    links = [g for g in links if extent.distance(s.Point(g['parts'][0][1:3])) < 15]
    blocked = [houses,PIERS,ARRABIDA,*footprints(links)]
    cover = footprints([dict(parts=parts)])[0]
    blocked.append(cover)
    for k,x,y,z,yaw,w,b,h in parts:
        if k in ('Oak','Olive','Cork'):
            blocked.append(s.Point(x,y).buffer(.29*w))
    solid = s.union_all(blocked)
    routes = []
    length = max_grade = 0
    for i,(w,pts) in enumerate(walks):
        ln = s.LineString(pts)
        clearance = ln.distance(solid)
        assert clearance>.7, ("Obstruction",i,clearance)
        xy = []
        for a,b in zip(pts,pts[1:]):
            n = math.ceil(math.dist(a,b)/.70)
            xy.extend(np.linspace(a,b,n+1)[int(bool(xy)):])
        xy = np.array(xy)
        z = terrain.sample(xy)
        over = (np.abs(xy[:,0])<14.5)&(xy[:,1]<350)
        assert np.all(z[over]<41.74),("Low deck",i)
        grade = np.max(np.abs(np.diff(z))/np.linalg.norm(np.diff(xy,axis=0),axis=1))
        assert grade < .55, ("Grade",i,grade)
        max_grade = max(max_grade,grade)
        length += ln.length
        routes.append(np.column_stack([xy,z]).round(4).tolist())
    print(len(routes),'routes',round(length,1),'m',round(max_grade,3),'max grade')
    return routes


def generate():
    terrain = Ground()
    surfaces, reserved = zones()
    print('Areas', {k:round(p.area) for k,p in surfaces.items()}, flush=True)
    for i,(w,pts) in enumerate(WALKS):
        ln = s.LineString(pts)
        hit = ln.intersection(reserved)
        assert hit.length < .02, ('Occupied centreline', i,hit.length)
    result = {}
    for key, shape in surfaces.items():
        result[key] = []
        for g in s.get_parts(shape):
            if g.area > .0001:
                result[key].extend(clip(terrain, g))
        print(key, len(result[key])//3, 'triangles', flush=True)
    parts = decorate(terrain,surfaces)
    original = extend(terrain, dict(mesh=result,parts=parts,walks=checked_routes(terrain,parts)))
    courts = residential_courts(terrain,pawn_court(terrain,finish_pockets(terrain,original)))
    return garden_islands(terrain,courts)


def extend(terrain,data):
    surfaces,reserved = upper_spaces()
    for i,(w,pts) in enumerate(COURTS):
        hit = s.LineString(pts).intersection(reserved)
        assert hit.length < .02, ('Occupied upper centreline',i,hit.length)
    for k,surface in surfaces.items():
        for g in s.get_parts(surface):
            if g.area>.0001:
                data['mesh'][k].extend(clip(terrain,g))
        print(k,round(surface.area),len(data['mesh'][k])//3,'total triangles',flush=True)
    data['parts'].extend(decorate(terrain,surfaces,courts=True))
    data['walks'] = checked_routes(terrain,data['parts'],WALKS+COURTS,EXTENT.union(UPPER))
    return data


# Lanes on the Camões side and the next two blocks. Fit these last so the
# previous two stages retain all their anchors, including the terrace seats.
MUSIC_RESERVE = s.union_all([s.box(x-37.5,y-45,x+37.5,y+45)
                             for x,y in [(-282,634),(298,621),(-40,643)]])
POCKETS = [
    # Raised verge on both sides of the shopping street.
    (2.35,[(-68,493.2),(-48,493.95),(-31,494.62)]),
    (2.80,[(-48,493.95),(-48,499.3)]),
    (3.15,[(-23,498),(-13,501)]),
    (2.60,[(-68,519.5),(-49,519.3),(-17,520.2),(8,521)]),
    (3.0,[(-51,515),(-51,538),(-58,548)]),
    (3.2,[(-14,516),(-9,534),(-10,554),(-32,555),(-53,551)]),
    (3.5,[(-10,554),(12,558),(21,551)]),
    # Between the station, the west steps and the General Torres pavement.
    (3.1,[(-179,319),(-193,325),(-207,348),(-225,356),(-232,373),(-241,395)]),
    (4.4,[(-168,333),(-180,342),(-205,349),(-229,343),(-249,344)]),
    (3.0,[(-144,359),(-151,364),(-143,374),(-135,383)]),
    (3.8,[(-189,335),(-182,353),(-174,355),(-155,345)]),
    (3.0,[(-125,368),(-139,368),(-153,360),(-161,358)]),
    (3.4,[(-206,297),(-210,319),(-207,348)]),
    # Crosswalks behind the long plots above the station.
    (3.0,[(-213,379),(-233,385),(-265,375),(-266,355),(-278,348)]),
    (3.2,[(-203,407),(-180,412),(-160,414),(-133,405),(-115,412)]),
    (2.8,[(-180,412),(-197,427),(-199,450),(-190,454),(-159,451),(-145,455),(-116,455)]),
    (3.0,[(-115,420),(-129,418),(-148,415),(-155,421)]),
    (3.2,[(-116,453),(-118,473),(-110,487)]),
    (4.6,[(-192,504),(-183,521),(-162,533),(-130,539),(-110,536)]),
    (3.4,[(-151,506),(-155,533),(-149,554),(-151,570)]),
    (3.2,[(-122,530),(-135,551),(-171,562),(-188,570)]),
    # The long back court between the southern terraces and the shops.
    (4.6,[(57,497),(85,478),(112,470),(142,476),(178,479),(196,471)]),
    (3.7,[(89,495),(99,482),(112,470),(124,465),(163,477)]),
    (3.2,[(100,432),(99,451),(112,470),(115,492),(105,508)]),
    (3.8,[(170,441),(178,457),(177,480),(168,496)]),
    (3.2,[(136,448),(139,466),(142,476),(137,495)]),
    (3.0,[(212,468),(205,479),(214,499),(217,515)]),
    # East edge of the convent. No cuts across the protected entry terrace.
    (3.7,[(218,341),(230,354),(249,352),(269,340)]),
    (3.0,[(229,302),(227,328),(231,353),(218,378),(212,402)]),
    (3.1,[(249,352),(256,369),(275,364)]),
]
POCKET_AREA = s.union_all([s.LineString(pts).buffer(12.8,quad_segs=5)
                           for _,pts in POCKETS]).difference(MUSIC_RESERVE.buffer(7))


def pocket_spaces(data):
    from plan_links import facades
    outlines = plan.outlines()
    houses, important = [], []
    game = json.loads((PG/'River/game.json').read_bytes())
    for i,lot in enumerate(plan.LOTS):
        pts = outlines.get(i,lot['p'])
        if pts and i not in PARK_LOTS and POCKET_AREA.distance(s.Polygon(pts))<12:
            poly = s.Polygon(pts)
            houses.append(poly)
            if (i in (295,7,363) or i in facades.RUNTIME_SITES or
                    lot['accessible'] or lot['interior'] or i in game['reserved']):
                important.append(poly.buffer(4.05 if i==440 else 5.5))
    frontage = s.union_all(houses)
    for k in ('lojas','caixas','entradas','paragens','cais'):
        for loc in game[k]:
            if POCKET_AREA.distance(s.Point(loc['x'],loc['y']))<12:
                important.append(s.Point(loc['x'],loc['y']).buffer(6))
    for group in json.loads((PG/'River/arrivals.json').read_bytes()):
        for x,y,*_ in group['slots']:
            if POCKET_AREA.distance(s.Point(x,y))<8:
                important.append(s.Point(x,y).buffer(5))
    _,kerb,_,_,_,raised,crossings = porto_streets.design(plan.DATA)
    steps = s.union_all([s.LineString(r['p']).buffer(r['w']/2)
                         for r in plan.DATA['roads'] if r['kind']=='stairs'])
    links = json.loads(gzip.decompress((PG/'StreetLinks/groups.json.gz').read_bytes()))
    links = [g for g in links if POCKET_AREA.distance(s.Point(g['parts'][0][1:3]))<15]
    routes = json.loads(gzip.decompress((PG/'StreetLinks/paths.json.gz').read_bytes()))
    paths = [s.LineString([p[:2] for p in g['walk']]).buffer(1.13) for g in links+routes
             if POCKET_AREA.distance(s.LineString(g['walk']))<4]
    paths.extend(s.LineString(q).buffer(1.23) for q in data['walks'])
    previous = []
    for vertices in data['mesh'].values():
        tiles = s.polygons(np.array(vertices).reshape(-1,3,3)[:,:,:2]/100)
        previous.extend(tiles[s.intersects(tiles,POCKET_AREA)])
    old = s.union_all(previous)
    existing = s.union_all(paths+footprints(links))
    plazas = s.union_all([s.Polygon(a['p']) for a in plan.DATA['squares']])
    reserved = s.union_all([kerb,steps,frontage,existing.buffer(.18),old.buffer(.09),plazas.buffer(2.5),
                            PARK, MUSIC_RESERVE, *important])
    ground = POCKET_AREA.difference(reserved.buffer(.055))
    # Trim the ends at the original pavements, such that the path sweep
    # stays outside all existing shop aprons and cross-street furniture.
    clear = ground.buffer(-1.04,quad_segs=3)
    cuts = [(width,list(l.coords)) for width,pts in POCKETS
            for l in s.get_parts(s.LineString(pts).intersection(clear))
            if l.geom_type=='LineString' and l.length>5]
    main = [s.LineString(pts).buffer(width/2,quad_segs=5) for width,pts in cuts]
    for x,y,r in [(-205,349,5.9),(-139,368,3.8),(-155,533,5.3),(112,470,6.6),
                  (177,480,4.4),(231,353,4.7),(-10,554,4.6)]:
        if clear.contains(s.Point(x,y)):
            main.append(s.Point(x,y).buffer(r,quad_segs=8))
    lanes = large_parts(s.union_all(main).intersection(ground).simplify(.035),1)
    open_area = ground.difference(s.union_all([
        lanes.buffer(.36),kerb.buffer(3.1),steps.buffer(.7),frontage.buffer(2.45),
        existing.buffer(.95),PARK.buffer(.55),old.buffer(1.55),
        raised.buffer(2.1),crossings.buffer(2.1)]))
    green = open_area.buffer(-1.74,quad_segs=4).buffer(1.73,quad_segs=4)
    green = large_parts(green.simplify(.05),36)
    # Retain six metres at the commercial centreline. Use long beds only
    # on the outer face of the pavement, opposite the two small buildings.
    beds = s.union_all([s.box(-66,496.1,-54,498.62),s.box(-29,496.8,-23,499.3),
                        s.box(-44,515.9,-34,518.45),s.box(-27,516.2,-19,518.67),
                        s.box(-66.5,515.1,-58,517.63)])
    extra = beds.intersection(ground).difference(s.union_all([
        lanes.buffer(.15),old.buffer(.8),existing.buffer(.85),kerb.buffer(.83),
        raised.buffer(1.1),crossings.buffer(1.1),frontage.buffer(2.45)]))
    green = s.union_all([green,large_parts(extra.buffer(-.44).buffer(.43),4)])
    path = lanes.buffer(-.19,quad_segs=3)
    turf = green.buffer(-.16,quad_segs=3)
    edging = s.union_all([lanes.difference(path),green.difference(turf)])
    assert reserved.distance(turf) > .05 and path.distance(turf) > .12
    return dict(Grass=turf,Walk=path,Granite=edging),cuts,reserved


def finish_pockets(terrain,data):
    surfaces,cuts,reserved = pocket_spaces(data)
    for k,surface in surfaces.items():
        for g in s.get_parts(surface):
            if g.area>.0001:
                data['mesh'][k].extend(clip(terrain,g))
        print(k,round(surface.area),len(data['mesh'][k])//3,'total triangles',flush=True)
    parts = decorate(terrain,surfaces,pockets=True)
    for x0,y0,x1,y1 in [(-69,492,-16,522),(-209,323,-130,386)]:
        trees = [p for p in parts if p[0] in ('Oak','Olive','Cork') and x0<p[1]<x1 and y0<p[2]<y1]
        print('Street trees',x0,y0,len(trees),[q[1:3] for q in trees[:6]],flush=True)
        assert len(trees)>=3
    data['parts'].extend(parts)
    data['walks'] = checked_routes(terrain,data['parts'],WALKS+COURTS+cuts,
                                   s.union_all([EXTENT,UPPER,POCKET_AREA]))
    return data

# Site 30 is not a full V3 house. TierTwoLayout places a 12 x 10 m shop
# inside lot 440 at BeginPlay, with two opposing outward door leaves.
def pawn_point(u,v):
    x,y,a = plan.axes(440)
    i,j = plan.offset(a,u,v)
    return (x+i,y+j)


def pawn_rect(x0,y0,x1,y1):
    return s.Polygon([pawn_point(x,y) for x,y in
                      [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]])


def pawn_front():
    return s.union_all([pawn_rect(-6,-5,6,5),pawn_rect(-1,-6.2,1,6.2)])


def pawn_court(terrain,data):
    lines = [[(-17,-9.6),(17,-9.6)],[(-17,9.6),(17,9.6)],
             [(-9.1,-9.6),(-9.1,9.6)],[(9.3,-9.6),(9.3,9.6)],
             [(0,-9.6),(0,-12.1)],[(0,9.6),(0,12.1)]]
    paths = [(3.1,[pawn_point(*p) for p in line]) for line in lines]
    paving = s.union_all([s.LineString(pts).buffer(w/2,quad_segs=5)
                          for w,pts in paths]).intersection(pawn_rect(-18,-13,18,13))
    lawns = s.union_all([pawn_rect(-17.5,-7.42,-11.2,7.36),
                         pawn_rect(11.45,-7.5,17.55,-.62),
                         pawn_rect(11.45,1.63,17.55,7.4)]).buffer(-.83).buffer(.825)
    grass,walk = lawns.buffer(-.16),paving.buffer(-.19)
    assert pawn_front().distance(paving) > 1.5 and lawns.distance(paving)>.25
    edging = s.union_all([lawns.difference(grass),paving.difference(walk)])
    surfaces = dict(Grass=grass,Walk=walk,Granite=edging)
    for k,surface in surfaces.items():
        for g in s.get_parts(surface):
            data['mesh'][k].extend(clip(terrain,g))
    extra = decorate(terrain,surfaces)
    assert all(abs(q[1]+47.919)>10 for q in extra)
    data['parts'].extend(extra)
    data['walks'].extend(checked_routes(terrain,data['parts'],paths,s.Polygon(plan.LOTS[440]['p'])))
    return data


RESIDENTIAL = [
    # Gaia east, continuous east-west connections between the two slopes.
    (4.4,[(399,244),(425,247),(450,250),(469,250),(490,256),(515,263),(536,267),(555,270),(579,290)]),
    (3.4,[(421,247),(447,236),(475,241),(490,256)]),
    (3.2,[(435,248),(444,262),(463,266),(490,256)]),
    (3.3,[(507,261),(531,251),(546,252),(556,271)]),
    (3.5,[(512,262),(526,278),(546,285),(570,277)]),
    (3.3,[(447,263),(434.2,274.5),(432,284.5),(430,294),(426,307)]),
    (3.4,[(535,267),(527,285),(517.7,303),(512.5,313.9),(507.7,319.7)]),
    (3.1,[(546,285),(534,299),(517.7,303)]),
    # Level court at Forrester, with two distinct approaches.
    (4.1,[(-233,601),(-214,601),(-195,608),(-179,611),(-135.2,614.3)]),
    (3.5,[(-211,602),(-207,590),(-187,591),(-179,611)]),
    (3.0,[(-215,601),(-211,617),(-194,623),(-179,611)]),
    (3.3,[(-195,608),(-244,574),(-257.4,524.1)]),
    # Porto, a narrow upper terrace with broad turning room below it.
    (4.3,[(150.8,-349.2),(173,-327),(204,-326),(217,-325),(245,-322),(273,-321),(294,-318)]),
    (3.5,[(196,-326),(204,-336),(225,-339),(242,-322)]),
    (3.3,[(190,-326),(207,-313),(230,-314),(245,-322)]),
    (3.6,[(217,-325),(192.5,-356.9)]),
    (3.5,[(245,-322),(252,-334),(277,-328),(294,-318),(279,-310),(262,-314),(245,-322)]),
]
LANDINGS = [(450,250,5.15),(535,267,4.6),(-195,608,6.25),(217,-325,4.35)]
NORTH = [
    # Two terraces close to the shopping street.
    (4.1,[(337,-523),(351,-530),(360,-532),(375,-531),(391,-538)]),
    (3.4,[(345,-527),(353,-543),(370,-544),(384,-535)]),
    (3.2,[(340,-524),(350,-515),(369,-518),(378,-531)]),
    (3.2,[(350,-515),(339,-510),(328,-510),(326,-508),(322,-489),(319,-486),(303,-487.9)]),
    (3.5,[(360,-532),(377,-516),(377,-512),(383,-506),(388.2,-482)]),
    # Upper and lower lanes behind the eastern waterfront.
    (3.7,[(495,-248),(516,-254),(537,-257),(550,-262),(567,-258),(580,-253)]),
    (3.4,[(514,-253),(524,-267),(544,-273),(557,-269),(567,-258)]),
    (3.3,[(526,-255),(539,-244),(552,-245),(563,-259)]),
    (3.6,[(550,-262),(572,-237),(578.2,-213.1)]),
    (3.3,[(550,-262),(553,-279),(567,-293),(567,-303),(556.5,-316)]),
    # Tie the west steps into the existing crossing through court 34.
    (3.8,[(-206.7,-319.4),(-188,-318),(-175,-315),(-166.4,-311.8)]),
    (3.0,[(-202,-319),(-194,-330),(-181,-328),(-174,-315)]),
    (3.3,[(-202,-319),(-196,-310),(-187,-306),(-175,-315)]),
    (3.1,[(-187,-306),(-176.4,-300.8)]),
    (3.4,[(-206.7,-319.4),(-218,-321),(-244,-347),(-244,-362),(-247,-365),(-247.2,-370.9)]),
]
NORTH_LANDINGS = [(360,-532,5.1),(550,-262,4.35),(-188,-318,3.8)]


def residential_courts(terrain,data,north=False):
    """Open residential courts with a pair of flanks around the shaded beds."""
    from plan_links import facades
    sys.path.insert(0,str(PG/'Selling'))
    import selling

    def load(file):
        return json.loads(gzip.decompress((PG/(file+'.json.gz')).read_bytes()))

    anchors = [s.Point(x,y) for x,y in [(540,269),(450,250),(-195,608),(217,-325)]]
    paths = RESIDENTIAL
    plazas = LANDINGS
    if north:
        anchors = [s.Point(p) for p in [(360,-532),(550,-262),(-188,-318)]]
        paths = NORTH
        plazas = NORTH_LANDINGS
    ext = s.union_all([p.buffer((24 if i!=1 else 28) if north else (28 if i<2 else 23)) for i,p in enumerate(anchors)]+[
        s.LineString(line).buffer(10.3,quad_segs=4) for width,line in paths])
    original = load('StreetLinks/groups')
    blocks = load('Districts/Blocks/blocks')
    game = json.loads((PG/'River/game.json').read_bytes())
    # Preserve the street apron, the active doors and both existing approaches
    # to every truck. Unloaded original lots stay protected for future revisions.
    structures, approaches, ramps = [], [MUSIC_RESERVE], []
    for i,lot in enumerate(plan.LOTS):
        poly = s.Polygon(lot['p'])
        if poly.distance(ext)>30:
            continue
        structures.append(poly)
        if i in game['reserved'] or i in facades.RUNTIME_SITES or lot['accessible'] or lot['interior']:
            approaches.append(poly.buffer(7.5))
        elif lot['kind']=='scenery':
            for key, (x,y,z,w,d,h,angle) in facades.parts(i,lot):
                if key=='Door0':
                    u,v = plan.offset(angle,0,8)
                    ramps.append(s.LineString([(x,y),(x+u,y+v)]).buffer(1.7))
    houses = s.union_all(structures)
    approaches.extend([s.box(75,-332,161,-205),s.box(112,-363,144,-332),s.box(381,-194,419,194)])
    if north:
        approaches.extend([s.box(428,-601,549,-485),s.box(281,-579,338,-530),
                           s.box(-21,-373,22,-129),s.box(62,-377,174,-179)])
    approaches.extend(s.Polygon(p).buffer(12) for p in plan.outlines().values() if p)
    approaches.extend(s.Polygon(p).buffer(7) for p in selling.exclusions())
    approaches.extend(s.Polygon(a['p']).buffer(3) for a in plan.DATA['squares'])
    approaches.extend(s.Point(a['x'],a['y']).buffer(8)
        for k in ('sitios','lojas','caixas','entradas','paragens','cais') for a in game[k])
    approaches.extend(s.Point(*p[:2]).buffer(5) for g in
        json.loads((PG/'River/arrivals.json').read_bytes()) for p in g['slots'])
    roads = plan.DATA['roads']+plan.DATA['access']
    road = s.union_all([s.LineString(r['p']).buffer(max(r['w']*.5,r['w']*.32+2.55)) for r in roads])
    furniture = []
    for g in original+load('StreetLinks/paths'):
        ln = s.LineString([p[:2]for p in g['walk']])
        if ln.distance(ext)<8:
            ramps.append(ln.buffer(1.25))
            if 'bounds' in g:
                furniture.append(s.box(*g['bounds']).buffer(.38))
    for obj in [data,*blocks['sites']]:
        for pts in obj.get('routes',obj.get('walks',[])):
            ln = s.LineString([p[:2] for p in pts])
            if ln.distance(ext)<7:
                ramps.append(ln.buffer(1.35))
        for kind,x,y,z,yaw,w,b,h in obj['parts']:
            if ext.distance(s.Point(x,y))<10:
                furniture.append(s.Point(x,y).buffer(max(.8,math.hypot(w,b)*.54)))
    old = []
    for area in [data,blocks]:
        for vertices in area['mesh'].values():
            tiles = s.polygons(np.asarray(vertices).reshape(-1,3,3)[:,:,:2]/100)
            old.extend(tiles[s.intersects(tiles,ext.buffer(5))])
    reserved = s.union_all([poly for poly in approaches if poly.distance(ext)<10])
    fixed = s.union_all([houses,*furniture])
    existing = s.union_all([*old,*ramps])
    # Keep path paving on the original backlot surfaces and finish flush
    # at public kerbs. No trim or planting covers existing paving.
    lines = [s.LineString(pts) for _,pts in paths]
    centre = s.union_all(lines)
    free = s.union_all([fixed.buffer(1.65),reserved.buffer(.4),road.buffer(-.2)])
    cuts = [(w,list(seg.coords)) for ln,(w,_) in zip(lines,paths)
            for seg in s.get_parts(ln.difference(free)) if seg.length>5]
    paths = cuts
    lines = [s.LineString(pts) for _,pts in paths]
    centre = s.union_all(lines)
    print("Gates",len(paths),[(i,round(q.distance(road),2)) for i,q in enumerate(lines) if q.distance(road)<8],flush=True)
    networks = list(s.get_parts(centre.buffer(.7)))
    assert len(networks)==3, ('Disconnected residential links',len(networks))
    for network in networks:
        assert len(network.interiors)>=2 and network.distance(road)<.1
        print("Linked",network.bounds,len(network.interiors),"rings",round(network.distance(road),2),flush=True)
    assert centre.distance(fixed)>1.35 and centre.distance(reserved)>.03
    hard = s.union_all([fixed.buffer(.34),existing.buffer(.12),road,reserved])
    ground = ext.difference(hard.buffer(.06))
    plazas = [s.Point(x,y).buffer(r,quad_segs=8) for x,y,r in plazas]
    lanes = s.union_all([ln.buffer(w/2,quad_segs=4,join_style='round')
        for ln,(w,_) in zip(lines,paths)]+plazas).intersection(ground)
    lanes = large_parts(lanes.simplify(.035).buffer(-.18,quad_segs=3).buffer(.18,quad_segs=3),4)
    opened = ground.difference(s.union_all([
        lanes.buffer(.45),centre.buffer(2.07),road.buffer(1.45),existing.buffer(1.5),
        houses.buffer(3.55),reserved.buffer(1.35),fixed.buffer(1.65)]))
    green = large_parts(opened.buffer(-1.92,quad_segs=4).buffer(1.91,quad_segs=4).simplify(.05),41)
    foot,turf = lanes.buffer(-.19,quad_segs=3),green.buffer(-.16,quad_segs=3)
    trim = s.union_all([lanes.difference(foot),green.difference(turf)])
    assert hard.distance(turf)>.05 and turf.distance(foot)>.1
    surfaces = dict(Grass=turf,Walk=foot,Granite=trim)
    parts = []
    species = json.loads((ROOT/'Assets/Environments/Pipas/TreesV2/report.json').read_bytes())
    # Use local ground contours for covers. Keep the two open movement
    # corridors wide enough for a trailing camera, with trunks outboard.
    for patch in s.get_parts(ext):
        zone = {k:v.intersection(patch.buffer(.1)) for k,v in surfaces.items()}
        for p in decorate(terrain,zone,pockets=True):
            kind,x,y,z,yaw,w,d,h = p
            if kind in ('Oak','Olive','Cork'):
                bounds = species['SM_'+kind][0]['source_bounds_cm']
                radius = max(abs(n) for a in bounds[:2]for n in a)*w/100
                if s.Point(x,y).distance(centre)<radius+.5 or s.Point(x,y).distance(houses)<radius+.4:
                    continue
            parts.append(p)
    physical = footprints([dict(parts=parts)])[0]
    trunks = [s.Point(x,y).buffer(.32*w) for k,x,y,_,_,w,d,h in parts if k in ('Oak','Olive','Cork')]
    solid = s.union_all([physical,*trunks])
    print("Courts",len(parts),len(trunks),"new passage",centre.distance(solid),flush=True)
    for p in anchors:
        print("Nearby",p,Counter(row[0] for row in parts if p.distance(s.Point(row[1:3]))<30),flush=True)
    assert centre.distance(solid)>1.85
    assert min(solid.distance(q) for q in (road,existing,houses,reserved))>1.15
    walks = checked_routes(terrain,parts,paths,ext)
    for pts in walks:
        a = np.asarray(pts)
        grade = np.max(np.abs(np.diff(a[:,2]))/np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))
        assert grade<.34, ('Approach slope',grade)
    for k,surface in surfaces.items():
        before = len(data['mesh'][k])
        for g in s.get_parts(surface):
            if g.area>.0001:
                data['mesh'][k].extend(clip(terrain,g))
        print(k,round(surface.area),(len(data['mesh'][k])-before)//3,'new triangles',flush=True)
    data['parts'].extend(parts)
    data['walks'].extend(walks)
    if not north:
        return residential_courts(terrain,data,north=True)
    return data



def garden_islands(terrain, data):
    """Fit granite beds to the last open residential gaps, facing the nearest house."""
    # The clear radii exclude roads, entrances, sale windows, public routes,
    # earlier planting and landmark approaches. Leave two passages around every bed.
    pockets = [
        (103, -339.87, 613.48, 13.62), (151, 507.12, 404.34, 12.94),
        (23, -116.72, -298.50, 12.90), (258, -518.13, -348.50, 11.70),
        (177, 366.36, 248.06, 11.58), (74, -430.70, 252.07, 9.59),
        (71, -523.12, 255.42, 8.36), (176, 305.80, 236.03, 7.12),
        (281, -433.62, -236.74, 6.61), (355, 228.74, -244.70, 5.89),
        (196, 298.37, -218.33, 5.06), (416, 41.55, -178.82, 5.04),
        (86, -520.48, 333.01, 5.02),
    ]
    beds = []
    rng = random.Random(5167)
    def part(kind,pos,z,yaw,w,d,h):
        data['parts'].append([kind, *[round(float(a),5) for a in (*pos,z,yaw,w,d,h)]])
    def plant(kind,pos,size):
        z=terrain.sample([pos])[0]
        part(kind,pos,z-.045,rng.uniform(-180,180),size,size,size)

    for lot,x,y,r in pockets:
        c=np.array([x,y])
        a,b,d,e=terrain.sample([c+[1,0],c-[1,0],c+[0,1],c-[0,1]])
        house=s.Polygon(plan.LOTS[lot]['p'])
        face=np.asarray(s.shortest_line(s.Point(c),house).coords[-1])-c
        yaw=math.atan2(b-a,d-e) if math.hypot(a-b,d-e)>.04 else math.atan2(-face[0],face[1])
        along=np.array([math.cos(yaw), math.sin(yaw)])
        front=np.array([-along[1],along[0]])
        if np.dot(front,face)<0:
            front*=-1
        yaw=math.degrees(yaw)
        half=min(9.,(r-2.20)*.87)
        width=half*(.50 if lot%2 else .54)
        grade=math.hypot(a-b,d-e)*.5
        print("Planting",lot,"grade",round(grade,3),flush=True)
        assert grade<.30, (lot,grade)
        # Rounded ends keep the flanking turn clear, even at the narrowest patch.
        bed=rect(c,along,2*(half-.55*width),.9*width).buffer(.55*width,quad_segs=5)
        turf=bed.buffer(-.15,quad_segs=4)
        assert bed.within(s.Point(c).buffer(r-2.1))
        assert not any(bed.distance(other)<3.5 for other in beds)
        beds.append(bed)
        data['mesh']['Grass'].extend(clip(terrain,turf))
        data['mesh']['Granite'].extend(clip(terrain,bed.difference(turf)))
        if half>3.1:
            length=min(5.3,1.02*half)
            seat=c+front*(width-.70)+along*((.20 if lot%2 else -.20)*half)
            line=rect(seat,along,length+.08,.58)
            assert turf.contains(line)
            heights=terrain.sample(np.asarray(line.exterior.coords))
            bottom=min(heights)-.075
            top=max(heights)+(.61 if lot%3 else .88)
            assert top-bottom<1.38,(lot,top-bottom)
            part('Wall',seat,(top-.10+bottom)*.5,yaw,length,.49,top-.10-bottom)
            part('Coping',seat,top-.05,yaw,length+.075,.575,.10)
        stems=[]
        for i,k in enumerate((-.54,.50) if half>6.0 else (0.,)):
            pos=c+along*half*k-front*(.29*width)
            plant(('Oak','Olive','Cork')[(lot+i)%3],pos,1.48 if r>10 else 1.16)
            stems.append(pos)
        for u in np.arange(-half+.72,half-.61,1.05):
            v=width*rng.uniform(-.72,.05)
            pos=c+along*u+front*v
            if (turf.contains(s.Point(pos).buffer(.36)) and
                    min(np.linalg.norm(pos-t) for t in stems)>.74):
                plant(rng.choice(('Shrub','Rosemary')),pos,rng.uniform(.63,.98))
    return join_gardens(terrain,data,beds)

def join_gardens(terrain,data,beds):
    """Continue the stone pavements to both edges of each planted court."""
    from plan_links import facades, SPECIAL
    reserved=set(json.loads((PG/'River/game.json').read_bytes())['reserved']) | SPECIAL | set(facades.RUNTIME_SITES)
    sys.path.insert(0,str(PG/'Selling'))
    import selling

    def load(file):
        return json.loads(gzip.decompress((PG/(file+'.json.gz')).read_bytes()))
    groups=load('StreetLinks/groups')
    lanes=load('StreetLinks/paths')
    blocks=load('Districts/Blocks/blocks')
    roads=plan.DATA['roads']+plan.DATA['access']
    road=s.union_all([s.LineString(r['p']).buffer(max(.5*r['w'],.32*r['w']+2.55)) for r in roads])
    buildings=[s.Polygon(h['p']) for h in plan.LOTS]
    avoid=[*buildings,*[s.Polygon(p).buffer(6) for p in plan.outlines().values() if p],
           *[s.Polygon(p).buffer(3) for p in selling.exclusions()],
           *[s.Polygon(sq['p']).buffer(2) for sq in plan.DATA['squares']]]
    existing=[*footprints(groups),*footprints(blocks['sites']),footprints([data])[0]]
    existing.extend(s.Point(x,y).buffer(.31*w) for k,x,y,z,yaw,w,b,h in data['parts']
                    if k in ('Oak','Olive','Cork'))
    bounds=s.union_all([*avoid,*existing])
    # Original paving and clipped beds must retain their exact material borders.
    layers=[*data['mesh'].values(),*blocks['mesh'].values()]
    layers.extend(lane[k] for lane in lanes for k in ('Walk','Granite'))
    faces=s.polygons(np.concatenate([np.asarray(v).reshape(-1,3,3)[:,:,:2] for v in layers])*.01)
    tiles=s.STRtree(faces)
    target=s.union_all([road,*[s.LineString([p[:2]for p in g['walk']]).buffer(.85) for g in lanes],
                           *[s.LineString([p[:2]for p in route]).buffer(.88) for route in data['walks']],
                           *[s.LineString([p[:2]for p in route]).buffer(.88)
                             for group in blocks['sites'] for route in group['routes']]])
    # An approach starts in a ring and ends on the first pavement along its ray.
    paved=[]
    walks=[]
    flanking_paths=[]
    routes=[]
    obstacles=s.union_all([bounds.buffer(1.48),*[b.buffer(1.25)for b in beds]])
    s.prepare(obstacles)
    for i,bed in enumerate(beds):
        rim=bed.buffer(2.92,quad_segs=3)
        opening=rim.difference(bed)
        walkway=bed.buffer(1.51,quad_segs=3).exterior
        xy=np.array(bed.centroid.coords[0])
        candidates=[]
        angles=np.arange(0,math.tau,math.pi/90)
        rays=s.linestrings([[xy,xy+np.array((math.cos(a),math.sin(a)))*70] for a in angles])
        hits=s.intersection(target,rays)
        for a,ray,hit in zip(angles,rays,hits):
            if hit.is_empty:continue
            travel=s.shortest_line(bed.centroid,hit).length
            start=ray.intersection(walkway)
            if start.is_empty or travel<start.distance(bed.centroid)+.75:continue
            line=s.LineString([start,ray.interpolate(travel+.65)])
            if s.intersects(obstacles,line):continue
            room=min(4,line.distance(bounds))
            candidates.append((line.length-3*room,a,line))
        chosen=[]
        for _,a,line in sorted(candidates):
            if len(chosen)>=3 or any(abs(math.remainder(a-b,math.tau))<1.32 for b in chosen):continue
            chosen.append(a)
            walks.append((2.72,list(line.coords)))
            paved.append(line.buffer(1.36,quad_segs=4))
        if len(chosen)<2:
            flanks=[]
            for a in angles[::3]:
                if any(abs(math.remainder(a-b,math.tau))<1.38 for b in chosen):continue
                t=np.array([math.cos(a),math.sin(a)])
                ray=s.LineString([xy,xy+70*t])
                start=ray.intersection(walkway)
                if start.is_empty:continue
                for extra in (4.,9.,15.,23.,31.,41.):
                    p=np.array(start.coords[0])+extra*t
                    if s.intersects(obstacles,s.LineString([start,p])):break
                    edge=s.shortest_line(s.Point(p),target)
                    if edge.length<1 or edge.length>60: continue
                    v=np.asarray(edge.coords[-1])-p
                    u=v/np.linalg.norm(v)
                    if np.dot(u,t)<-.4:continue
                    line=s.LineString([start,p-t*1.6,p+(u-t)*.4,p+u*min(1.6,edge.length),p+v+u*.48])
                    if s.intersects(obstacles,line):continue
                    flanks.append((line.length+6*(1.-np.dot(u,t))-min(4,line.distance(bounds)),a,line))
            for _,a,line in sorted(flanks,key=lambda q:q[0]):
                if len(chosen)>=2:break
                if any(abs(math.remainder(a-b,math.tau))<1.38 for b in chosen):continue
                if line.distance(ARRABIDA)<1.36:
                    # The west flank of the Arrabida pier narrows between
                    # its base and lot 72. Follow the open stone passage.
                    assert line.distance(s.Point(-484,272))<1.32
                    east=[line.coords[-2],(-483.34,267.26),(-481.94,269.4),
                          (-481.72,270.47),(-481.58,271.72),(-481.58,273.5),
                          (-481.88,274.84),(-483.22,280.02)]
                    # Let a second player round the pier under cover and
                    # rejoin the path before the street without doubling back.
                    flank=s.LineString(east)
                    assert flank.distance(ARRABIDA)>.85 and flank.distance(bounds)>.84
                    flanking_paths.append((2.72,east))
                    paved.append(flank.buffer(1.36,quad_segs=4))
                    line=s.LineString([*list(line.coords)[:-1],(-485.74,269.1),
                         (-486.04,270.43),(-486.04,273.39),(-485.77,274.03),
                         (-484.91,275.32),(-483.22,280.02),line.coords[-1]])
                    assert line.distance(bounds)>.7 and line.distance(ARRABIDA)>.7
                chosen.append(a)
                walks.append((2.72,list(line.coords)))
                paved.append(line.buffer(1.36,quad_segs=4))
        routes.append(len(chosen))
        walks.append((2.82,list(walkway.coords)))
        paved.append(opening)
        # Match doors on the same parcel, leaving ground and door collisions untouched.
        options=[]
        for j,h in enumerate(plan.LOTS):
            if h['kind']!='scenery' or j in reserved or j in plan.outlines() or buildings[j].distance(rim)>17:continue
            for key,(x,y,z,w,d,height,angle) in facades.parts(j,h):
                if key!='Door0':continue
                door=s.Point(x,y)
                if door.distance(rim)>16:continue
                dx,dy=plan.offset(angle,0,2.4)
                corner=s.Point(x+dx,y+dy)
                if corner.distance(buildings[j])<1.96: continue
                leg=s.shortest_line(corner,walkway)
                if s.intersects(obstacles,leg) or leg.length>17:continue
                if leg.distance(road)<.1:continue
                options.append((leg.length,s.LineString([door,corner,leg.coords[-1]])))
        for _,line in sorted(options,key=lambda pair:pair[0])[:3]:
            paved.append(line.buffer(1.17,quad_segs=3,join_style='round'))
    # Close paving seams at the approaches joining a planted court and an earlier street passage.
    for i in range(84,116):
        route=data['walks'][i]
        line=s.LineString([p[:2]for p in route])
        for site in blocks['sites']:
            for pts in site['routes']:
                other=s.LineString([p[:2]for p in pts])
                if line.distance(other)>1.1:continue
                shared=line.intersection(other.buffer(1.65))
                if shared.is_empty:continue
                proposal=shared.buffer(4.15,quad_segs=5).difference(bounds.buffer(.38))
                paved.append(proposal)
    # Enclose the fork in a single granite landing across the earlier North court.
    paved.append(s.Polygon([(237.6,-325.1),(239.2,-328.9),(246.5,-329.4),
                            (248.8,-325.4),(247.9,-321.7),(244.8,-317.5),(239.6,-317.9)])
                .buffer(.55,quad_segs=3).difference(bounds.buffer(.38)))
    assert len(routes)==len(beds) and min(routes)>=1 and sum(routes)>=26, routes
    print('Garden mouths',routes,flush=True)
    walks.extend(flanking_paths)
    mask=s.union_all(paved).difference(s.union_all([road,bounds.buffer(.04),ARRABIDA.buffer(.04),*beds]))
    select=tiles.query(mask,predicate='intersects')
    old=s.union_all(faces[select])
    mask=mask.difference(old.buffer(.007,quad_segs=2))
    total=0.
    for patch in s.get_parts(mask):
        if patch.area<.095:continue
        surface=patch.simplify(.003).buffer(-.035,quad_segs=2).buffer(.034,quad_segs=2).intersection(patch)
        for section in s.get_parts(surface):
            if section.area<.08:continue
            inner=section.buffer(-.155,quad_segs=2)
            for k,shape in [('Walk',inner),('Granite',section.difference(inner))]:
                for poly in s.get_parts(shape):
                    if poly.area>.002:
                        data['mesh'][k].extend(clip(terrain,poly))
                        total+=poly.area
    print('Paving',round(total,1),flush=True)
    extent=s.union_all([s.LineString(pts).buffer(1.5) for w,pts in walks])
    recorded=checked_routes(terrain,data['parts'],walks,extent)
    data['walks'].extend(recorded)
    return data


if __name__ == '__main__':
    data = generate()
    payload = json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    (HERE/'morro_walk.json.gz').write_bytes(gzip.compress(payload,mtime=0))
