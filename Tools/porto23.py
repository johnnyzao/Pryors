"""Install the stadium on lots 215 and 216. Shared saves belong to central."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
import facades

LOTS = (215,216)
PLAN = json.loads((RIVER/'layout.json').read_bytes())['buildings']
ANGLE = math.atan2(-.19,.982)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
MESH = '/Game/Pryors/Art/PortoGaia/Stadium/SM_Stadium'
TAG = 'Porto23'
COPY = '/Game/Developers/PortoGaia_23'

def point(x,y,z):
    c,s = math.cos(ANGLE),math.sin(ANGLE)
    return ue.Vector(47000+c*x-s*y,-53200+s*x+c*y,4504+z)

def inventory():
    expected = defaultdict(list)
    for i,anchor in zip(LOTS,([451.707,-562.95],[457.555,-525.744])):
        lot = PLAN[i]
        a,b,c = lot['p'][:3]
        assert a==anchor and lot['kind']=='scenery'
        for name,params in facades.parts(i,lot):
            expected[True,name].append(tuple(t*100 for t in params[:3]))
        center = tuple(50*(p+q) for p,q in zip(a,c))
        expected[False,('ivory','sand')[i-215]].append(center)
        for sign in (-1,1):
            expected[False,'terracotta'].append(tuple(x+25*sign*(p-q) for x,p,q in zip(center,c,b)))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor,ue.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields)!=4 or fields[0]!=('Street' if street else 'Porto'):
            continue
        key = street,fields[1]
        if key not in expected:
            continue
        comp = actor.get_editor_property('pieces')
        for j in range(comp.get_instance_count()):
            p = comp.get_instance_transform(j,world_space=True).translation
            if abs(p.x-47000)>2300 or abs(p.y+53200)>3400:
                continue
            if any(math.dist((p.x,p.y,p.z)[:len(q)],q)<.5 for q in expected[key]):
                counts[key]+=1
                found[actor].append(j)
    for group in (True,False):
        wanted = Counter({k:len(v) for k,v in expected.items() if k[0]==group})
        got = Counter({k:v for k,v in counts.items() if k[0]==group})
        ue.log(f'PORTO23 matched {sum(got.values())} missing={wanted-got} excess={got-wanted}')
        if got and got!=wanted:
            raise RuntimeError('Partial lot match')
    return found

def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]

def place():
    mesh = ue.EditorAssetLibrary.load_asset(MESH)
    assert mesh and len(owned())<=1
    bounds = mesh.get_bounding_box()
    for axis,limit in [('x',1300),('y',2400)]:
        assert abs(getattr(bounds.min,axis)+limit)<.1 and abs(getattr(bounds.max,axis)-limit)<.1
    for actor,indices in inventory().items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)
    loc,rot = point(0,0,0),ue.Rotator(yaw=math.degrees(ANGLE))
    actor = owned()[0] if owned() else ACTORS.spawn_actor_from_class(ue.StaticMeshActor,loc,rot)
    actor.set_actor_location_and_rotation(loc,rot,False,True)
    actor.set_actor_label('Porto23_Stadium')
    actor.set_editor_property('tags',[TAG,'FozWorld'])
    actor.static_mesh_component.set_static_mesh(mesh)
    actor.static_mesh_component.set_collision_profile_name('BlockAll')
    ACTORS.select_nothing()
    return 1

def verify(world=None):
    assert not inventory()
    actor, = owned()
    assert actor.static_mesh_component.static_mesh==ue.EditorAssetLibrary.load_asset(MESH)
    world = actor.get_world()
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    for y in (-400,0,400):
        h = ue.SystemLibrary.line_trace_single(world,point(-1140,y,90),point(-1140,y,-80),*args)
        assert h and abs(h.to_tuple()[4].z-4504)<3, y
    heights = []
    for x in range(-1510,-1129,10):
        floor = ue.SystemLibrary.line_trace_single(world,point(x,0,100),point(x,0,-160),*args)
        assert floor,x
        z = floor.to_tuple()[4].z-4504
        if heights:
            assert -5 <= z-heights[-1] <= 23,(x,z,heights)
        heights.append(z)
        hit = ue.SystemLibrary.capsule_trace_single(world,point(x,0,z+138),point(x,0,z+139),40,92,*args)
        assert not hit,(x,z)
    ue.log(f'PORTO23 entry heights {heights}')
    for a,b in [((-1120,-460),(-1120,460))]:
        hit = ue.SystemLibrary.capsule_trace_single(world,point(*a,114),point(*b,114),42,96,*args)
        assert not hit,(a,b,hit.to_tuple() if hit else '')
    wall = ue.SystemLibrary.line_trace_single(world,point(-1160,75,120),point(0,75,120),*args)
    assert wall and actor.static_mesh_component in wall.to_tuple()
    ue.log('PORTO23 PASS one stadium, plaza, west approach, wall, lots 215 and 216')

if __name__=='__main__':
    editor = ue.EditorLoadingAndSavingUtils
    world = editor.load_map('/Game/Pryors/Maps/PortoGaia')
    assert world and editor.save_map(world,COPY)
    world = editor.load_map(COPY)
    assert world and COPY in world.get_path_name()
    place()
    assert editor.save_map(world,COPY)
    assert editor.load_map(COPY)
    verify()
