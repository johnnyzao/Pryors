"""Apply the approved corner relief after V3. Dry run by default."""
import hashlib
import math
import os
from pathlib import Path
import unreal as u

LEVEL='/Game/Pryors/Maps/PortoGaia'
FILE=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir()))/'Pryors/Maps/PortoGaia.umap'
MESH='/Game/Pryors/Environments/Interiors/Porto34/SM_QuayHeron'
TAG='Porto34'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)

def fingerprint():
    return str(FILE.stat().st_mtime_ns)+':'+hashlib.sha256(FILE.read_bytes()).hexdigest()

def place(save=False):
    expected=os.getenv('PORTO34_LOCK')
    if save:
        assert expected and fingerprint()==expected, 'Map reservation changed before loading'
    assert levels.load_level(LEVEL)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    mesh=u.load_asset(MESH)
    assert mesh and mesh.get_num_triangles(0)>0
    yaw=math.atan2(2657.9,474.7)
    def point(x,y,z):
        return u.Vector(-43496.9+math.cos(yaw)*x-math.sin(yaw)*y,
                        20905.9+math.sin(yaw)*x+math.cos(yaw)*y,z)
    def trace(a,b):
        hit=u.SystemLibrary.line_trace_single(world,point(*a),point(*b),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
        assert hit, (a,b)
        return hit.to_tuple()[5]
    for x,y in [(55,-80),(-80,55)]:
        for z in [500,650,780]:
            h=trace((x,y,z),(55,55,z))
            p=point(max(0,x),max(0,y),z)
            assert math.dist(h.to_tuple(),p.to_tuple())<6,(h,p)
    for x in (60,105,145):
        h=trace((x,-15,650),(x,-15,200))
        assert 21<473-h.z<44,h
    origin=point(-4.5,-4.5,473)
    rot=u.Rotator(yaw=math.degrees(yaw))
    def found():
        return [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    def others():
        return {a.get_name() for a in actors.get_all_level_actors() if not a.actor_has_tag(TAG)}
    def furniture():
        return {a.get_name() for a in actors.get_all_level_actors() if a.actor_has_tag('Porto35')}
    preserved=others()
    street=furniture()
    if save:
        assert len(street)==5,street
    previous=found()
    assert len(previous)<=1
    if previous:
        a=previous[0]
        assert isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==mesh
        a.set_actor_location_and_rotation(origin,rot,False,True)
    else:
        a=actors.spawn_actor_from_object(mesh,origin,rot)
        a.set_editor_property('tags',['FozWorld',TAG])
    a.set_actor_label('Porto34_QuayHeron')
    a.set_folder_path('Porto34')
    component=a.static_mesh_component
    # The named profile survives component registration when the level reopens.
    component.set_collision_profile_name('NoCollision')
    a.modify()
    component.set_cast_shadow(True)
    actors.select_nothing()
    assert len(found())==1 and others()==preserved
    assert not component.is_query_collision_enabled()
    assert mesh.get_material(0).get_name()=='M_QuayHeron'
    assert [mesh.get_num_triangles(i) for i in range(3)]==[2163,1027,291]
    u.log('PORTO34 staged '+str(a.get_actor_bounds(False)))
    if save:
        assert fingerprint()==expected,'Map reservation changed before save'
        assert levels.save_current_level()
        u.log('PORTO34 saved '+fingerprint())
        assert levels.load_level(LEVEL)
        assert len(found())==1 and others()==preserved
        a=found()[0]
        assert a.static_mesh_component.static_mesh==mesh
        assert a.static_mesh_component.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        assert str(a.static_mesh_component.get_collision_profile_name())=='NoCollision'
        assert not a.static_mesh_component.is_query_collision_enabled()
        assert math.dist(a.get_actor_location().to_tuple(),origin.to_tuple())<.1
        assert furniture()==street
        u.log('PORTO34 verified after reload, preserved five Porto35 actors')
        world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
        def walk_point(x,y):
            return point(x,y,trace((x,y,650),(x,y,200)).z+100)
        steps=0
        for radius in (65,100,150):
            route=[walk_point(x,-radius) for x in range(400,-radius,-10)]
            route.extend(walk_point(-radius,y) for y in range(-radius,301,10))
            for start,end in zip(route,route[1:]):
                assert not u.SystemLibrary.capsule_trace_single(world,start,end,40,92,*args),(start,end)
                steps+=1
        u.log(f'PORTO34 PASS {steps} capsule sweeps on reopened level')
    return a

if __name__=='__main__':
    place(os.getenv('PORTO34_SAVE')=='1')
