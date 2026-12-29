"""Install the C2 cafe in a loaded PortoGaia world. Saving belongs to the city coordinator."""
import math
from pathlib import Path
import sys
import unreal as ue

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
from foz_world import block

INDEX=41
TAG='PortoC2'
LEVEL='/Game/Pryors/Maps/PortoGaia'
ART='/Game/Pryors/Environments/PortoC2/'
CENTRE=(189.37,236.46)
YAW=15.676459038262687
FLOOR=10.147
C,S=math.cos(math.radians(YAW)),math.sin(math.radians(YAW))
ACTORS=ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS=ue.get_editor_subsystem(ue.LevelEditorSubsystem)

def world(x,y,z):
    return ue.Vector(100*(CENTRE[0]+x*C-y*S),100*(CENTRE[1]+x*S+y*C),100*(FLOOR+z))

def shell():
    matches=[]
    for actor in ACTORS.get_all_level_actors():
        if not isinstance(actor,ue.PryorsScenery):
            continue
        label=actor.get_actor_label()
        if not label.startswith(('Porto sand ','Porto shade ','Porto terracotta ')):
            continue
        pieces=actor.get_editor_property('pieces')
        ids=[]
        for i in range(pieces.get_instance_count()):
            pos=pieces.get_instance_transform(i,world_space=True).translation
            u,v,z=pos.x/100-CENTRE[0],pos.y/100-CENTRE[1],pos.z/100
            x,y=C*u+S*v,C*v-S*u
            if label.startswith('Porto sand '):
                hit=abs(x)<.03 and abs(y)<.03 and abs(z-16.181)<.02
            elif label.startswith('Porto terracotta '):
                hit=abs(x)<.03 and abs(abs(y)-6.749)<.03 and abs(z-25.751)<.02
            else:
                hit=(abs(abs(y)-13.525)<.03 and abs(x)<29 and
                    min(abs(z-h) for h in (19.701,23.051))<.02 and
                    abs(x-round(x/(59.9915/17))*(59.9915/17))<.03)
            if hit:ids.append(i)
        if ids:matches.append((pieces,ids))
    return matches

def remove_shell():
    found=shell()
    total=sum(len(ids) for _,ids in found)
    if total not in (0,71):raise RuntimeError(f'C2 unexpected scenery count {total}')
    for pieces,ids in found:
        pieces.get_owner().modify()
        pieces.modify()
        for i in reversed(ids):
            assert pieces.remove_instance(i)
    ue.log(f'C2 removed {total} scenery instances')
    return total

def spawn(kind,title,x,y,z):
    a=ACTORS.spawn_actor_from_class(kind,world(x,y,z),ue.Rotator(yaw=YAW,pitch=0,roll=0))
    a.set_actor_label('C2 '+title)
    a.set_editor_property('tags',['PryorsGenerated','FozWorld',TAG])
    return a

def place():
    assert ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith(LEVEL+'.')
    meshes={part:ue.EditorAssetLibrary.load_asset(ART+'SM_C2'+part) for part in ('Structure','Fittings')}
    assert all(meshes.values())
    remove_shell()
    old=[a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:assert ACTORS.destroy_actors(old)
    for part,mesh in meshes.items():
        a=spawn(ue.StaticMeshActor,part,0,0,0)
        comp=a.static_mesh_component
        comp.set_static_mesh(mesh)
        if part=='Structure':
            building=a
            block(a,comp)
        else:
            comp.set_collision_profile_name('NoCollision')
            a.set_actor_enable_collision(False)
    for x in (-11.18,0,11.18):
        for y in (-4.2,4.6):
            a=spawn(ue.PointLight,'Downlight',x,y,3.35)
            light=a.get_component_by_class(ue.PointLightComponent)
            light.set_mobility(ue.ComponentMobility.MOVABLE)
            light.set_cast_shadows(False)
            light.set_intensity(1800.)
            light.set_light_color(ue.LinearColor(1,.79,.60,1))
            light.set_editor_property('attenuation_radius',770.)
            light.set_editor_property('max_draw_distance',3200.)
    assert len([a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)])==8

    ue.log('C2 placement complete')
    return building


def verify(ignore_bank=False):
    """Probe the saved map by default. Import smoke tests can omit the uncut bank."""
    editor=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
    level=editor.get_editor_world()
    assert level.get_path_name().startswith(LEVEL+'.')
    actors=ACTORS.get_all_level_actors()
    placed=[a for a in actors if a.actor_has_tag(TAG)]
    assert len(placed)==8 and not shell()
    for part in ('Structure','Fittings'):
        matches=[a for a in placed if isinstance(a,ue.StaticMeshActor) and
                 a.static_mesh_component.get_editor_property('static_mesh').get_path_name().split('.')[0]==ART+'SM_C2'+part]
        assert len(matches)==1,part
        a=matches[0]
        assert math.dist(a.get_actor_location().to_tuple(),world(0,0,0).to_tuple())<.2
        assert abs(a.get_actor_rotation().yaw-YAW)<.01
        assert a.static_mesh_component.is_query_collision_enabled()==(part=='Structure')
    ignored=[a for a in actors if a.get_actor_label()=='RiverGround0'] if ignore_bank else []
    def trace(a,b):
        return ue.SystemLibrary.line_trace_single(level,world(*a),world(*b),ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                  False,ignored,ue.DrawDebugTrace.NONE,True)
    samples=0
    for x in (-1.35,-.55,0,.55,1.35):
        for i in range(-53,12):
            y=i*.25
            hit=trace((x,y,1.92),(x,y,-.55))
            assert hit,(x,y,'no floor')
            h=hit.to_tuple()[5].z-FLOOR*100
            assert abs(h)<(13 if y<-9.65 else 1.5),(x,y,h)
            samples+=1
    routes=[((x,-13.25),(x,2.7)) for x in (-1.35,-.55,0,.55,1.35)]
    for sign in (-1,1):
        routes.extend([((0,-2.9),(13.45*sign,-2.9)),((5.95*sign,1.3),(5.95*sign,6.1)),
                       ((5.95*sign,4.2),(8.94*sign,4.2)),((8.94*sign,-2.9),(8.94*sign,6.1)),
                       ((16.6*sign,-9.6),(16.6*sign,10.45))])
    routes.append(((-16.6,10.45),(16.6,10.45)))
    for a,b in routes:
        for h in (.4,1.,1.78):
            assert not trace((*a,h),(*b,h)) and not trace((*b,h),(*a,h)),(a,b,h)
    assert trace((0,2.7,.5),(0,4.2,.5)),'Missing counter collision'
    ue.log(f'C2 VERIFY PASS floor={samples} traces={len(routes)*6} ignore_bank={ignore_bank} scenery=0')

def trial():
    assert LEVELS.load_level(LEVEL)
    place()
    verify(ignore_bank=True)
    ue.log('C2 TRIAL PASS transient placement only, map untouched')

if __name__=='__main__':
    assert LEVELS.load_level(LEVEL)
    verify()

