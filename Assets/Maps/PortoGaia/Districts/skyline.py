"""Remove complete upper storeys from closed scenery around the Porto landmarks."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import math

if __package__:
    from . import plan
else:
    import plan

RIVER = plan.HERE.parent / 'River'
_spec = spec_from_file_location('porto_facades', RIVER / 'Facades/facades.py')
facades = module_from_spec(_spec)
_spec.loader.exec_module(facades)
# Dedicated landmarks, the garden, bridge approaches, the mural and the sites
# where a business still uses the original shell or its roof, including Vilar.
PROTECTED = {39, 79, 81, 88, 90, 215, 216, 229, 236, 237, 241, 253, 260, 262,
             288, 295, 357, 360, 422, 453, 458, 459, 464, 467, 468, 469, 470,
             471, 472, 474, 475, 476}
# The three original laundry installations hang on the first upper storey.
LINES = {270, 271, 279}
WALLS = ('ivory', 'sand', 'salmon', 'oat', 'pearl')
STOREY = 3.35


def _zones():
    """Maximum storeys by distance in metres from the fitted perimeter."""
    close = ((36., 1), (90., 2))
    major = ((18., 1), (65., 2))
    for site in plan.SITES:
        yield plan.footprint(site), close if site in (5, 10, 11, 18, 22) else major
    for lot in (39, 253, 360, 458, 459):
        yield plan.LOTS[lot]['p'][:4], close if lot in (253, 360) else major
    for lot in (88, 90, 260, 262, 467, 468, 469, 470, 471, 472, 474):
        yield plan.LOTS[lot]['p'][:4], major
    # Fixed approach axes and free-standing structures from the PortoGaia survey.
    for x, y, radius in [
            (*plan.JUNCTION[:2], 17.), (*plan.STADIUM[:2], max(plan.STADIUM_RADII)+4.5),
            # Guindais, tram, Felgueiras and the mural.
            (98.21, -289.61, 12.), (127.87, -346.44, 11.), (310., -567.5, 8.7),
            (645.11, -483.18, 7.), (-171.48, -281.36, 3.),
            # Bridge landings, cable stations and moorings.
            (0., -350., 15.), (0., 350., 15.), (0., -150., 10.), (0., 150., 10.),
            (400., -160., 6.), (400., 160., 6.), (555., -155., 7.), (555., 155., 7.),
            (-124., 326., 10.), (-530.81, 170.55, 10.),
            (-265., 126.57, 10.), (-174., 117.63, 10.), (-219., 121.07, 10.),
            (-243., 115.08, 10.), (-196., 110.43, 10.),
            # Street landmarks, food stands and sculpture courtyards.
            (286.5, -536., 2.), (226.23, -610., 2.), (-45., -201., 9.), (-435., 209., 3.),
            (295., -548., 2.), (325., -548., 2.), (332.5, -548., 2.),
            (-78., -190., 2.), (-129., -504., 2.)]:
        yield [(x, y)], tuple((d+radius, n) for d, n in major)


def _distance(p, a, b):
    x, y = p[0]-a[0], p[1]-a[1]
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = dx*dx+dy*dy
    t = max(0., min(1., (x*dx+y*dy)/length)) if length else 0.
    return math.hypot(x-dx*t, y-dy*t)


def _gap(a, b):
    return min(_distance(p, polygon[i-1], q) for points, polygon in ((a, b), (b, a))
               for p in points for i, q in enumerate(polygon))


def select():
    """Return only changed scenery lots keyed by their stable layout number."""
    reserved = json.loads((RIVER / 'game.json').read_bytes())['reserved']
    avoid = PROTECTED.union(plan.outlines(), reserved, facades.RUNTIME_SITES, (227, 228, 230, 231))
    zones = list(_zones())
    shortened = {}
    for i, lot in enumerate(plan.LOTS):
        if (i in avoid or lot['kind'] != 'scenery' or lot['interior'] or lot['accessible']
                or 'cellar' in lot['name'].lower()):
            continue
        polygon = lot['p'][:4]
        rise = max(0., lot['base']-lot['low'])
        # A long frontage seen from below must not become an apparent tower.
        # Keep a complete roof and at least one full storey on its uphill edge.
        height_limit = 11.6 if math.dist(*polygon[:2]) > 31 else 13.1
        floors = min(lot['floors'], max(1, int((height_limit-1.97-rise)/STOREY)))
        for target, bands in zones:
            if math.dist(polygon[0], target[0]) > 200:
                continue
            d = _gap(polygon, target)
            for radius, cap in bands:
                if d <= radius:
                    floors = min(floors, max(1, cap-int((rise+.5)/STOREY)))
                    break
        if i in LINES:
            floors = max(floors, 2)
        if floors < lot['floors']:
            shortened[i] = floors
    return shortened


def clotheslines():
    """Keep authored lines on surviving openings. Refuse floating wall hooks
    and move lost lines to the nearest similar opening on the same bank.
    """
    from city_lines import candidates, extra, anchors, RAIL
    floors=select()
    banned=PROTECTED.union(plan.outlines(), (89,273))
    available=[(region,lot,centre,kind,t,p)
               for region,lot,k,centre,kind,t,p in candidates()
               if lot not in banned and k < floors.get(lot,plan.LOTS[lot]['floors'])]
    kept={i:(m,p) for i,m,_,_,_,p in anchors()}
    replace=[]
    result=[]
    for row in extra():
        i,m,c,kind,t,p=row
        if i not in banned and any(i==j and q==p for _,j,_,_,_,q in available):
            result.append(row)
            kept[i]=m,p
        else:
            replace.append(row)
    for _,m,_,_,_,old in replace:
        choices=[]
        for area,i,c,kind,t,p in available:
            if i in kept or (kind=='Balcony') != (m in RAIL) or (p[1]>0)!=(old[1]>0):
                continue
            if any(math.dist(p[:2],q[:2]) < (85 if model==m else 23) for model,q in kept.values()):
                continue
            choices.append((math.dist(old,p),i,c,kind,t,p))
        if choices:
            _,i,c,kind,t,p=min(choices)
            kept[i]=m,p
            result.append((i,m,c,kind,t,p))
    assert 57 <= len(result) <= 70, ('Missing usable laundry anchors',len(result))
    return sorted(result)


def _pieces(lot, floors):
    """Return original batch, material key, world pose for one complete shell."""
    row = plan.LOTS[lot]
    a, b, c = row['p'][:3]
    x, y, yaw = plan.axes(lot)
    w, d = math.dist(a, b), math.dist(b, c)
    top = row['base'] + STOREY*floors + .55
    bottom = row['low'] - 1.
    yield 'Porto', WALLS[lot % len(WALLS)], (x, y, (bottom+top)/2, yaw, w, d, top-bottom)
    bays = max(1, int(w/3.5))
    for sign in (-1, 1):
        dx, dy = sign*(c[0]-b[0]), sign*(c[1]-b[1])
        yield 'Porto', 'terracotta', (x+dx/4, y+dy/4, top+.65, yaw+90,
                                      math.hypot(d/2, 1.30)+.30, w+.35, .24)
        for j in range(bays):
            t = (j+.5)/bays - .5
            px, py = x+t*(b[0]-a[0])+dx*.501, y+t*(b[1]-a[1])+dy*.501
            for k in range(floors):
                yield 'Porto', 'shade', (px, py, row['base']+k*STOREY+1.85, yaw, 1.2, .12, 1.85)
    for name, (px, py, z, u, v, h, angle) in facades.parts(lot, dict(row, floors=floors)):
        yield 'Street', name, (px, py, z, angle, u, v, h)


def hillside():
    """Reduce the granite skirt to a low sill. The solid coloured wall already
    continues below terrain. Dedicated cellars and occupied shells stay intact.
    """
    reserved = json.loads((RIVER / 'game.json').read_bytes())['reserved']
    # Laundry is anchored above the sill. The closed market, customs,
    # boatyard and fish market shells also use the ordinary V3 wall.
    # Their heights, doors, roof anchors and collision remain untouched.
    avoid = PROTECTED.union(plan.outlines(), reserved, facades.RUNTIME_SITES)
    scenery = {int(k.split('/')[0]) for k in facades.DOORS}
    return {i for i in scenery - avoid if (plan.LOTS[i]['kind']=='scenery' or i in (0, 7, 10, 11))
            and not plan.LOTS[i]['interior'] and not plan.LOTS[i]['accessible']
            and 'cellar' not in plan.LOTS[i]['name'].lower()
            and plan.LOTS[i]['base']-plan.LOTS[i]['low'] > .42}


def _records(changes):
    slopes = hillside()
    for lot in sorted(slopes - changes.keys()):
        for group,key,pose in _pieces(lot,plan.LOTS[lot]['floors']):
            if key=='Stone_granite':
                yield group,key,lot,pose,(*pose[:2],plan.LOTS[lot]['low']-.29,*pose[3:6],1.42)
            elif key=='Vent':
                yield group,key,lot,pose,None
    for lot, floors in changes.items():
        old = plan.LOTS[lot]['floors']
        assert 1 <= floors < old, (lot, old, floors)
        target = set(_pieces(lot, floors))
        drop = (old-floors)*STOREY
        for group, key, pose in _pieces(lot, old):
            if key in WALLS:
                moved = (*pose[:2], pose[2]-drop/2, *pose[3:6], pose[6]-drop)
            elif key in ('Gable', 'Trim_cloud', 'terracotta'):
                moved = (*pose[:2], pose[2]-drop, *pose[3:])
            elif (group, key, pose) in target:
                moved = pose
            else:
                assert key.startswith('Window') or key in ('Balcony', 'shade'), (lot, group, key)
                yield group, key, lot, pose, None
                continue
            # The new V3 openings must be a strict subset of the old ones.
            if moved == pose:
                target.remove((group, key, pose))
            else:
                match, = [r for r in target if r[:2] == (group, key) and math.dist(r[2], moved) < 1e-6]
                target.remove(match)
            if lot in slopes and key=='Stone_granite':
                moved = (*pose[:2],plan.LOTS[lot]['low']-.29,*pose[3:6],1.42)
            if lot in slopes and key=='Vent':
                moved = None
            yield group, key, lot, pose, moved
        assert not target, (lot, target)


def _index(rows):
    index = defaultdict(list)
    for rid, (group, key, lot, old, new) in enumerate(rows):
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                index[group, key, round(old[0])+i, round(old[1])+j].append(rid)
    return index


def _match(index, rows, group, key, pose, fitted):
    """Identify by full 3D centre. Check size and axes before touching a batch."""
    nearby = index.get((group, key, round(pose[0]), round(pose[1])), ())
    for rid in nearby:
        _, _, lot, old, new = rows[rid]
        if math.dist(pose[:2], old[:2]) >= .012:
            continue
        expected, forbidden = (new, old) if fitted else (old, new)
        if expected is not None and abs(pose[2]-expected[2]) < .012:
            assert math.dist(pose[4:], expected[4:]) < .012, (lot, key, pose, expected)
            assert abs(math.remainder(pose[3]-expected[3], 360)) < .02, (lot, key, pose, expected)
            return rid
        if forbidden is not None and abs(pose[2]-forbidden[2]) < .012:
            raise AssertionError(('Unexpected storey', lot, key, pose, expected))
    return None


def _scan(ue, rows, fitted):
    """Match the whole affected population before editing even one instance."""
    index = _index(rows)
    wanted = {r[:2] for r in rows}
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    found = set()
    work = defaultdict(list)
    for actor in editor.get_all_level_actors():
        fields = actor.get_actor_label().split()
        if len(fields) != 4 or tuple(fields[:2]) not in wanted or not isinstance(actor, ue.PryorsScenery):
            continue
        group, key = fields[:2]
        assert actor.actor_has_tag('PortoStreetV3') == (group == 'Street'), fields
        comp = actor.get_editor_property('pieces')
        # Other batches in the same grid cell can have identical labels.
        if comp.is_query_collision_enabled() != (group == 'Porto' and key != 'shade'):
            continue
        for j in range(comp.get_instance_count()):
            t = comp.get_instance_transform(j, world_space=True)
            p, s = t.translation, t.scale3d
            if (group, key, round(p.x/100), round(p.y/100)) not in index:
                continue
            pose = p.x/100, p.y/100, p.z/100, t.rotation.rotator().yaw, s.x, s.y, s.z
            rid = _match(index, rows, group, key, pose, fitted)
            if rid is None:
                continue
            assert rid not in found, ('Duplicate piece', rows[rid])
            found.add(rid)
            if not fitted:
                _, _, lot, old, new = rows[rid]
                if old != new:
                    work[actor].append((j, t, old, new))
    expected = {i for i, row in enumerate(rows) if not fitted or row[4] is not None}
    missing = expected - found
    assert not missing, ('Missing skyline pieces', len(missing), [rows[i] for i in sorted(missing)[:3]])
    return work


def _report(changes, rows):
    gone = Counter(key for _, key, _, _, new in rows if new is None)
    return dict(houses=len(changes), storeys=sum(plan.LOTS[i]['floors']-f for i, f in changes.items()),
                slopes=2*len(changes), low_sills=len(hillside()),
                retained=len(rows)-sum(gone.values()), removed=dict(gone))


def shorten(ue):
    """Run once after the complete shell removals, before fitting laundry and side windows."""
    changes = select()
    rows = list(_records(changes))
    work = _scan(ue, rows, False)
    for actor, edits in work.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        # Update first. The HISM removal API can swap the last element into an empty slot.
        moves = [e for e in edits if e[-1] is not None]
        for j, t, old, new in moves:
            p = t.translation
            t.translation = ue.Vector(p.x, p.y, p.z+100*(new[2]-old[2]))
            if new[6] != old[6]:
                s = t.scale3d
                t.scale3d = ue.Vector(s.x, s.y, s.z+new[6]-old[6])
            assert comp.update_instance_transform(j, t, True, j == moves[-1][0], True)
        for j, _, _, new in reversed(edits):
            if new is None:
                assert comp.remove_instance(j)
    _scan(ue, rows, True)
    report = _report(changes, rows)
    ue.log(f'LANDMARKS skyline {report}')
    return report


def verify(ue):
    """After reopening, reject displaced roofs, changed foundations and stale upper openings."""
    changes = select()
    rows = list(_records(changes))
    _scan(ue, rows, True)
    return _report(changes, rows)
