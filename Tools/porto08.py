"""Porto cellars. Stage only in the dedicated test map. Central owns shared saves."""
from pathlib import Path
import math
import json
import sys
from collections import defaultdict, Counter
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'Assets/Maps/PortoGaia'
sys.dont_write_bytecode=True
sys.path.insert(0,str(FOLDER/'River/Facades'))
import facades

DATA={int(k):v for k,v in json.loads((FOLDER/'Cellars/lots.json').read_text()).items()}
assert set(DATA)=={39,458,459}
BUILDINGS=json.loads((FOLDER/'River/layout.json').read_text(encoding='utf8'))['buildings']
ACT=u.get_editor_subsystem(u.EditorActorSubsystem)
DST='/Game/Pryors/Maps/Porto08/PortoGaia'
SRC='/Game/Pryors/Maps/PortoGaia'
ASSET='/Game/Pryors/Maps/PortoGaia/Cellars/SM_Cellars'


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def import_mesh(lot):
    source = Path(__file__).resolve().parents[1] / f'Assets/Maps/PortoGaia/Cellars/SM_Cellars{lot}.fbx'
    dest = '/Game/Pryors/Maps/PortoGaia/Cellars'
    lib = u.EditorAssetLibrary
    pharmacy = '/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_'
    town = '/Game/Pryors/Art/Town/'
    paths = dict(stone=town+'PortoV3/M_PortoGranite', granite=pharmacy+'granite',
                 wood=pharmacy+'wood', iron=pharmacy+'iron', plaster=town+'MI_Town_Wall_ivory',
                 glass='/Game/Pryors/Art/Arrival/MI_glass_dark', paint=town+'MI_Town_Trim_cloud', roof=town+'MI_Town_Roof_terracotta')
    materials = {key: lib.load_asset(path) for key, path in paths.items()}
    assert all(materials.values()), paths
    u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    opts = props(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                 mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                 import_materials=False, import_textures=False, import_animations=False)
    props(opts.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
          build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True,
          force_front_x_axis=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = props(u.AssetImportTask(), filename=str(source), destination_path=dest, options=opts,
                 automated=True, save=False, replace_existing=True, replace_existing_settings=True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.imported_object_paths, source
    mesh = lib.load_asset(dest+f'/SM_Cellars{lot}')
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == len(materials), slots
    for i, slot in enumerate(slots):
        mesh.set_material(i, materials[str(slot.get_editor_property('material_slot_name')).lower()])
    bounds = mesh.get_bounding_box()
    assert max(abs(bounds.max.y),abs(bounds.min.y)) < DATA[lot]["depth"]*50+47, bounds
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if subsystem is None:
        # A Python commandlet may load StaticMeshEditor too late to instantiate it.
        # UE 5.9 SetLods operates on the supplied mesh and the asset editor only.
        if not u.get_editor_subsystem(u.AssetEditorSubsystem):
            raise RuntimeError('Run the importer with -ExecutePythonScript to initialise editor services.')
        subsystem = u.get_default_object(u.StaticMeshEditorSubsystem)
    reduction = props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
                      reduction_settings=[props(u.StaticMeshReductionSettings(), percent_triangles=p,
                                                screen_size=s) for p,s in [(1.,1.),(.63,.24),(.42,.10)]])
    assert subsystem.set_lods(mesh, reduction) == 3
    row=DATA[lot]
    bottom,top=row['base']*100,row['eave']*100
    boxes=[props(u.KBoxElem(),center=u.Vector(0,0,(top+bottom)/2),
                 x=row['width']*100+16,y=row['depth']*100+24,z=top-bottom)]
    body = mesh.get_editor_property('body_setup')
    props(body,agg_geom=props(body.get_editor_property('agg_geom'),box_elems=boxes,convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    u.log(f'PORTO08 IMPORT PASS bounds={bounds} triangles={[mesh.get_num_triangles(i) for i in range(3)]}')
    return mesh


def run():
    return {i:import_mesh(i) for i in DATA}


def frame(i):
    lot=BUILDINGS[i]
    a,b,c=lot['p'][:3]
    assert lot['kind']=='scenery' and abs(math.dist(a,b)-DATA[i]['width']-.94)<.02
    assert abs(math.dist(b,c)-DATA[i]['depth']-.94)<.02
    angle=math.atan2(b[1]-a[1],b[0]-a[0])+(math.pi if i==458 else 0)
    assert math.cos(angle)<-.88
    return (a[0]+c[0])/2,(a[1]+c[1])/2,lot['base'],angle


def point(i,x=0,y=0,z=0):
    X,Y,Z,a=frame(i)
    return u.Vector(100*(X+x*math.cos(a)-y*math.sin(a)),
                    100*(Y+x*math.sin(a)+y*math.cos(a)),100*(Z+z))


def inventory():
    expected=defaultdict(list)
    for i in DATA:
        lot=BUILDINGS[i]
        for name,row in facades.parts(i,lot):
            expected['Street',name].append(tuple(t*100 for t in row[:3]))
        x,y,z,_=frame(i)
        top=z+lot['floors']*3.35+.55
        expected['Porto',('ivory','sand','salmon','oat','pearl')[i%5]].append((100*x,100*y,50*(top+lot['low']-1)))
        for s in (-1,1):
            expected['Porto','terracotta'].append(point(i,0,s*(DATA[i]['depth']+.94)/4,top+.65-z).to_tuple())
    found=defaultdict(list)
    counts=Counter()
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor,u.PryorsScenery):continue
        fields=actor.get_actor_label().split()
        key=tuple(fields[:2])
        if len(fields)!=4 or key not in expected:continue
        comp=actor.get_editor_property('pieces')
        for n in range(comp.get_instance_count()):
            p=comp.get_instance_transform(n,world_space=True).translation
            if not (-24100<p.x<-2300 and 20200<p.y<26000):continue
            if any(math.dist(p.to_tuple(),q)<1 for q in expected[key]):
                found[actor].append(n)
                counts[key]+=1
    for family in ('Street','Porto'):
        seen={k:v for k,v in counts.items() if k[0]==family}
        target={k:len(v) for k,v in expected.items() if k[0]==family}
        assert not seen or seen==target,(seen,target)
    return found


def owned():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag('Porto08')]


def place():
    meshes={i:u.EditorAssetLibrary.load_asset(ASSET+str(i)) for i in DATA}
    assert all(meshes.values())
    batches=inventory()
    previous=owned()
    assert previous or any(a.get_actor_label().startswith('Porto ') for a in batches)
    if previous:assert ACT.destroy_actors(previous)
    for actor,indices in batches.items():
        comp=actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for index in reversed(indices):assert comp.remove_instance(index)
    for i,mesh in meshes.items():
        actor=ACT.spawn_actor_from_class(u.StaticMeshActor,point(i),u.Rotator(yaw=math.degrees(frame(i)[3])))
        actor.set_actor_label('Porto08_'+str(i))
        props(actor,tags=[u.Name('Porto08')])
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.static_mesh_component.set_collision_profile_name('BlockAll')
    ACT.select_nothing()
    return len(owned())


install=place


def verify(world):
    actors=owned()
    assert len(actors)==3 and not inventory()
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    for i,row in DATA.items():
        actor,=[a for a in actors if a.get_actor_label()=='Porto08_'+str(i)]
        mesh=actor.static_mesh_component.static_mesh
        assert mesh==u.EditorAssetLibrary.load_asset(ASSET+str(i))
        assert all(mesh.get_material(n) for n in range(8))
        y=row['depth']/2+1.45
        previous=None
        for n in range(21):
            x=(n/20-.5)*(row['width']-1)
            p=point(i,x,y)
            hit=u.SystemLibrary.line_trace_single(world,point(i,x,y,2),point(i,x,y,row['base']-4),*args)
            assert hit,(i,n)
            p.z=hit.to_tuple()[5].z+123
            if previous:
                blocking=u.SystemLibrary.capsule_trace_single(world,previous,p,42,96,*args)
                assert not blocking,(i,n,blocking)
            if n in (3,10,17):
                end=point(i,x,y-2)
                end.z=p.z
                assert u.SystemLibrary.line_trace_single(world,p,end,*args),(i,n)
            previous=p
    u.log('PORTO08 PASS three lodges, 63 ground probes, 60 sweeps, nine barriers')
    return True


if __name__=='__main__':
    editor=u.EditorLoadingAndSavingUtils
    world=editor.load_map(SRC)
    assert world and inventory()
    run()
    assert editor.save_map(world,DST)
    world=editor.load_map(DST)
    assert world.get_path_name().startswith(DST+'.')
    assert place()==place()==3
    assert editor.save_map(world,DST)
    verify(editor.load_map(DST))
