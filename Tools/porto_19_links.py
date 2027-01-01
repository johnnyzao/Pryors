"""Install after Porto19, before regenerating facades. Only central saves PortoGaia."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT/'Tools'), str(RIVER/'Facades')]
import facades
import porto_19_arrabida as bridge

LOTS = (260, 262, 88, 90)
NAME = 'SM_ArrabidaLinks'
PATH = bridge.DEST + '/' + NAME
TAG = 'Porto19Links'
TRIAL = '/Game/Developers/Porto19Road/PortoGaia'
ACT = bridge.ACTORS
LIB = bridge.LIB
put = bridge.configure


def orientation(mesh):
    bounds = mesh.get_bounding_box()
    hulls = mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('convex_elems')
    ue.log(f'ARRABIDA_LINKS {bounds.min} {bounds.max} triangles={mesh.get_num_triangles(0)} hulls={len(hulls)}')
    assert len(hulls) >= 300
    assert {key for _,key,_ in bridge.slots(mesh)} == set(bridge.MATERIALS)
    assert all(mesh.get_material(i) == mat for i,_,mat in bridge.slots(mesh))
    for angle in (0,90,180,270):
        x,y = bounds.min.x+bounds.max.x, bounds.min.y+bounds.max.y
        for _ in range(angle//90):
            x,y = -y,x
        if abs(x+580)<2 and abs(y-3000)<2:
            return angle
    raise ValueError('Unexpected approach orientation')


def build():
    ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    opts = put(ue.FbxImportUI(), automated_import_should_detect_type=False,
               mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_mesh=True,
               import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False)
    put(opts.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
        build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True, force_front_x_axis=False,
        one_convex_hull_per_ucx=True, normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = put(ue.AssetImportTask(), filename=str(bridge.SOURCE/'Approaches'/(NAME+'.fbx')),
               destination_path=bridge.DEST, destination_name=NAME, automated=True,
               save=False, replace_existing=True, options=opts)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.get_editor_property('imported_object_paths')
    mesh = LIB.load_asset(PATH)
    for i,_,mat in bridge.slots(mesh):
        mesh.set_material(i,mat)
    orientation(mesh)
    assert LIB.save_loaded_asset(mesh,False)


def inventory():
    buildings = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings']
    reserved = json.loads((RIVER/'game.json').read_text(encoding='utf8'))['reserved']
    assert not set(LOTS).intersection(reserved) and not set(LOTS).intersection(facades.RUNTIME_SITES)
    expected = defaultdict(set)
    def key(x,y,z):
        return tuple(round(v*100) for v in (x,y,z))
    for i in LOTS:
        lot = buildings[i]
        assert lot['kind'] == 'scenery'
        a,b,c = lot['p'][:3]
        x,y = [(v+w)/2 for v,w in zip(a,c)]
        top = lot['base'] + 3.35*lot['floors'] + .55
        color = ('ivory','sand','salmon','oat','pearl')[i%5]
        expected['Porto',color].add(key(x,y,(lot['low']-1+top)/2))
        count = max(1,int(math.dist(a,b)/3.5))
        for s in (-1,1):
            expected['Porto','terracotta'].add(key(x+s*(c[0]-b[0])/4,y+s*(c[1]-b[1])/4,top+.65))
            for j in range(count):
                t = (j+.5)/count-.5
                for floor in range(lot['floors']):
                    expected['Porto','shade'].add(key(x+t*(b[0]-a[0])+s*(c[0]-b[0])*.501,
                        y+t*(b[1]-a[1])+s*(c[1]-b[1])*.501,lot['base']+floor*3.35+1.85))
        for name,row in facades.parts(i,lot):
            expected['Street',name].add(key(*row[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor,ue.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        if len(fields)!=4 or tuple(fields[:2]) not in expected:
            continue
        group = tuple(fields[:2])
        comp = actor.get_editor_property('pieces')
        for j in range(comp.get_instance_count()):
            p = comp.get_instance_transform(j,world_space=True).translation
            if not (-52000<p.x<-47000 and 31000<abs(p.y)<42000):
                continue
            coords = (p.x,p.y,p.z)
            if tuple(map(round,coords)) in expected[group] or any(
                    math.dist(coords,q)<1 for q in expected[group]):
                found[actor].append(j)
                counts[group] += 1
    ue.log(f'ARRABIDA_LINKS inventory {counts}')
    for group,positions in expected.items():
        if found and group[0]=='Porto' and (group[1]!='shade' or counts[group]):
            assert counts[group]==len(positions), (group,counts[group],len(positions))
    return found


def place():
    mesh = LIB.load_asset(PATH)
    yaw = orientation(mesh)
    old = [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert all(isinstance(a,ue.StaticMeshActor) and a.static_mesh_component.static_mesh==mesh for a in old)
    batches = inventory()
    assert batches or old, 'Missing approach frontage'
    for actor,indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for j in reversed(indices):
            assert comp.remove_instance(j)
    if old:
        assert ACT.destroy_actors(old)
    actor = ACT.spawn_actor_from_object(mesh,ue.Vector(-48000,0,0),ue.Rotator(yaw=yaw))
    actor.set_actor_label('Porto19 Arrabida Links')
    import porto_asphalt
    porto_asphalt.surface(actor.static_mesh_component)
    put(actor,tags=[ue.Name(TAG)])
    actor.static_mesh_component.set_collision_profile_name('BlockAll')
    bridge.place(protected=False)
    return actor


def verify(world):
    bridge.verify(world,protected=False)
    assert not inventory()
    assert sum(a.actor_has_tag(TAG) for a in ACT.get_all_level_actors())==1
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    trace = ue.SystemLibrary
    # Check the four surface streets underneath and both existing junctions.
    roads = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['roads']
    names = ('Rua da Reboleira','Rua de Ferreira Borges','Rua de Cândido dos Reis',
             'Rua do Choupelo','Rua de Mouzinho da Silveira','Rua de General Torres')
    for name in names:
        road = next(r for r in roads if r['name']==name)
        samples = [ue.Vector(x*100,y*100,z*100+220) for x,z,y in road['profile'] if -504<x<-467]
        assert len(samples)>5, name
        for a,b in zip(samples,samples[1:]):
            assert not trace.box_trace_single(world,a,b,ue.Vector(120,120,125),
                                              ue.Rotator(),*args), (name,a,b)
        ue.log(f'ARRABIDA_LINKS clear {name} samples={len(samples)}')
    def smooth(t):
        t = min(1,max(0,t))
        return t*t*(3-2*t)
    for side,end,target in [(-1,386,34.37),(1,416,37.75)]:
        for lane in (-5.5,-2,2,5.5):
            prev = None
            for station in range(169,end+18):
                x = -480 - 5.8*smooth((station-171.42)/158.58)+lane
                z = 45+(target-45)*smooth((station-171.42)/(end-171.42))
                p = ue.Vector(x*100,side*station*100,z*100)
                hit = trace.line_trace_single(world,p+ue.Vector(0,0,400),p-ue.Vector(0,0,80),*args)
                assert hit, (side,lane,station)
                floor = hit.to_tuple()[4]
                if station < end-2:
                    assert abs(floor.z-p.z)<5,(lane,station,floor,p)
                if prev:
                    assert abs(floor.z-prev.z)<26,(lane,station,prev,floor)
                    offset = ue.Vector(0,0,153)
                    block = trace.box_trace_single(world,prev+offset,floor+offset,ue.Vector(103,225,95),
                                                   ue.Rotator(),*args)
                    assert not block,(lane,station,block.to_tuple() if block else '')
                prev = floor
    # Check the swept space below the deck on both legs of the Gaia cable line.
    for lane in (-2.65,2.65):
        for d in range(38,72):
            t = (d-11)/106.6
            z = 8+26*t-4.4*t*(1-t)+4
            x = -124+(d-435.5)*math.cos(.365)-lane*math.sin(.365)
            y = 326+(d-435.5)*math.sin(.365)+lane*math.cos(.365)
            p = ue.Vector(x*100,y*100,z*100)
            assert not trace.box_trace_single(world,p-ue.Vector(0,0,269),p,ue.Vector(160,160,119),
                                              ue.Rotator(),*args), (lane,d,p)
    ue.log('ARRABIDA_LINKS PASS')


if __name__ == '__main__':
    build()
    ed = ue.EditorLoadingAndSavingUtils
    world = ed.load_map('/Game/Pryors/Maps/PortoGaia')
    assert ed.save_map(world,TRIAL)
    world = ed.load_map(TRIAL)
    assert world.get_path_name().startswith(TRIAL+'.')
    place()
    place()
    ACT.select_nothing()
    assert ed.save_map(world,TRIAL)
    verify(ed.load_map(TRIAL))
