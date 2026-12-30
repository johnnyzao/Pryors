"""Install or verify street links in an already loaded Porto world. Never save it."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path

import unreal as ue

TAG = 'PortoStreetLinks'
PATH_TAG = 'PortoStreetPaths'
ART = '/Game/Pryors/Art/PortoGaia/StreetLinks/SM_Walk'
HERE = Path(__file__).resolve().parent
RIVER = HERE.parent / 'River'
GROUPS = json.loads(gzip.decompress((HERE / 'groups.json.gz').read_bytes()))
ROUTES = json.loads(gzip.decompress((HERE / 'paths.json.gz').read_bytes()))
ALIADOS = json.loads(gzip.decompress((HERE / 'aliados.json.gz').read_bytes()))
# Preserve the original and the last usable trial if the fitted geometry changes.
REVISION = hashlib.sha256(json.dumps(ALIADOS, separators=(',', ':')).encode()).hexdigest()[:12]
# LandmarkFinishes identifies the component by tag and exact mesh name.
AXIS = ART.rsplit('/', 1)[0] + '/Aliados_' + REVISION + '/SM_Porto09_Aliados'
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
TRACE = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)
BOX = '/Engine/BasicShapes/Cube'
SURFACES = {'Wall': 'Art/Town/PortoV3/M_PortoGranite',
            'Coping': 'Environments/PortoBridge/M_Bridge_Granite',
            'Soil': 'Environments/Farm/Coca/M_Soil'}
SOFT = {'Rosemary', 'Shrub'}
TREES = {'Oak', 'Cork', 'Olive'}
BENCH = HERE.parents[2] / 'Environments/Street/Bench/final/prop.json'
SEAT = json.loads(BENCH.read_bytes())['meshes']['']['collision']


def components(group):
    """Keep the backrest and the seat separate, as in the authored bench."""
    for row in group['parts']:
        yield row
        if row[0] == 'Bench':
            _, x, y, z, angle, *_ = row
            a = math.radians(angle)
            for item in SEAT:
                u, v, h = [n/100 for n in item['centre_cm']]
                yield ('SeatContact', x + u*math.cos(a) - v*math.sin(a),
                       y + u*math.sin(a) + v*math.cos(a), z+h, angle,
                       *(n/100 for n in item['size_cm']))


def mesh(kind):
    if kind in SURFACES or kind == 'SeatContact':
        return BOX
    folder = ('Pipas/TreesV2' if kind in SOFT or kind in TREES else
              'Interiors/Porto35' if kind.startswith('Porto') else 'Interiors')
    return '/Game/Pryors/Environments/' + folder + '/SM_' + kind


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


from reservations import blocked, limits


def floor(world, x, y, h):
    hit = ue.SystemLibrary.line_trace_single(world, ue.Vector(x*100, y*100, h*100+80),
                                             ue.Vector(x*100, y*100, h*100-80), *TRACE)
    if hit:
        return hit.to_tuple()[5].z / 100


def walkable(world, group):
    previous = None
    for x, y, z in group['walk']:
        h = floor(world, x, y, z)
        if h is None or abs(h-z) > .14:
            return False
        point = ue.Vector(x*100, y*100, h*100+108)
        if previous is not None and ue.SystemLibrary.capsule_trace_single(
                world, previous, point, 42, 94, *TRACE):
            return False
        previous = point
    return True


def fits(world, group):
    if not walkable(world, group):
        return 'walk'
    for kind, x, y, z, angle, w, d, h in group['parts']:
        if kind in SOFT or kind in TREES or kind == 'Coping':
            continue
        if kind in ('Wall', 'Soil'):
            low = z-h/2
            actual = floor(world, x, y, low+.22)
            if actual is None or not low-.02 < actual < z+h/2-.16:
                return 'bed'
        else:
            actual = floor(world, x, y, z)
            if actual is None or not -.007 < actual-z < .08:
                return 'feet'
        # Reject existing solids outside the source survey (e.g. tram or steps).
        height = 510 if kind == 'StreetLamp' else 335 if kind == 'PortoCathedral' else 165
        start = ue.Vector(x*100, y*100, actual*100+33)
        end = ue.Vector(x*100, y*100, actual*100+height)
        if ue.SystemLibrary.line_trace_single(world, start, end, *TRACE):
            return 'solid'
    return None


def batch(kind, bank, region, rows, tag=TAG):
    path = mesh(kind)
    asset = ue.EditorAssetLibrary.load_asset(path)
    assert asset, path
    actor = ACTORS.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
    actor.set_actor_label(f'{tag} {kind} {bank} {region}')
    actor.set_editor_property('tags', ['FozWorld', tag])
    component = actor.get_editor_property('pieces')
    component.set_static_mesh(asset)
    if kind in SURFACES:
        mat = ue.EditorAssetLibrary.load_asset('/Game/Pryors/' + SURFACES[kind])
        assert mat, kind
        component.set_material(0, mat)
    component.set_cast_shadow(kind in TREES or kind == 'Wall')
    if kind == 'SeatContact':
        component.set_editor_property('hidden_in_game', True)
    if kind == 'Bench' or kind in SOFT:
        component.set_collision_profile_name('NoCollision')
        if kind in SOFT:
            component.set_cull_distances(12500, 16000)
    else:
        actor.set_actor_enable_collision(True)
        component.set_collision_profile_name('BlockAll')
        component.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
    transforms = [ue.Transform(location=ue.Vector(100*x, 100*y, 100*z),
                               rotation=ue.Rotator(yaw=a), scale=ue.Vector(w, d, h))
                  for x, y, z, a, w, d, h in rows]
    component.add_instances(transforms, False, False, False)
    assert component.get_instance_count() == len(rows)


def place_furniture(excluded_lots=(), exclusions=()):
    """Rebuild this tag only. Extra exclusion polygons use XY metres, north at -Y."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    lots = json.loads((RIVER / 'layout.json').read_bytes())['buildings']
    exclude = set(map(int, excluded_lots))
    boxes = [limits(lots[i]['p']) for i in exclude] + [limits(p) for p in exclusions if len(p)]
    old = owned()
    if old:
        assert ACTORS.destroy_actors(old)
    rows = defaultdict(list)
    rejected = Counter()
    for group in GROUPS:
        reason = 'reserved' if blocked(group, exclude, boxes) else fits(world, group)
        if reason:
            rejected[reason] += 1
            continue
        for kind, x, y, *values in components(group):
            rows[kind, 'Ribeira' if y < 0 else 'Gaia', int((x+600)//400)].append((x, y, *values))
    for key, items in sorted(rows.items()):
        batch(*key, items)
    ACTORS.select_nothing()
    result = verify_furniture(world)
    result['omitted'] = dict(rejected)
    assert result['groups'] + sum(rejected.values()) == len(GROUPS)
    ue.log(f'{TAG} installed {result}')
    return result


def footprint(kind, x, y):
    return kind, round(x, 1), round(y, 1)


def verify_furniture(world):
    """Recover complete groups by their positions, including after a fresh load."""
    actors = owned()
    assert actors, 'Street links are missing'
    positions = defaultdict(list)
    counts = Counter()
    for a in actors:
        kind = a.get_actor_label().split()[1]
        c = a.get_editor_property('pieces')
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == mesh(kind)
        assert c.get_num_materials() and all(c.get_material(j) for j in range(c.get_num_materials()))
        if kind in SURFACES:
            assert c.get_material(0).get_name() == SURFACES[kind].split('/')[-1]
        assert bool(c.is_query_collision_enabled()) == (kind not in SOFT and kind != 'Bench'), kind
        if kind == 'SeatContact':
            assert c.get_editor_property('hidden_in_game')
        counts[kind] += c.get_instance_count()
        for j in range(c.get_instance_count()):
            at = c.get_instance_transform(j, world_space=True).translation
            x, y, z = at.x/100, at.y/100, at.z/100
            positions[footprint(kind, x, y)].append((x, y, z))

    def present(part):
        kind, x, y, z = part[:4]
        # HISM positions are stored as floats. A point on a bin boundary can
        # land on either side when the map is reopened.
        for i in (0, -.001, .001):
            for j in (0, -.001, .001):
                bucket = positions.get(footprint(kind, x+i, y+j), ())
                for p in bucket:
                    if math.dist((x, y, z), p) < .001:
                        bucket.remove(p)
                        return True
        return False

    roles, banks = Counter(), Counter()
    probes = 0
    for group in GROUPS:
        matches = [present(p) for p in components(group)]
        if not any(matches):
            continue
        assert all(matches), ('Partial street group', group['bounds'])
        assert walkable(world, group), ('Blocked path', group['walk'])
        roles[group['role']] += 1
        banks['Ribeira' if group['bounds'][1] < 0 else 'Gaia'] += 1
        for kind, x, y, z, angle, w, d, h in group['parts']:
            if kind in SOFT or kind in ('Coping', 'Soil'):
                continue
            # Cross the short face of each contact so that an adjoining house
            # cannot supply a false hit along the length of a garden wall.
            a = math.radians(angle + (90 if kind == 'Wall' else 0))
            r = d*.5+.12 if kind == 'Wall' else .48
            dx, dy = math.cos(a)*r, math.sin(a)*r
            level = z+h*.5-.16 if kind == 'Wall' else z + (.62 if kind in TREES else .38)
            start = ue.Vector((x-dx)*100, (y-dy)*100, level*100)
            end = ue.Vector((x+dx)*100, (y+dy)*100, level*100)
            hit = ue.SystemLibrary.line_trace_single(world, start, end, *TRACE)
            assert hit, ('Missing contact', kind, x, y)
            probes += 1
    assert not any(positions.values()), 'Unrecognised or duplicate street links'
    assert min(banks['Ribeira'], banks['Gaia']) > 50 and roles['lane'] > 15
    result = dict(batches=len(actors), groups=sum(roles.values()), banks=dict(banks),
                  roles=dict(roles), instances=sum(counts.values()), pieces=dict(counts),
                  sweeps=sum(roles.values()), contact_probes=probes)
    ue.log(f'{TAG} verified {result}')
    return result


def import_paving(bank, routes, solid=False):
    """Only create absent assets. Never write into a previously built package."""
    lib = ue.EditorAssetLibrary
    keys = ('Walk', 'Granite', 'Iron') if solid else ('Walk', 'Granite')
    path = AXIS if solid else ART + bank
    if lib.does_asset_exist(path):
        stored = lib.load_asset(path)
        assert stored and stored.get_num_triangles(0) == sum(
            len(q[k]) // 3 for q in routes for k in keys), ('Stale path mesh', bank)
        return stored
    dynamic = ue.DynamicMesh()
    materials = []
    for slot, key in enumerate(keys):
        vertices = [p for q in routes for p in q[key]]
        assert vertices and len(vertices) % 3 == 0
        material = lib.load_asset('/Game/Pryors/Environments/PortoBridge/M_Bridge_' + key)
        assert material
        materials.append(material)
        for i in range(0, len(vertices), 18000):
            part = vertices[i:i+18000]
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p) for p in part]
            unit = {'Granite': 80, 'Iron': 100}.get(key, 200) if solid else 200
            buf.uv0 = [ue.Vector2D(x/unit, y/unit) for x, y, _ in part]
            # Fix the projection frame on XY to keep stones aligned where the
            # grade changes. The height is clipped to the actual ground planes.
            buf.normals = [ue.Vector(0, 0, 1)] * len(part)
            buf.triangles = [ue.IntVector(j, j+1, j+2) for j in range(0, len(part), 3)]
            dynamic.append_buffers_to_mesh(buf, slot)
    opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_collision = False
    asset, status = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic, path, opts)
    assert asset and status == ue.GeometryScriptOutcomePins.SUCCESS, bank
    options = ue.GeometryScriptCopyMeshToAssetOptions()
    options.replace_materials = True
    options.new_materials = materials
    options.new_material_slot_names = list(keys)
    _, status = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dynamic, asset, options, ue.GeometryScriptMeshWriteLOD())
    assert status == ue.GeometryScriptOutcomePins.SUCCESS
    if solid:
        asset.get_editor_property('body_setup').set_editor_property(
            'collision_trace_flag', ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert lib.save_loaded_asset(asset, False)
    assert asset.get_num_triangles(0) == dynamic.get_triangle_count()
    return asset


def approach():
    """Only retile the existing axis, keeping the Hall, Joinery and Apron."""
    actor, = [a for a in ACTORS.get_all_level_actors()
              if a.actor_has_tag('Porto09') and a.get_actor_label() == 'Porto09_Aliados']
    p = actor.get_actor_location()
    assert math.dist((p.x/100, p.y/100, p.z/100), ALIADOS['origin']) < .001
    assert abs(actor.get_actor_rotation().yaw) < .001
    scale = actor.get_actor_scale3d()
    assert math.dist((scale.x, scale.y, scale.z), (1, 1, 1)) < .001
    return actor


def fit_approach():
    actor = approach()
    c = actor.static_mesh_component
    mesh = import_paving('Aliados', [ALIADOS], solid=True)
    actor.modify()
    c.modify()
    c.set_static_mesh(mesh)
    c.set_collision_profile_name('BlockAll')


def verify_approach(world, route_ids):
    c = approach().static_mesh_component
    mesh = c.get_editor_property('static_mesh')
    assert mesh.get_path_name().split('.')[0] == AXIS
    assert c.is_query_collision_enabled()
    assert mesh.get_editor_property('body_setup').get_editor_property(
        'collision_trace_flag') == ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    assert [mesh.get_material(j).get_name() for j in range(c.get_num_materials())] == [
        'M_Bridge_Walk', 'M_Bridge_Granite', 'M_Bridge_Iron']
    # The coordinator applies the landmark finish after installing the paths.
    assert c.get_material(0).get_name() == 'M_Bridge_Walk'
    assert c.get_material(1).get_name() in ('M_Bridge_Granite', 'M_Landmark_Quoin')
    assert c.get_material(2).get_name() == 'M_Bridge_Iron'
    assert set(ALIADOS['passages']) <= route_ids, 'Missing passage at City Hall'
    for i, probe in enumerate(ALIADOS['probes']):
        assert walkable(world, {'walk': probe}), ('City Hall paving', i)
    return dict(passages=ALIADOS['passages'], probes=len(ALIADOS['probes']),
                triangles=mesh.get_num_triangles(0))


def paths():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(PATH_TAG)]


def place(excluded_lots=(), exclusions=()):
    report = place_furniture(excluded_lots, exclusions)
    fit_approach()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    old = paths()
    if old:
        assert ACTORS.destroy_actors(old)
    for bank in ('Ribeira', 'Gaia'):
        routes = [q for q in ROUTES if q['bank'] == bank and walkable(world, q)]
        assert routes, bank
        asset = import_paving(bank, routes)
        actor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f'{PATH_TAG} {bank}')
        actor.set_editor_property('tags', ['FozWorld', PATH_TAG] +
                                  [f'Route{q["group"]}' for q in routes])
        c = actor.static_mesh_component
        c.set_static_mesh(asset)
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
    ACTORS.select_nothing()
    report['paths'] = verify_paths(world)
    return report


def verify_paths(world):
    actors = paths()
    counts = {}
    route_ids = set()
    metres = grade = 0.
    for a in actors:
        bank = a.get_actor_label().split()[1]
        c = a.static_mesh_component
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0] == ART+bank
        assert not c.is_query_collision_enabled()
        assert [c.get_material(j).get_name() for j in range(c.get_num_materials())] == [
            'M_Bridge_Walk', 'M_Bridge_Granite']
        rows = [q for q in ROUTES if q['bank'] == bank and a.actor_has_tag(f'Route{q["group"]}')]
        assert rows and bank not in counts
        counts[bank] = len(rows)
        for q in rows:
            assert walkable(world, q), ('Blocked through route', bank, q['group'])
            route_ids.add(q['group'])
            metres += q['metres']
            grade = max(grade, q['grade'])
    assert set(counts) == {'Ribeira', 'Gaia'}
    result = dict(counts=counts, metres=round(metres, 2), max_grade=grade,
                  aliados=verify_approach(world, route_ids))
    ue.log(f'{PATH_TAG} verified {result}')
    return result


def verify(world):
    result = verify_furniture(world)
    result['paths'] = verify_paths(world)
    return result
