"""Bolhao market at lot 229. Only central saves the shared map."""

from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
ART = RIVER.parent / 'Bolhao'
PACKAGE = '/Game/Pryors/Environments/Porto10'
SOURCE = '/Game/Pryors/Maps/PortoGaia'
STAGE = '/Game/Pryors/Maps/Porto10/PortoGaia'
TAG = 'Porto10'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOT = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings'][229]
A,B,C = LOT['p'][:3]
assert A == [148.715,-633.596] and facades.DOORS['229/0'][0] == 5 and facades.DOORS['229/2'][0] == 3
YAW = math.atan2(B[1]-A[1], B[0]-A[0])
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
MESH = PACKAGE+'/SM_Bolhao'


def point(x,y,z):
    c,s = math.cos(YAW),math.sin(YAW)
    return u.Vector(50*(A[0]+C[0])+c*x-s*y,50*(A[1]+C[1])+s*x+c*y,4500+z)


def inventory():
    expected = defaultdict(list)
    for name,params in facades.parts(229,LOT):
        expected[name].append(tuple(t*100 for t in params[:3]))
    found = defaultdict(list)
    count = Counter()
    centre = point(0,0,0)
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor,u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields)!=4 or fields[0]!=('Street' if street else 'Porto'):
            continue
        key = fields[1]
        if key not in (expected if street else ('ivory','sand','salmon','oat','pearl','terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            pos = comp.get_instance_transform(i,world_space=True).translation
            if abs(pos.x-centre.x)>2000 or abs(pos.y-centre.y)>1700:
                continue
            if street:
                if not any(math.dist((pos.x,pos.y,pos.z),p)<1 for p in expected[key]):
                    continue
                group = key
            else:
                group = 'roof' if key=='terracotta' else 'shell'
                if not any(math.hypot(pos.x-p.x,pos.y-p.y)<1 for p in
                           ([point(0,y,0) for y in (-500,500)] if group=='roof' else [centre])):
                    continue
            count[group]+=1
            found[actor].append(i)
    u.log(f'PORTO10 inventory {count}')
    for target in (Counter({k:len(v) for k,v in expected.items()}),Counter(shell=1,roof=2)):
        actual = count & target
        if actual and any(count[k]!=v for k,v in target.items()):
            raise RuntimeError(f'Partial lot 229: {count} vs {target}')
    return found



def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_model():
    name = 'SM_Bolhao'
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
    u.log(f'PORTO10 bounds {b.min} {b.max} slots={len(slots)} triangles={mesh.get_num_triangles(0)}')
    assert -1650 < b.min.x < -1450 and 1450 < b.max.x < 1650
    assert -1000 < b.min.y < -900 and 900 < b.max.y < 1000
    assert 750 < b.max.z < 1800
    hulls = mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
    u.log(f'PORTO10 hulls={len(hulls)}')
    assert len(hulls) == len(json.loads((ART/'collision.json').read_bytes()))
    assert len(slots) == len(materials)
    settings = set_props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
        reduction_settings=[set_props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                            for p,s in [(1.,1.),(.4,.43),(.2,.19)]])
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    build = subsystem.get_lod_build_settings(mesh,0)
    set_props(build,use_full_precision_u_vs=True)
    subsystem.set_lod_build_settings(mesh,0,build)
    assert subsystem.set_lods(mesh,settings)==3
    u.log(f'PORTO10 lods {[mesh.get_num_triangles(i) for i in range(3)]}')
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    return mesh



def owned():
    return [actor for actor in ACTORS.get_all_level_actors() if actor.actor_has_tag(TAG)]


def place():
    mesh = u.EditorAssetLibrary.load_asset(MESH)
    assert isinstance(mesh,u.StaticMesh)
    batches = inventory()
    previous = owned()
    assert len(previous) <= 1
    assert any(not a.actor_has_tag('PortoStreetV3') for a in batches) or len(previous) == 1, 'Missing lot 229 shell'
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor,indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    def spawn(cls,label,x,y,z):
        actor = ACTORS.spawn_actor_from_class(cls,point(x,y,z),u.Rotator(yaw=math.degrees(YAW)))
        actor.set_actor_label(TAG+'_'+label)
        return set_props(actor,tags=[TAG,'FozWorld'])
    shell = spawn(u.StaticMeshActor,'Market',0,0,0)
    shell.static_mesh_component.set_static_mesh(mesh)
    shell.static_mesh_component.set_collision_profile_name('BlockAll')
    ACTORS.select_nothing()
    assert len(owned()) == 1
    return 1


def routes():
    yield [(0,1150,0),(0,-1150,0)]
    yield [(-1000,0,0),(1000,0,0)]
    yield [(618.75,1110,0),(0,1110,0)]
    yield [(206.25,-1110,0),(0,-1110,0)]
    for sign in (-1,1):
        yield [(650*sign,-550,0),(650*sign,550,0)]
        yield [(1200*sign,-500,0),(1200*sign,-300,0),(1200*sign,300,360),(1200*sign,550,360)]
        yield [(1450*sign,-750,360),(1450*sign,750,360)]
        yield [(-1450,750*sign,360),(1450,750*sign,360)]


def verify(world=None):
    assert not inventory()
    actors = owned()
    assert len(actors)==1
    shell, = [a for a in actors if isinstance(a,u.StaticMeshActor)]
    assert shell.static_mesh_component.static_mesh==u.EditorAssetLibrary.load_asset(MESH)
    world = world or shell.get_world()
    args = (u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)

    for sign in (-1,1):
        for x in (380,890):
            assert u.SystemLibrary.line_trace_single(world,point(x*sign,270,180),
                                                    point(x*sign,270,25),*args), 'Missing counter'
        assert u.SystemLibrary.line_trace_single(world,point(500,850*sign,150),
                                                 point(500,1050*sign,150),*args), 'Missing wall'
    samples = 0
    for route in routes():
        last = None
        for a,b in zip(route,route[1:]):
            n = max(1,math.ceil(math.dist(a,b)/15))
            for j in range(n+1):
                x,y,z = [v+(w-v)*j/n for v,w in zip(a,b)]
                hit = u.SystemLibrary.line_trace_single(world,point(x,y,z+55),point(x,y,z-55),*args)
                assert hit,(x,y,z,'floor')
                h = hit.to_tuple()[4].z-4500
                assert abs(h-z)<30,(x,y,z,h)
                if last:
                    assert abs(last[2]-h)<32,(last,x,y,h)
                start = last or (x,y,h)
                head = max(start[2],h)+113
                block = u.SystemLibrary.capsule_trace_single(world,point(*start[:2],head),
                         point(x,y,head+1),42,96,*args)
                assert not block,(x,y,z,block.to_tuple())
                last = (x,y,h)
                samples+=1
    u.log(f'PORTO10 PASS {samples} route samples')


def trial(world):
    """Central dry run on the loaded map. No map save or implicit import."""
    assert world and world == u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert place() == 1
    assert place() == 1
    verify(world)
    return 1


if __name__=='__main__':
    editor = u.EditorLoadingAndSavingUtils
    stage = os.environ.get('PORTO10_STAGE')=='1'
    if stage and not u.EditorAssetLibrary.does_asset_exist(MESH):
        import_model()
    world = editor.load_map(SOURCE)
    assert world
    if stage:
        assert editor.save_map(world,STAGE)
        world = editor.load_map(STAGE)
        assert STAGE in world.get_path_name()
        trial(world)
        assert editor.save_map(world,STAGE)
        verify(editor.load_map(STAGE))
    else:
        inventory()
    u.log("PORTO10 finished")
