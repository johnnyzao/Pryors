"""Café Vilar, lot 360. Install after the V3 pass on the loaded Porto map."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
ART = ROOT / 'Assets/Environments/CafeVilar'
PACKAGE = '/Game/Pryors/Environments/CafeVilar'
SOURCE = '/Game/Pryors/Maps/PortoGaia'
STAGE = '/Game/Pryors/Maps/Porto28/PortoGaia'
TAG = 'Porto28'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][360]
A, B, C = LOT['p'][:3]
ANGLE = math.atan2(A[1]-B[1], A[0]-B[0])
ROT = u.Rotator(yaw=math.degrees(ANGLE))
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
LEVELS = u.get_editor_subsystem(u.LevelEditorSubsystem)
WORLD = u.get_editor_subsystem(u.UnrealEditorSubsystem)


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return u.Vector(50*(A[0]+B[0])+c*x-s*y, 50*(A[1]+B[1])+s*x+c*y,
                    LOT['base']*100+z)


def survey():
    targets = defaultdict(list)
    for name, pose in facades.parts(360, LOT):
        if pose[2] < LOT['base']+4:
            targets[name].append(tuple(t*100 for t in pose[:3]))
    center = point(0, 700, 0)
    remove = defaultdict(list)
    counts = Counter()
    bodies = []
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (targets if street else ('ivory', 'shade')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            transform = comp.get_instance_transform(i, world_space=True)
            p = transform.translation
            if abs(p.x-center.x)>1550 or abs(p.y-center.y)>1550:
                continue
            if street and any(math.dist((p.x,p.y,p.z), q)<.3 for q in targets[name]):
                remove[comp].append(i)
                counts[name] += 1
            elif name == 'ivory' and math.hypot(p.x-center.x,p.y-center.y)<1:
                bodies.append((comp, i, transform))
                u.log(f'VILAR body {transform}')
            elif name == 'shade' and abs(p.z-4685)<1:
                if any(math.hypot(p.x-q.x,p.y-q.y)<1 for q in
                       [point((j-3)*2500/7,d,185) for j in range(7) for d in (-1.4,1401.4)]):
                    remove[comp].append(i)
                    counts[name] += 1
    expected = Counter({k:len(v) for k,v in targets.items()})
    u.log(f'VILAR ground={counts} expected={expected}')
    assert len(bodies)==1
    return bodies[0], remove, counts, expected


def ground():
    for x in (935,1040,1145):
        for y in (-150,-45,-10,15,80,300):
            hit = u.SystemLibrary.line_trace_single(WORLD.get_editor_world(),point(x,y,150),
                point(x,y,-150),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
            u.log(f'VILAR ground {x} {y} {hit.to_tuple()[4] if hit else None}')


def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_model():
    name = 'SM_CafeVilar'
    u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    options = set_props(u.FbxImportUI(), automated_import_should_detect_type=False,
        import_mesh=True, mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
        import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False)
    set_props(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
        build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True, force_front_x_axis=False,
        normal_import_method=getattr(u.FBXNormalImportMethod,'FBXNIM_IMPORT_NORMALS_AND_TANGENTS',
                                     u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    task = set_props(u.AssetImportTask(), filename=str(ART/(name+'.fbx')),
        destination_path=PACKAGE,destination_name=name, automated=True, save=False,
        replace_existing=True, replace_existing_settings=True, options=options)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property('imported_object_paths')
    mesh = u.EditorAssetLibrary.load_asset(PACKAGE+'/'+name)
    materials = json.loads((ART/'materials.json').read_text())
    slots = mesh.get_editor_property('static_materials')
    for i, slot in enumerate(slots):
        key = str(slot.get_editor_property('material_slot_name')).split('.')[0]
        mat = u.EditorAssetLibrary.load_asset(materials[key])
        assert mat, key
        mesh.set_material(i,mat)
    b = mesh.get_bounding_box()
    u.log(f'VILAR bounds {b.min} {b.max} slots={len(slots)} triangles={mesh.get_num_triangles(0)}')
    assert -1251 < b.min.x < -1200 and 1200 < b.max.x < 1251
    assert -1 < b.min.y < 30 and 1360 < b.max.y < 1401
    assert 385 < b.max.z < 402
    settings = set_props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
        reduction_settings=[set_props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                            for p,s in [(1.,1.),(.4,.43),(.2,.19)]])
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    build = subsystem.get_lod_build_settings(mesh,0)
    set_props(build,use_full_precision_u_vs=True)
    subsystem.set_lod_build_settings(mesh,0,build)
    assert subsystem.set_lods(mesh,settings)==3
    u.log(f'VILAR lods {[mesh.get_num_triangles(i) for i in range(3)]}')
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def spawn(cls, label, x, y, z):
    actor = ACTORS.spawn_actor_from_class(cls,point(x,y,z),ROT)
    actor.set_actor_label(TAG+'_'+label)
    actor.set_editor_property('tags',[u.Name(TAG)])
    return actor


def place():
    """Modify the loaded level only. Leave the shared map save to central."""
    mesh = u.EditorAssetLibrary.load_asset(PACKAGE+'/SM_CafeVilar')
    cube = u.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Cube')
    assert mesh and cube
    boxes = json.loads((ART/'collision.json').read_text())
    (comp, idx, t), remove, counts, expected = survey()
    previous = owned()
    if counts:
        assert counts.pop('shade',0) in (0,14) and counts == expected
        assert abs(t.translation.z-5147.5)<1
        for batch, indices in remove.items():
            batch.get_owner().modify()
            batch.modify()
            for i in reversed(indices):
                assert batch.remove_instance(i)
        comp.get_owner().modify()
        comp.modify()
        pos = t.translation
        scale = t.scale3d
        t.translation = u.Vector(pos.x,pos.y,5397.5)
        t.scale3d = u.Vector(scale.x,scale.y,scale.z*995/1495)
        assert comp.update_instance_transform(idx,t,True,True,True)
    else:
        assert previous and abs(t.translation.z-5397.5)<1
    if previous:
        assert ACTORS.destroy_actors(previous)
    # Clear the terrain at the threshold. The ceiling overlaps the upper shell by 3 cm.
    cafe = spawn(u.StaticMeshActor,'CafeVilar',0,0,3)
    cafe.static_mesh_component.set_static_mesh(mesh)
    cafe.static_mesh_component.set_collision_profile_name('NoCollision')
    for i,(x,y,z,w,d,h) in enumerate(boxes):
        assert min(w,d,h)>0
        a = spawn(u.StaticMeshActor,f'Barrier_{i}',x,y,z+3)
        a.static_mesh_component.set_static_mesh(cube)
        a.set_actor_scale3d(u.Vector(w/100,d/100,h/100))
        a.static_mesh_component.set_collision_profile_name('BlockAll')
        a.static_mesh_component.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
        a.static_mesh_component.set_visibility(False)
    for x in (-960,-480,0,480,960):
        for y in (370,965):
            lamp = spawn(u.PointLight,f'Pendant_{x}_{y}',x,y,252)
            lc = lamp.get_component_by_class(u.PointLightComponent)
            lc.set_mobility(u.ComponentMobility.MOVABLE)
            lc.set_cast_shadows(False)
            set_props(lc,intensity_units=u.LightUnits.LUMENS,use_temperature=True)
            lc.set_temperature(3950)
            lc.set_intensity(245)
            lc.set_attenuation_radius(425)
            lc.set_editor_property('max_draw_distance',3500.)
    ACTORS.select_nothing()
    return len(owned())


def verify(world):
    args = (u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,False)
    trace = u.SystemLibrary
    boxes = json.loads((ART/'collision.json').read_text())
    actors = {a.get_actor_label():a for a in owned()}
    assert len(actors)==len(boxes)+11
    for i,(x,y,z,w,d,h) in enumerate(boxes):
        a = actors[f'Porto28_Barrier_{i}']
        assert str(a.static_mesh_component.get_collision_profile_name())=='BlockAll'
        pos = a.get_actor_location()
        expected = point(x,y,z+3)
        assert math.dist((pos.x,pos.y,pos.z),(expected.x,expected.y,expected.z))<.1
        scale = a.get_actor_scale3d()
        assert math.dist((scale.x*100,scale.y*100,scale.z*100),(w,d,h))<.1
    u.log('VILAR saved collision transforms PASS')
    if not trace.line_trace_single(world,point(1040,750,60),point(1040,750,-65),*args):
        u.log_warning('VILAR no commandlet physics. Run the in-game crossing test.')
        return
    for a,b in [((1040,-135),(1040,750)),((1040,750),(-1070,750)),
                ((1040,380),(-1070,380))]:
        hit = trace.capsule_trace_single(world,point(*a,110),point(*b,110),38,85,*args)
        if hit:
            raise RuntimeError(f'Blocked route {a} to {b}: {hit.to_tuple()}')
    for x,y in [(1040,-60),(1040,50),(1040,750),(0,750),(-880,750)]:
        hit = trace.line_trace_single(world,point(x,y,60),point(x,y,-65),*args)
        assert hit and abs(hit.to_tuple()[4].z-4500)<24,(x,y,hit)
    for a,b in [((0,750),(0,1060)),((0,-80),(0,110)),((1040,750),(1300,750))]:
        assert trace.line_trace_single(world,point(*a,80),point(*b,80),*args),(a,b)
    u.log('VILAR routes and barriers PASS')


if __name__ == '__main__':
    mode = os.environ.get('VILAR_MODE','survey')
    editor = u.EditorLoadingAndSavingUtils
    if mode == 'stage':
        import_model()
    world = editor.load_map(SOURCE)
    assert world
    if mode == 'survey':
        survey()
        ground()
    elif mode == 'stage':
        assert editor.save_map(world,STAGE)
        world = editor.load_map(STAGE)
        assert world and STAGE in world.get_path_name()
        count = place()
        assert place() == count
        assert editor.save_map(world,STAGE)
        world = editor.load_map(STAGE)
        assert len(owned()) == count
        u.log(f'VILAR reopened {count}')
        ground()
        verify(world)
        u.log(f'VILAR staged {count}')
