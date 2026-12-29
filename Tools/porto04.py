"""Cathedral, lot 453. place() never saves the caller's world."""
import json
import math
import os
from pathlib import Path
import sys
from collections import Counter, defaultdict
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0, str(RIVER / 'Facades'))
sys.path.insert(0, str(ROOT / 'Tools'))
import facades

LOT = json.loads((RIVER / 'layout.json').read_text(encoding='utf8'))['buildings'][453]
A, B, C = LOT['p'][:3]
ANGLE = math.atan2(B[1]-A[1], B[0]-A[0])
ACT = u.get_editor_subsystem(u.EditorActorSubsystem)
SRC = '/Game/Pryors/Maps/PortoGaia'
DST = '/Game/Pryors/Maps/Porto04/PortoGaia'
MESH = '/Game/Pryors/Maps/PortoGaia/Cathedral/SM_Cathedral'


def point(x, y, z):
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return u.Vector(50*(A[0]+C[0])+c*x-s*y, 50*(A[1]+C[1])+s*x+c*y, LOT['base']*100+z)


def inventory():
    expected = defaultdict(list)
    for name, row in facades.parts(453, LOT):
        expected[name].append(tuple(t*100 for t in row[:3]))
    found = defaultdict(list)
    counts = Counter()
    for actor in ACT.get_all_level_actors():
        if not isinstance(actor, u.PryorsScenery):
            continue
        fields = actor.get_actor_label().split()
        street = actor.actor_has_tag('PortoStreetV3')
        if len(fields)!=4 or fields[0]!=('Street' if street else 'Porto'):
            continue
        name = fields[1]
        if name not in (expected if street else ('oat','terracotta')):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            p = comp.get_instance_transform(i,world_space=True).translation
            if abs(p.x+2164)>1500 or abs(p.y+53672)>2000:
                continue
            if street:
                match = any(math.dist((p.x,p.y,p.z),q)<.3 for q in expected[name])
            else:
                match = any(math.hypot(p.x-q.x,p.y-q.y)<1 for q in
                            [point(0,y,0) for y in ((0,) if name=='oat' else (-500,500))])
            if match:
                found[actor].append(i)
                counts[name]+=1
    target = Counter({k:len(v) for k,v in expected.items()})
    u.log(f'CATHEDRAL inventory {counts} V3={target}')
    if counts:
        assert counts['terracotta']==2 and counts['oat']==1
        counts.subtract(terracotta=2,oat=1)
        assert not +counts or +counts==target
    return found


def place():
    mesh = u.EditorAssetLibrary.load_asset(MESH)
    cube = u.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Cube')
    assert mesh and cube
    batches = inventory()
    previous = [a for a in ACT.get_all_level_actors() if a.actor_has_tag('Porto04')]
    assert batches or any(a.get_actor_label()=='Porto04_Cathedral' for a in previous)
    if previous:
        assert ACT.destroy_actors(previous)
    for actor, indices in batches.items():
        comp = actor.get_editor_property('pieces')
        actor.modify()
        comp.modify()
        for i in reversed(indices):
            assert comp.remove_instance(i)

    def spawn(cls, label, x, y, z):
        actor = ACT.spawn_actor_from_class(cls, point(x,y,z), u.Rotator(yaw=math.degrees(ANGLE)))
        actor.set_actor_label('Porto04_'+label)
        actor.set_editor_property('tags',[u.Name('Porto04')])
        return actor

    church = spawn(u.StaticMeshActor,'Cathedral',0,0,0)
    church.static_mesh_component.set_static_mesh(mesh)
    church.static_mesh_component.set_collision_profile_name('NoCollision')

    def shape(label,x,y,bottom,dx,dy,height):
        actor = spawn(u.StaticMeshActor,label,94*x,-80-94*y,94*(bottom+height/2))
        comp = actor.static_mesh_component
        comp.set_static_mesh(cube)
        actor.set_actor_scale3d(u.Vector(.94*dx,.94*dy,.94*height))
        comp.set_collision_profile_name('BlockAll')
        comp.set_visibility(False)
        comp.set_cast_shadow(False)
        actor.set_actor_hidden_in_game(True)

    shape('Nave',1,0,-.55,22,12.6,13.65)
    shape('Front',-10.48,0,-.5,1.04,9.3,14.4)
    for side in (-1,1):
        shape(f'Tower{side}',-8.66,6.66*side,-.55,5.08,4.92,16.75)
        shape(f'Aisle{side}',2.94,7.16*side,-.45,17.88,2.16,8.35)
        shape(f'Rail{side}',1+side*3.96,-10.78,0,4.3,.32,1.26)
        shape(f'Jamb{side}',-11.33,2.1,0,.7,1.21,5.65)
    for i in range(5):
        d=2.76-i*.34
        shape(f'Step{i}',-11-d/2,0,0,d,7-i*.34,.16*(i+1))
    for i in range(4):
        shape(f'GalleryStep{i}',1,-9.41,0,12.6-i*.2,3.46-i*.49,.16*(i+1))
        shape(f'Pier{i}',-4.82+i*3.88,-9.82,.64,.78,.78,3.75)
    shape('GalleryRoof',1,-9.22,5.98,12.55,2.34,.33)
    ACT.select_nothing()
    return church


def verify(world):
    assert not inventory()
    labels=[a.get_actor_label() for a in ACT.get_all_level_actors() if a.actor_has_tag('Porto04')]
    assert len(set(labels))==len(labels)==25, labels
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
    for a,b in [((-1450,-810),(-1450,810)),((1330,-810),(1330,810)),((94,1100),(94,760))]:
        hit=u.SystemLibrary.capsule_trace_single(world,point(*a,175),point(*b,175),42,96,*args)
        assert not hit,(a,b,hit.to_tuple())
    for i in range(5):
        x=-94*(13.76-.34*i-.17)
        hit=u.SystemLibrary.line_trace_single(world,point(x,-80,140),point(x,-80,-80),*args)
        assert hit and abs(hit.to_tuple()[4].z-4500-15.04*(i+1))<2,(i,hit)
    for a,b in [((-1400,-80),(-900,-80)),((94,1040),(94,620))]:
        assert u.SystemLibrary.line_trace_single(world,point(*a,135),point(*b,135),*args)
    u.log('PORTO04 routes, steps, walls and repeat placement PASS')
