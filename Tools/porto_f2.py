"""Install only the Gaia pharmacy in an already open Porto level."""
from pathlib import Path
import math
import json
import unreal as ue
from foz_world import block

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT/'Assets/Environments/Pharmacy/F2/placement.json').read_text())
MODEL = '/Game/Pryors/Environments/Pharmacy/SM_PortoF2'
TAG = 'PortoF2'
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)


def matches():
    """Match the exact generated body, two roof slabs and 48 windows, in world cm."""
    building = json.loads((ROOT/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))['buildings'][431]
    assert building['floors']==3 and building['base']==45
    a,b,c = building['p'][:3]
    x,y = [(i+j)*50 for i,j in zip(a,c)]
    low,top = building['low']-1,building['base']+building['floors']*3.35+.55
    expected = {'sand':[(x,y,(low+top)*50)],'terracotta':[],'shade':[]}
    for side in (-1,1):
        dx,dy = [(j-i)*side*100 for i,j in zip(b,c)]
        expected['terracotta'].append((x+dx/4,y+dy/4,(top+.65)*100))
        count=int(math.dist(a,b)/3.5)
        for j in range(count):
            t=((j+.5)/count-.5)*100
            for floor in range(building['floors']):
                expected['shade'].append((x+t*(b[0]-a[0])+dx*.501,y+t*(b[1]-a[1])+dy*.501,
                                          (building['base']+floor*3.35+1.85)*100))
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,ue.PryorsScenery):
            continue
        label=actor.get_actor_label().split()
        if len(label)<2 or label[0]!='Porto' or label[1] not in expected:
            continue
        parts=actor.get_editor_property('pieces')
        ids=[]
        for i in reversed(range(parts.get_instance_count())):
            pos=parts.get_instance_transform(i,world_space=True).translation
            if abs(pos.x-x)>2200 or abs(pos.y-y)>2200:
                continue
            if any(math.dist((pos.x,pos.y,pos.z),p)<.5 for p in expected[label[1]]):
                ids.append(i)
        if ids:
            yield actor,parts,ids


def place():
    model=ue.EditorAssetLibrary.load_asset(MODEL)
    assert model and model.get_num_triangles(0)>0
    found=list(matches())
    count=sum(len(ids) for _,_,ids in found)
    assert count in (0,51), f'F2 unexpected placeholder count {count}'
    for actor,parts,ids in found:
        actor.modify()
        parts.modify()
        for i in ids:
            assert parts.remove_instance(i)
    assert not list(matches())
    old=[a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert len(old)<=1
    hall=old[0] if old else actors.spawn_actor_from_class(ue.StaticMeshActor,ue.Vector(*PLAN['origin_cm']),
                                                        ue.Rotator(yaw=PLAN['yaw'],pitch=0,roll=0))
    hall.set_actor_label('F2 Pharmacy')
    hall.set_editor_property('tags',['PryorsGenerated','FozWorld',TAG])
    hall.static_mesh_component.set_static_mesh(model)
    block(hall,hall.static_mesh_component)
    ue.log(f'PORTO_F2 placed removed={count} location={hall.get_actor_location()}')
    return hall


def verify():
    halls=[a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    assert len(halls)==1 and not list(matches())
    hall=halls[0]
    comp=hall.static_mesh_component
    assert comp.get_editor_property('static_mesh').get_path_name().split('.')[0]==MODEL
    assert comp.is_query_collision_enabled() and hall.get_actor_enable_collision()
    assert math.dist(tuple(hall.get_actor_location().to_tuple()),PLAN['origin_cm'])<.1
    assert abs(hall.get_actor_rotation().yaw-PLAN['yaw'])<.01
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    yaw=math.radians(PLAN['yaw'])
    def point(x,y,z):
        a,b,c=PLAN['origin_cm']
        return ue.Vector(a+x*math.cos(yaw)-y*math.sin(yaw),b+x*math.sin(yaw)+y*math.cos(yaw),c+z)
    def trace(a,b):
        return ue.SystemLibrary.line_trace_single(world,a,b,ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],
                                                  ue.DrawDebugTrace.NONE,True)
    probes=0
    for x in (-130,0,130):
        for y in range(-1550,1201,25):
            hit=trace(point(x,y,210),point(x,y,-90))
            assert hit, (x,y,'no floor')
            location=hit.to_tuple()[5]
            expected=PLAN['origin_cm'][2]+2.4*max(0,min(1,(y+1345.35)/180.35))
            assert abs(location.z-expected)<3,(x,y,location.z,expected)
            probes+=1
        for z in (50,100,175):
            assert not trace(point(x,-1520,z),point(x,1170,z)),(x,z,'obstruction')
    ue.log(f'PORTO_F2 VERIFY PASS floor={probes} lanes=3 placeholder=0')
