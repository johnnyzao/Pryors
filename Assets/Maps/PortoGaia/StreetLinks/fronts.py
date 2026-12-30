"""Fit V3 side elevations to the blind bays adjoining Porto's lanes.

Run in desktop Python to bake fronts.json.gz. The editor uses only the baked
list, and checks for the original solid wall and V3 plinth before placement.
"""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
RIVER = HERE.parent / 'River'
FILE = HERE / 'fronts.json.gz'
TAG = 'PortoFronts'
ART = '/Game/Pryors/Art/Town/PortoV3/SM_'
PALETTE = '/Game/Pryors/Art/Foz/M_Street'
IRON = '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'
CUBE = '/Engine/BasicShapes/Cube'
COLORS = ('ivory', 'sand', 'salmon', 'oat', 'pearl')


def unpack(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def bake():
    import numpy as np
    import shapely as s
    from plan_links import Layout, districts, facades, rect, normal
    from through_routes import footprints
    from Districts import skyline
    storeys = skyline.select()
    slopes = skyline.hillside()

    kit = json.loads((RIVER / 'Facades/kit.json').read_bytes())
    bounds = {}
    for kind, faces in kit.items():
        points = np.array([v for triangle, uv in faces for v in triangle])
        bounds[kind] = points.min(0), points.max(0)
    city = Layout()
    laundry = {int(row[0]) for row in json.loads((RIVER / 'Laundry/streets.json').read_bytes())}
    laundry.update((270, 271, 279))
    # Refit the lower rows on the closed industrial shells. Restrict changes
    # to the downhill openings. Keep their side fittings and rooftops intact.
    downhill_only = slopes - city.active
    eligible = (city.active - laundry) | slopes
    groups = unpack(HERE / 'groups.json.gz')
    objects = s.STRtree(footprints(groups))
    routes = unpack(HERE / 'paths.json.gz')
    lanes = s.STRtree([s.LineString([p[:2] for p in r['walk']]) for r in routes])
    courts = s.STRtree([s.box(*g['bounds']) for g in groups])
    result = []
    for i in sorted(eligible):
        lot = dict(city.lots[i], floors=storeys.get(i,city.lots[i]['floors']))
        if 'cellar' in lot['name'].lower() or lot['interior'] or lot['accessible']:
            continue
        assert i not in districts.outlines() and i not in facades.RUNTIME_SITES
        cx, cy, angle = districts.axes(i)
        a, b, c = lot['p'][:3]
        width, depth = math.dist(a, b), math.dist(b, c)
        base = lot['base']
        top = base + lot['floors'] * 3.35 + .55
        pieces, links = [], set()
        drained = False
        for side in (() if i in laundry or i in downhill_only else (1, 3)):
            yaw = angle + side * 90
            t = np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw))])
            n = normal(t)
            origin = [cx, cy] + n * (width / 2)
            exposure = rect(origin + n * 3, t, depth + 2, 6)
            near = lanes.query(exposure, predicate='intersects')
            busy = len(near) or len(courts.query(exposure, predicate='intersects'))
            rng = random.Random(96233 * i + 8317 * side)
            landmark = min(math.hypot(cx-x,cy-y) for x,y in (
                districts.JUNCTION[:2],districts.STADIUM[:2],districts.MUSIC[:2],
                *(districts.axes(spec[0])[:2] for i,spec in districts.SITES.items() if i!=22)
            )) < 88.
            if not busy and not landmark and rng.random() < .62:
                continue
            before = len(pieces)
            occupied = []

            def aperture(kind, u, z, w, h):
                (left, _, sill), (right, _, lintel) = bounds[kind]
                return s.box(u + left*w, z + sill*h, u + right*w, z + lintel*h)

            # The original V3 centre bay is asymmetric on an even division.
            # Measure every piece instead of assuming it lies on the centreline.
            for kind, (x, y, z, w, d, h, az) in facades.parts(i, lot):
                if kind in bounds and kind != 'Gable' and abs(az-yaw) < .001:
                    occupied.append(aperture(kind, ([x, y]-origin) @ t, z, w, h))

            def room(panel):
                left, sill, right, head = panel.bounds
                if left < -depth/2+.18 or right > depth/2-.18 or head > top-.36:
                    return
                if any(old.distance(panel) < .36 for old in occupied):
                    return
                strip = rect(origin + t*((left+right)/2) + n*.14, t, right-left, .28)
                if len(city.protected.query(strip, predicate='intersects')):
                    return
                if len(objects.query(strip, predicate='dwithin', distance=.35)):
                    return
                if len(lanes.query(strip, predicate='dwithin', distance=.98)):
                    return
                if any(j != i for j in city.houses.query(strip, predicate='dwithin', distance=2.2)):
                    return
                return city.sample(strip)

            def add(kind, u, out, z, w, d, h):
                p = origin + t*u + n*out
                pieces.append([kind, *[round(float(x), 6) for x in (*p, z, yaw, w, d, h)]])

            def opening(kind, u, z, w, h):
                panel = aperture(kind, u, z, w, h)
                heights = room(panel)
                if heights is None or max(heights) > panel.bounds[1]-.17:
                    return
                vent = kind == 'Vent'
                add(kind, u, .05 if z < base else .018, z, w, .76 if vent else .46, h)
                occupied.append(panel)

            # Match the existing lintels. Some yards keep a blank service wall
            # with only barred vents at the lower floor or on an exposed plinth.
            slots = max(2, round(depth / 4.7))
            centres = [(j+.5) * depth/slots - depth/2 for j in range(slots)]
            rng.shuffle(centres)
            style = rng.choice(('Window0', 'Window2', 'Window3', 'Window4', 'Window5'))
            width_factor = rng.choice((.80, .89, .95))
            high = rng.random() < (.80 if len(near) else .56) or landmark
            limit = 3 if landmark or len(near) else 2 if busy else 1
            for u in centres:
                if not limit:
                    break
                start = len(pieces)
                if i not in slopes and base-lot['low'] > 1.6:
                    opening('Vent', u, base - 1.36, .82, .9)
                if rng.random() < (.33 if high else .85):
                    opening('Vent', u, base + 1.62, .94, 1.1)
                elif high:
                    opening(rng.choice(('Window2', 'Window3')), u, base+.98, width_factor, .92)
                if high:
                    for floor in range(1, lot['floors']):
                        kind = rng.choice((style, style, 'Window1', 'Window2'))
                        opening(kind, u, base+.87+3.35*floor, width_factor, 1.)
                if len(pieces) > start:
                    limit -= 1

            # Folded metal downpipe. The head fits beneath the cornice and
            # straps bridge the gap to the plaster at each floor slab.
            if not drained and rng.random() < (.81 if len(near) else .34):
                for sign in rng.sample((-1, 1), 2):
                    u = sign * (depth/2 - rng.uniform(.38, .67))
                    slot = s.box(u-.15, lot['low']-1, u+.15, top-.37)
                    heights = room(slot)
                    if heights is None or np.ptp(heights) > .16:
                        continue
                    low, high = min(heights)-.04, top-.46
                    if high-low < 3.:
                        continue
                    add('Iron', u, .092, (low+high)/2, .108, .104, high-low)
                    add('Iron', u, .09, high+.06, .216, .185, .156)
                    add('Iron', u, .089, high+.106, .255, .212, .036)
                    add('Iron', u, .09, low+.38, .142, .14, .76)
                    add('Iron', u, .076, low+.755, .17, .187, .063)
                    for z in np.arange(top-1.03, low+1.18, -3.35):
                        add('Iron', u, .075, z, .15, .175, .058)
                    drained = True
                    break
            if len(pieces) != before:
                links.update(map(int, near))
        if i in slopes:
            # Continue the original window grid below the uphill entrance floor.
            # Clear both the doorway and the *higher* end of each sill on a hill.
            # Hairline metallic downpipes and service vents keep their own bays.
            for side in range(4):
                yaw = angle + side * 90
                t = np.array(districts.offset(yaw, 1, 0))
                n = normal(t)
                span, reach = (depth, width) if side%2 else (width, depth)
                origin = [cx, cy] + n * (reach / 2)
                slots = max(1, int(span / (4.1 if side%2==0 else 4.8)))
                entry, dz = facades.DOORS.get(f'{i}/{side}', (-1, 0))
                for j in range(slots):
                    u = (j+.5)*span/slots-span/2
                    p = origin + t*u + n*.025
                    sample = city.floor.sample([p+t*v+n*.18 for v in (-1.1,0.,1.1)])
                    if sample is None:
                        continue
                    threshold = max(sample)
                    if side%2==0 and j==entry:
                        threshold = max(threshold, base+dz+3.03)
                    # The existing door can be far below the top of the hill.
                    # Restore the missing bay directly above it in that case.
                    first = 0 if side%2==0 and j==entry and dz < -2.7 else 1
                    for level in range(first, 1+math.ceil((base-lot['low'])/3.35)):
                        z = base + .87 - 3.35*level
                        if z < threshold + .4:
                            break
                        seed = (i*23+side*7+j*3+level*5) % 13
                        kind = ('Window2','Window1','Window3','Window1','Window0')[seed%5]
                        # The door lintel is the only opening crossing a storey.
                        # Below-grade bays must not project into adjoining walls.
                        strip = rect(p+.11*n, t, 2.4, .26)
                        if any(h != i for h in city.houses.query(strip, predicate='dwithin',distance=.45)):
                            break
                        pieces.append([kind,*[round(float(k),6) for k in (*p,z,yaw,.94,.52,.97)]])
        # A small number of clay-capped flues break the long identical ridges.
        # Both roof slopes meet 1.30 m above the original V3 cornice. Stay
        # clear of the ridge and eaves even on the narrowest end houses.
        rng = random.Random(i*32957+5437)
        if i not in laundry and i not in downhill_only and width>8 and depth>7 and rng.random() < (.68 if landmark else .44):
            u = rng.choice((-1,1)) * (width/2-rng.uniform(1.7,3.2))
            v = rng.choice((-1,1)) * depth*rng.uniform(.14,.29)
            surface = top+1.30*(1-2*abs(v)/depth)+.12*math.hypot(1,2.60/depth)
            size = rng.uniform(.86,1.05)
            dx,dy = districts.offset(angle,u,v)
            pieces.append(['Chimney',cx+dx,cy+dy,surface-.08,angle,size,size,size])
        if pieces:
            result.append(dict(lot=i, wall=[cx, cy, angle, width, depth, top],
                               routes=sorted(links), parts=pieces))
    return result


def report(fronts):
    counts = Counter(k for f in fronts for k, *_ in f['parts'])
    banks = Counter('Ribeira' if f['wall'][1] < 0 else 'Gaia' for f in fronts)
    routes = {route for f in fronts for route in f['routes']}
    kit = json.loads((RIVER / 'Facades/kit.json').read_bytes())
    tris = sum(n * (12 if k == 'Iron' else 48 if k=='Chimney' else len(kit[k])) for k, n in counts.items())
    return dict(lots=len(fronts), banks=dict(banks), routes=len(routes),
                by_lane=sum(bool(f['routes']) for f in fronts),
                instances=sum(counts.values()), pieces=dict(counts), triangles=tris)


def supports(fronts, survey):
    """Only keep unchanged solid shells with the original plinth and elevation."""
    table = {(round(f['wall'][0]), round(f['wall'][1])): f for f in fronts}
    assert len(table) == len(fronts)
    occupied = defaultdict(set)
    for key, (x, y, z, yaw, w, d, h) in survey:
        f = table.get((round(x), round(y)))
        if f is None:
            continue
        i = f['lot']
        a, b, angle, width, depth, top = f['wall']
        if math.hypot(a-x, b-y) > .002 or abs(math.remainder(angle-yaw, 360)) > .002:
            continue
        stone = key == 'Stone_granite'
        extra = .09 if stone else 0
        if abs(width+extra-w) > .002 or abs(depth+extra-d) > .002:
            continue
        if stone or (key == COLORS[i % 5] and abs(z+h/2-top) < .002):
            occupied[i].add(key)
    return [f for f in fronts if len(occupied[f['lot']]) == 2]


def records(ue, actors):
    for actor in actors:
        fields = actor.get_actor_label().split()
        if len(fields) != 4 or not isinstance(actor, ue.PryorsScenery):
            continue
        kind = fields[1]
        if fields[:2] == ['Street', 'Stone_granite'] and actor.actor_has_tag('PortoStreetV3'):
            pass
        elif fields[0] != 'Porto' or kind not in COLORS:
            continue
        c = actor.get_editor_property('pieces')
        if not c.get_editor_property('visible') or c.is_query_collision_enabled() != (kind in COLORS):
            continue
        for j in range(c.get_instance_count()):
            t = c.get_instance_transform(j, world_space=True)
            p, v = t.translation, t.scale3d
            yield kind, (p.x/100, p.y/100, p.z/100, t.rotation.rotator().yaw, v.x, v.y, v.z)


def batches(fronts):
    groups = defaultdict(list)
    for f in fronts:
        for kind, x, y, *row in f['parts']:
            bank = 'Ribeira' if y < 0 else 'Gaia'
            groups[f'{TAG} {kind} {bank} {int(x >= 0)}'].append((x, y, *row))
    return groups


def assets(label):
    kind = label.split()[1]
    if kind=='Chimney':
        return '/Game/Pryors/Art/Foz/SM_Street_Chimney', PALETTE
    return (CUBE, IRON) if kind == 'Iron' else (ART + kind, PALETTE)


def place(ue):
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    current = actors.get_all_level_actors()
    plan = supports(unpack(FILE), records(ue, current))
    assert plan, 'No original Porto walls to detail'
    old = [a for a in current if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    for label, rows in sorted(batches(plan).items()):
        mesh, material = map(ue.EditorAssetLibrary.load_asset, assets(label))
        assert mesh and material, label
        actor = actors.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(label)
        actor.set_editor_property('tags', ['FozWorld', TAG])
        c = actor.get_editor_property('pieces')
        c.set_static_mesh(mesh)
        c.set_material(0, material)
        c.set_cast_shadow(False)
        c.set_collision_profile_name('NoCollision')
        actor.set_actor_enable_collision(False)
        c.set_cull_distances(12500, 16000)
        transforms = [ue.Transform(location=ue.Vector(100*x, 100*y, 100*z),
                                   rotation=ue.Rotator(yaw=a), scale=ue.Vector(w, d, h))
                      for x, y, z, a, w, d, h in rows]
        c.add_instances(transforms, False, False, False)
        assert c.get_instance_count() == len(rows)
    actors.select_nothing()
    return verify(ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world())


def verify(world):
    import unreal as ue
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    fronts = unpack(FILE)
    plan = supports(fronts, records(ue, actors))
    groups = batches(plan)
    result = dict(report(plan), batches=len(groups), omitted=len(fronts)-len(plan))
    assert min(result['banks'].get(bank, 0) for bank in ('Ribeira', 'Gaia')) > 30
    for actor in actors:
        if not actor.actor_has_tag(TAG):
            continue
        label = actor.get_actor_label()
        rows = groups.pop(label)
        c = actor.get_editor_property('pieces')
        assert c.get_instance_count() == len(rows) and not c.is_query_collision_enabled()
        assert c.get_editor_property('visible') and not c.get_editor_property('cast_shadow')
        mesh = c.get_editor_property('static_mesh')
        assert (mesh.get_path_name().split('.')[0], c.get_material(0).get_path_name().split('.')[0]) == assets(label)
        pending = defaultdict(list)
        for row in rows:
            pending[round(row[0]), round(row[1])].append(row)
        for j in range(c.get_instance_count()):
            t = c.get_instance_transform(j, world_space=True)
            p, v = t.translation, t.scale3d
            x, y, z = p.x/100, p.y/100, p.z/100
            candidates = pending.get((round(x), round(y)), ())
            match = next((r for r in candidates if math.dist((x, y, z), r[:3]) < .002), None)
            assert match and math.dist((v.x, v.y, v.z), match[4:]) < .002, (label, x, y, z)
            assert abs(math.remainder(t.rotation.rotator().yaw-match[3], 360)) < .002
            if label.split()[1]=='Chimney':
                ray=ue.Vector(0,0,45)
                hit=ue.SystemLibrary.line_trace_single(world,p+ray,p-ray,ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
                      False,[],ue.DrawDebugTrace.NONE,False)
                assert hit and abs(hit.to_tuple()[5].z-p.z-8)<4,(label,p)
            candidates.remove(match)
    assert not groups, list(groups)
    ue.log(f'{TAG} verified {result}')
    return result


if __name__ == '__main__':
    rows = bake()
    info = report(rows)
    print(dict(info, batches=len(batches(rows))))
    if '--check' in sys.argv:
        assert rows == unpack(FILE), 'Stale Porto side elevations'
    else:
        FILE.write_bytes(gzip.compress(json.dumps(rows, separators=(',', ':')).encode(), mtime=0))
