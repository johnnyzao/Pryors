"""Replace only lot 81 after V3. Central calls install() on its loaded level."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.path.insert(0, str(RIVER / 'Facades'))
sys.dont_write_bytecode = True
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][81]
A, B, C = LOT['p'][:3]
YAW = math.atan2(B[1]-A[1], B[0]-A[0])
SRC = '/Game/Pryors/Maps/PortoGaia'
DEST = '/Game/Pryors/Maps/Porto18/PortoGaia'
TAG = 'Porto18'
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
LEVELS = u.get_editor_subsystem(u.LevelEditorSubsystem)


def point(x, y, z):
    c, s = math.cos(YAW), math.sin(YAW)
    return u.Vector(50*(A[0]+C[0])+c*x-s*y, 50*(A[1]+C[1])+s*x+c*y,
                    810+z)


ART = RIVER.parent/'Porto18'
PACKAGE = '/Game/Pryors/Maps/Porto18'


def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_assets():
    name = 'SM_BeiraRio'
    u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    options = set_props(u.FbxImportUI(), automated_import_should_detect_type=False,
        import_mesh=True, mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
        import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False)
    set_props(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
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
    u.log(f'PORTO18 bounds {b.min} {b.max} slots={len(slots)} triangles={mesh.get_num_triangles(0)}')
    assert -2005 < b.min.x < -1995 and 1800 < b.max.x < 1850
    assert -910 < b.min.y < -890 and 890 < b.max.y < 910
    assert 655 < b.max.z < 685
    settings = set_props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
        reduction_settings=[set_props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                            for p,s in [(1.,1.),(.4,.43),(.2,.19)]])
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    build = subsystem.get_lod_build_settings(mesh,0)
    set_props(build,use_full_precision_u_vs=True)
    subsystem.set_lod_build_settings(mesh,0,build)
    assert subsystem.set_lods(mesh,settings)==3
    u.log(f'PORTO18 lods {[mesh.get_num_triangles(i) for i in range(3)]}')
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)


def inventory():
    expected = defaultdict(list)
    for name, params in facades.parts(81, LOT):
        expected[name].append(tuple(t*100 for t in params[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields) != 4 or fields[0] != ('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (expected if street else ('sand', 'terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            pos = comp.get_instance_transform(i, world_space=True).translation
            if abs(pos.x+24785)>2400 or abs(pos.y-19549)>1800:
                continue
            if street:
                match = any(math.dist((pos.x,pos.y,pos.z), p)<0.2 for p in expected[name])
            else:
                match = any(math.dist((pos.x,pos.y), (p.x,p.y))<1 for p in
                            ([point(0,0,0)] if name=='sand' else [point(0,y,0) for y in (-450,450)]))
            if match:
                found[actor].append(i)
                counts[name] += 1
    target = Counter({name:len(items) for name,items in expected.items()})
    target.update(sand=1, terracotta=2)
    u.log(f'PORTO18 found={counts} expected={target}')
    if counts and counts != target:
        raise RuntimeError('Lot 81 is incomplete or changed')
    return found


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def spawn(cls, name, x, y, z, yaw=0):
    a = ACTORS.spawn_actor_from_class(cls, point(x,y,z), u.Rotator(yaw=math.degrees(YAW)+yaw))
    a.set_actor_label(TAG+'_'+name)
    a.set_editor_property('tags', [u.Name(TAG),u.Name('FozWorld')])
    return a


def install():
    """Operate in memory only. Refuse partial shells and missing dependencies."""
    rows = json.loads((RIVER.parent/'Porto18/placements.json').read_text())
    rows.insert(0, ('/Game/Pryors/Maps/Porto18/SM_BeiraRio',0,0,0,0,1,1,1,True))
    meshes = {path:u.EditorAssetLibrary.load_asset(path) for path in {r[0] for r in rows}}
    assert all(isinstance(m,u.StaticMesh) for m in meshes.values()), meshes
    previous = owned()
    batches = inventory()
    assert batches or any(a.get_actor_label()=='Porto18_BeiraRio' for a in previous)
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    shell = spawn(u.StaticMeshActor,'BeiraRio',0,0,0)
    shell.static_mesh_component.set_static_mesh(meshes[rows[0][0]])
    shell.static_mesh_component.set_collision_profile_name('BlockAll')
    groups = defaultdict(list)
    for path,x,y,z,yaw,sx,sy,sz,solid in rows[1:]:
        groups[path,solid].append(u.Transform(location=u.Vector(x,y,z),
                                  rotation=u.Rotator(yaw=yaw),scale=u.Vector(sx,sy,sz)))
    for (path,solid), transforms in groups.items():
        a = spawn(u.PryorsScenery,path.split('/')[-1],0,0,0)
        c = a.get_editor_property('pieces')
        c.set_static_mesh(meshes[path])
        # Solid furniture has convex hulls in the building's BodySetup.
        # Keep the existing shared meshes and their collision profiles untouched.
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        c.set_cull_distances(3500,4500)
        c.add_instances(transforms,False,False,False)
        assert c.get_instance_count()==len(transforms)
        u.log(f'PORTO18 {path} instances={len(transforms)} solid={solid}')
    for x in (-1440,-960,-480,0,480,960,1440):
        light = spawn(u.PointLight,f'Ring_{x}',x,50,327).get_component_by_class(u.PointLightComponent)
        light.set_mobility(u.ComponentMobility.MOVABLE)
        light.set_cast_shadows(False)
        light.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        light.set_intensity(1250)
        light.set_attenuation_radius(610)
        light.set_editor_property('use_temperature',True)
        light.set_temperature(3800)
        light.set_editor_property('max_draw_distance',4600.)
    ACTORS.select_nothing()
    assert len(owned()) == len(groups)+8
    return len(groups)+8


def verify(world):
    assert not inventory()
    actors = owned()
    shell, = [a for a in actors if a.get_actor_label()=='Porto18_BeiraRio']
    assert shell.static_mesh_component.static_mesh==u.EditorAssetLibrary.load_asset(PACKAGE+'/SM_BeiraRio')
    assert len([a for a in actors if isinstance(a,u.PointLight)])==7
    expected = Counter(r[0].split('/')[-1] for r in json.loads((ART/'placements.json').read_text()))
    actual = {a.get_actor_label()[len(TAG)+1:]:a.get_editor_property('pieces').get_instance_count()
              for a in actors if isinstance(a,u.PryorsScenery)}
    assert actual==expected and len(actors)==len(actual)+8, actual
    sys.path.insert(0,str(ROOT/'Tests'))
    import porto18_routes
    porto18_routes.verify(world)
    u.log('PORTO18 routes and barriers PASS')


if __name__ == '__main__':
    editor = u.EditorLoadingAndSavingUtils
    import_assets()
    world = editor.load_map(SRC)
    assert world and editor.save_map(world,DEST)
    world = editor.load_map(DEST)
    assert world and DEST in world.get_path_name()
    count = install()
    assert install()==count
    assert editor.save_map(world,DEST)
    verify(editor.load_map(DEST))
    u.log(f'PORTO18 staged {count}')

