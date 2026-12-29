"""T1 editor placement. The Porto coordinator owns map and ground saves."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import unreal as ue
from porto_t1_fit import local,world,YAW
from foz_world import block

TAG='PortoT1'
LEVEL='/Game/Pryors/Maps/PortoGaia'
ASSET='/Game/Pryors/Environments/Interiors/PortoT1/SM_T1Structure'
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)

def remove_shell():
    found=[]
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,ue.PryorsScenery):continue
        label=actor.get_actor_label()
        if not label.startswith(('Porto sand ','Porto shade ','Porto terracotta ')):continue
        pieces=actor.get_editor_property('pieces')
        ids=[]
        for i in reversed(range(pieces.get_instance_count())):
            pos=pieces.get_instance_transform(i,world_space=True).translation
            u,w,z=local(pos.x/100,pos.y/100,pos.z/100)
            if not (-.1<u<33.1 and -.1<w<20.1):continue
            if label.startswith('Porto sand '):
                match=abs(u-16.5)<.01 and abs(w-10)<.01 and abs(z-35.4305)<.01
            elif label.startswith('Porto terracotta '):
                match=abs(u-16.5)<.01 and abs(abs(w-10)-5)<.01 and abs(z-46.281)<.01
            else:
                match=(abs(abs(w-10)-10.02)<.01 and min(abs(z-33.531-3.35*j) for j in range(4))<.01
                       and min(abs(u-33*(j+.5)/9) for j in range(9))<.01)
            if match:ids.append(i)
        if ids:found.append((pieces,ids))
    total=sum(len(ids) for _,ids in found)
    assert total in (0,75),f'T1 unexpected shell count {total}'
    for pieces,ids in found:
        for i in ids:assert pieces.remove_instance(i)
    ue.log(f'T1 removed {total} shell instances')
    return total

def spawn(kind,title,x,y,z):
    point=ue.Vector(*(v*100 for v in world(x,y,z+31.681)))
    actor=actors.spawn_actor_from_class(kind,point,ue.Rotator(yaw=YAW,pitch=0,roll=0))
    actor.set_actor_label('T1 '+title)
    actor.set_editor_property('tags',['PryorsGenerated','FozWorld',TAG])
    return actor

def place():
    assert ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world().get_path_name().startswith(LEVEL+'.')
    mesh=ue.EditorAssetLibrary.load_asset(ASSET)
    assert mesh and mesh.get_num_triangles(0)>100000
    old=[a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    remove_shell()
    if old:assert actors.destroy_actors(old)
    hotel=spawn(ue.StaticMeshActor,'Hotel',0,0,0)
    comp=hotel.static_mesh_component
    comp.set_static_mesh(mesh)
    block(hotel,comp)
    for x,y,z in [(28.5,4,-.7),(28.5,10,.5)]+[(x,y,level*3.35+2.65) for level in range(4) for x in (4.4,13.2,21,28.5) for y in (4,10,16.9)]:
        lamp=spawn(ue.PointLight,'Downlight',x,y,z)
        c=lamp.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        c.set_intensity(1450)
        c.set_light_color(ue.LinearColor(1,.81,.62,1))
        c.set_editor_property('attenuation_radius',510.)
        c.set_editor_property('max_draw_distance',2600.)
    ue.log('T1 installed hotel with entry at Z 2803')
    return hotel



if __name__=='__main__':
    assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level(LEVEL)
    hotel=place()
    assert hotel.static_mesh_component.is_query_collision_enabled()
    assert len([a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)])==51
    ue.log('T1 placement PASS in memory only')
