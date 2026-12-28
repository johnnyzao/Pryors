"""Rebuild only Porto's approved squares, retaining the existing landscape and roads."""
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'Assets/Maps/PortoGaia/River'
TAG = 'PortoSquares'
LEVEL = '/Game/Pryors/Maps/PortoGaia'
ART = '/Game/Pryors/Art/PortoGaia/Squares'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'Tools'))


def sites():
    """Clip the original surface triangles, preserving interpolated heights along all edges."""
    plan = json.loads((DATA / 'layout.json').read_bytes())['squares']
    terrain = json.loads((DATA / 'terrain.json').read_bytes())
    p = terrain['positions']
    verts = list(zip(p[::3], p[2::3], p[1::3]))
    ids = terrain['indices']
    assert len(plan) == 6
    for site, item in enumerate(plan, 1):
        xs, ys = zip(*item['p'])
        cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2
        w, h = max(xs)-cx, max(ys)-cy
        triangles = []
        area = 0
        for j in range(0, len(ids), 3):
            a, b, c = (verts[k] for k in ids[j:j+3])
            if max(a[0], b[0], c[0]) <= cx-w or min(a[0], b[0], c[0]) >= cx+w:
                continue
            if max(a[1], b[1], c[1]) <= cy-h or min(a[1], b[1], c[1]) >= cy+h:
                continue
            poly = [(x-cx, cy-y, z) for x, y, z in (a, b, c)]
            for axis, bound, sign in ((0,-w,1),(0,w,-1),(1,-h,1),(1,h,-1)):
                new = []
                for u, v in zip(poly[-1:]+poly, poly):
                    d, e = (u[axis]-bound)*sign, (v[axis]-bound)*sign
                    if d*e < 0:
                        new.append(tuple(x+(y-x)*d/(d-e) for x, y in zip(u, v)))
                    if e >= 0:
                        new.append(v)
                poly = new
            for k in range(2, len(poly)):
                u, v, t = poly[0], poly[k-1], poly[k]
                size = (v[0]-u[0])*(t[1]-u[1])-(v[1]-u[1])*(t[0]-u[0])
                if abs(size) > 1e-9:
                    triangles.append([u, v, t] if size > 0 else [u, t, v])
                    area += abs(size)/2
        assert abs(area-4*w*h) < .001, (site, area)
        yield site, cx, cy, triangles


def geometry():
    import porto_square_north, porto_square_south
    for site, cx, cy, tris in sites():
        faces, objects = defaultdict(list), defaultdict(list)

        def face(key, points):
            for i in range(2, len(points)):
                a, b, c = points[0], points[i-1], points[i]
                u, v = [[q-p for p, q in zip(a, other)] for other in (b, c)]
                normal = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
                axis = max(range(3), key=lambda k: abs(normal[k]))
                if abs(normal[axis]) < 1e-8:
                    continue
                angle = {1:-math.pi/2, 2:-.61}.get(site, 0) if key == 'pave' else 0
                scale = {'pave':3, 'cool':3, 'cobble':2, 'grass':3, 'soil':2}.get(key, .8)
                for x, y, z in (a, b, c):
                    s, t = ((y,z), (x,z), (x,y))[axis]
                    uv = ((s*math.cos(angle)-t*math.sin(angle))/scale,
                          -(s*math.sin(angle)+t*math.cos(angle))/scale)
                    faces[key].append(((x*100, -y*100, z*100), uv))

        def place(kind, x, y, z, yaw, scale):
            dims = scale if kind == 'Box' else (scale,)*3
            assert min(dims) > 0
            objects[kind].append(((cx+x)*100, (cy-y)*100, z*100, -yaw, dims))

        module = porto_square_north if site <= 3 else porto_square_south
        module.build(site, tris, face, place)
        assert faces and objects
        yield site, cx, cy, faces, objects


MATERIALS = {
    'stone':'Art/Town/MI_Town_Stone_granite', 'dark':'Art/Town/MI_Town_Stone_garage',
    'pave':'Art/Town/MI_Town_Paving_biscuit', 'cool':'Environments/Ground/M_Ground_Concrete',
    'cobble':'Environments/Ground/M_Ground_Setts', 'grass':'Environments/Ground/M_Ground_Pad',
    'soil':'Environments/Farm/Coca/M_Soil',
}


def apply(ue):
    from foz_world import block
    assets = ue.EditorAssetLibrary
    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    file = ROOT / 'Content/Pryors/Maps/PortoGaia.umap'
    stamp = file.stat().st_mtime_ns
    assert levels.load_level(LEVEL)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith(LEVEL+'.')
    previous = {a.get_name() for a in actors.get_all_level_actors() if not a.actor_has_tag(TAG)}
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)

    def load(path):
        result = assets.load_asset(path)
        assert result, path
        return result

    def spawn(cls, label, x=0, y=0):
        actor = actors.spawn_actor_from_class(cls, ue.Vector(x*100,y*100,0))
        actor.set_actor_label(label)
        actor.set_editor_property('tags', ['FozWorld', TAG])
        return actor

    expected = {}
    for site, cx, cy, faces, objects in geometry():
        label = f'Porto Square {site:02}'
        mesh = ue.DynamicMesh()
        for slot, data in enumerate(faces.values()):
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p) for p, uv in data]
            buf.uv0 = [ue.Vector2D(*uv) for p, uv in data]
            buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(data),3)]
            mesh.append_buffers_to_mesh(buf, slot)
        mesh.set_per_face_normals()
        path = ART + f'/SM_Square{site:02}'
        if assets.does_asset_exist(path):
            surface = load(path)
        else:
            opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_collision = False
            surface, outcome = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, path, opts)
            assert surface and outcome == ue.GeometryScriptOutcomePins.SUCCESS
        options = ue.GeometryScriptCopyMeshToAssetOptions()
        options.replace_materials = True
        options.new_materials = [load('/Game/Pryors/'+MATERIALS[key]) for key in faces]
        options.new_material_slot_names = list(faces)
        _, outcome = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, surface, options, ue.GeometryScriptMeshWriteLOD())
        assert outcome == ue.GeometryScriptOutcomePins.SUCCESS
        assert assets.save_loaded_asset(surface, False)
        actor = spawn(ue.StaticMeshActor, label, cx, cy)
        comp = actor.static_mesh_component
        comp.set_static_mesh(surface)
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(False)
        assert comp.get_num_materials() == len(faces)
        expected[label] = (surface.get_name(), 0, False)
        for kind, poses in list(objects.items()):
            if kind == 'Box':
                continue
            furniture = kind in ('StreetLamp','Bench','Bollard')
            folder = 'Interiors' if furniture else 'Pipas/TreesV2'
            asset = load('/Game/Pryors/Environments/'+folder+'/SM_'+kind)
            batch = spawn(ue.PryorsScenery, label+' '+kind)
            pieces = batch.get_editor_property('pieces')
            pieces.set_static_mesh(asset)
            if kind not in ('Rosemary','Shrub') and not furniture:
                block(batch, pieces)
            if furniture:
                width, depth, height = {'StreetLamp':(.22,.22,5), 'Bench':(.62,1.8,.82), 'Bollard':(.16,.16,.95)}[kind]
                for x,y,z,yaw,dims in poses:
                    objects['Box'].append((x,y,z+height*50,yaw,(width,depth,height)))
            instances(ue, pieces, poses)
            expected[label+' '+kind] = (asset.get_name(), len(poses), kind not in ('Rosemary','Shrub') and not furniture)
        if objects['Box']:
            batch = spawn(ue.PryorsScenery, label+' contact')
            pieces = batch.get_editor_property('pieces')
            pieces.set_static_mesh(load('/Engine/BasicShapes/Cube'))
            pieces.set_editor_property('hidden_in_game', True)
            pieces.set_cast_shadow(False)
            block(batch, pieces)
            instances(ue, pieces, objects['Box'])
            expected[label+' contact'] = ('Cube', len(objects['Box']), True)
        ue.log(f'SQUARE_BUILT {site} triangles={mesh.get_triangle_count()} batches={[(k,len(v)) for k,v in objects.items()]}')
    actors.select_nothing()
    for attempt in range(12):
        assert stamp == file.stat().st_mtime_ns, 'Another editor saved Porto. Reload and retry.'
        if levels.save_current_level():
            break
        ue.log_warning('Porto is busy, waiting to save the squares')
        time.sleep(5)
    else:
        raise RuntimeError('Could not save Porto')
    ue.log('PORTO_SQUARES_SAVED')
    assert levels.load_level(LEVEL)
    remaining = set(previous)
    for actor in actors.get_all_level_actors():
        if not actor.actor_has_tag(TAG):
            remaining.discard(actor.get_name())
            continue
        label = actor.get_actor_label()
        name, count, solid = expected.pop(label)
        part = actor.get_editor_property('pieces') if count else actor.static_mesh_component
        assert part.get_editor_property('static_mesh').get_name() == name, label
        assert all(part.get_material(k) for k in range(part.get_num_materials())), label
        assert bool(part.is_query_collision_enabled()) == solid, label
        if count:
            assert part.get_instance_count() == count, label
        if name == 'Cube':
            assert part.get_editor_property('hidden_in_game'), label
    assert not expected and not remaining, (expected, remaining)
    ue.log('PORTO_SQUARES_RELOADED PASS')


def instances(ue, pieces, poses):
    transforms = [ue.Transform(location=ue.Vector(x,y,z),rotation=ue.Rotator(yaw=yaw),scale=ue.Vector(*dims))
                  for x,y,z,yaw,dims in poses]
    pieces.add_instances(transforms, False, False, False)
    assert pieces.get_instance_count() == len(poses)


if __name__ == '__main__':
    import unreal
    apply(unreal)
