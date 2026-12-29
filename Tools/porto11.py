"""Bookshop at lot 475. Only central saves the shared map."""

from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
ART = ROOT / 'Assets/Environments/Porto11'
PACKAGE = '/Game/Pryors/Environments/Porto11'
SOURCE = '/Game/Pryors/Maps/PortoGaia'
STAGE = '/Game/Pryors/Maps/Porto11/PortoGaia'
TAG = 'Porto11'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOT = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings'][475]
A,B,C = LOT['p'][:3]
assert A == [-226.338,-590.803] and facades.DOORS['475/0'][0] == 3
YAW = math.atan2(B[1]-A[1], B[0]-A[0])
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
MESH = PACKAGE+'/SM_Porto11'
THRESHOLD = 7.0  # cm above the tiled street surface


def point(x,y,z):
    c,s = math.cos(YAW),math.sin(YAW)
    return u.Vector(50*(A[0]+C[0])+c*x-s*y,50*(A[1]+C[1])+s*x+c*y,4500+z)


def inventory():
    expected = defaultdict(list)
    for name,params in facades.parts(475,LOT):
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
            if abs(pos.x-centre.x)>2000 or abs(pos.y-centre.y)>1450:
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
    u.log(f'PORTO11 inventory {count}')
    for target in (Counter({k:len(v) for k,v in expected.items()}),Counter(shell=1,roof=2)):
        actual = count & target
        if actual and any(count[k]!=v for k,v in target.items()):
            raise RuntimeError(f'Partial lot 475: {count} vs {target}')
    return found



def set_props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def atlas():
    tools = u.AssetToolsHelpers.get_asset_tools()
    lib,edit = u.EditorAssetLibrary,u.MaterialEditingLibrary
    name = 'M_P11_Atlas'
    path = PACKAGE+'/'+name
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name,PACKAGE,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(m)
    comp,samp,mp = u.TextureCompressionSettings,u.MaterialSamplerType,u.MaterialProperty
    def node(cls,x,y):
        return edit.create_material_expression(m,cls,x,y)
    def sample(tag,compression,kind,y):
        task = set_props(u.AssetImportTask(),filename=str(ART/f'T_P11_Atlas_{tag}.png'),
                         destination_path=PACKAGE,automated=True,replace_existing=True,save=False)
        tools.import_asset_tasks([task])
        tex = lib.load_asset(task.imported_object_paths[0])
        set_props(tex,srgb=tag=='BaseColor',compression_settings=compression,flip_green_channel=False)
        assert lib.save_loaded_asset(tex,False)
        return set_props(node(u.MaterialExpressionTextureSample,-900,y),texture=tex,sampler_type=kind)
    color = sample('BaseColor',comp.TC_DEFAULT,samp.SAMPLERTYPE_COLOR,-400)
    normal = sample('Normal',comp.TC_NORMALMAP,samp.SAMPLERTYPE_NORMAL,0)
    orm = sample('ORM',comp.TC_MASKS,samp.SAMPLERTYPE_MASKS,400)
    assert edit.connect_material_property(color,'RGB',mp.MP_BASE_COLOR)
    assert edit.connect_material_property(normal,'RGB',mp.MP_NORMAL)
    for pin,prop in [('G',mp.MP_ROUGHNESS),('B',mp.MP_METALLIC)]:
        assert edit.connect_material_property(orm,pin,prop)
    mask = node(u.MaterialExpressionOneMinus,-600,300)
    light = node(u.MaterialExpressionMultiply,-400,200)
    gain = set_props(node(u.MaterialExpressionMultiply,-200,200),const_b=1.6)
    assert edit.connect_material_expressions(orm,'R',mask,'')
    assert edit.connect_material_expressions(color,'RGB',light,'A')
    assert edit.connect_material_expressions(mask,'',light,'B')
    assert edit.connect_material_expressions(light,'',gain,'A')
    assert edit.connect_material_property(gain,'',mp.MP_EMISSIVE_COLOR)
    # NullRHI serialises the graph. The rendered game compiles its shader on load.
    if '-nullrhi' not in u.SystemLibrary.get_command_line().lower():
        edit.recompile_material(m)
    assert lib.save_loaded_asset(m,False)



def import_model():
    atlas()
    name = 'SM_Porto11'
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
    u.log(f'PORTO11 bounds {b.min} {b.max} slots={len(slots)} triangles={mesh.get_num_triangles(0)}')
    assert -1701 <= b.min.x < b.max.x <= 1701 and -1001 <= b.min.y < b.max.y <= 1001
    assert b.max.z>740 and b.max.x-b.min.x>1000
    settings = set_props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
        reduction_settings=[set_props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                            for p,s in [(1.,1.),(.4,.43),(.2,.19)]])
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    build = subsystem.get_lod_build_settings(mesh,0)
    set_props(build,use_full_precision_u_vs=True)
    subsystem.set_lod_build_settings(mesh,0,build)
    assert subsystem.set_lods(mesh,settings)==3
    u.log(f'PORTO11 lods {[mesh.get_num_triangles(i) for i in range(3)]}')
    assert subsystem.get_convex_collision_count(mesh)>0
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)


def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]


def place():
    mesh = u.EditorAssetLibrary.load_asset(MESH)
    assert isinstance(mesh,u.StaticMesh)
    batches = inventory()
    previous = owned()
    if previous:
        assert ACTORS.destroy_actors(previous)
    for actor,indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    def spawn(cls,label,x,y,z):
        actor = ACTORS.spawn_actor_from_class(cls,point(x,y,z+THRESHOLD),u.Rotator(yaw=math.degrees(YAW)))
        actor.set_actor_label(TAG+'_'+label)
        return set_props(actor,tags=[TAG,'FozWorld'])
    shell = spawn(u.StaticMeshActor,'Bookshop',0,0,0)
    shell.static_mesh_component.set_static_mesh(mesh)
    shell.static_mesh_component.set_collision_profile_name('BlockAll')
    for i,(y,z) in enumerate([(-485,315),(485,315),(0,715)]):
        lamp = spawn(u.PointLight,f'Lamp{i}',-212.5,y,z)
        light = lamp.get_component_by_class(u.PointLightComponent)
        light.set_mobility(u.ComponentMobility.MOVABLE)
        set_props(light,cast_shadows=False,intensity=85.,attenuation_radius=600.,
                  use_temperature=True,temperature=3750.,max_draw_distance=4400.)
    ACTORS.select_nothing()
    return len(owned())


def verify(world=None):
    assert not inventory()
    actors = owned()
    assert len(actors)==4
    shell, = [a for a in actors if isinstance(a,u.StaticMeshActor)]
    assert abs(shell.get_actor_location().z-4500-THRESHOLD)<0.1
    assert shell.static_mesh_component.static_mesh==u.EditorAssetLibrary.load_asset(MESH)
    world = world or shell.get_world()
    args = (u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    routes = json.loads((ART/'routes.json').read_text())
    routes.append([[-212.5,1140,0],[-212.5,810,0]])
    samples = 0
    for route in routes:
        last = None
        for a,b in zip(route,route[1:]):
            n = max(1,math.ceil(math.dist(a,b)/15))
            for j in range(n+1):
                x,y,z = [v+(w-v)*j/n for v,w in zip(a,b)]
                hit = u.SystemLibrary.line_trace_single(world,point(x,y,z+55),point(x,y,z-55),*args)
                assert hit,(x,y,z,'floor')
                h = hit.to_tuple()[4].z-4500
                if y < 940 and z == 0:
                    assert abs(h-THRESHOLD)<1 and shell.static_mesh_component in hit.to_tuple(),(x,y,h)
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
    u.log(f'PORTO11 PASS {samples} route samples')


if __name__=='__main__':
    editor = u.EditorLoadingAndSavingUtils
    stage = os.environ.get('PORTO11_STAGE')=='1'
    if stage:
        import_model()
    world = editor.load_map(SOURCE)
    assert world
    if stage:
        assert editor.save_map(world,STAGE)
        world = editor.load_map(STAGE)
        assert STAGE in world.get_path_name()
        assert place()==4 and place()==4
        assert editor.save_map(world,STAGE)
        verify(editor.load_map(STAGE))
    else:
        inventory()
