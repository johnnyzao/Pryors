"""Build the standalone admin level and import the shop photographs."""
import sys
from pathlib import Path
import unreal as ue
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from foz_world import illuminate

levels=ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
path="/Game/Pryors/Maps/TestZone"
def spawn(cls,label,x=0,y=0,z=0,pitch=0,yaw=0):
    actor=actors.spawn_actor_from_class(cls,ue.Vector(x*100,y*100,z*100),ue.Rotator(pitch=pitch,yaw=yaw,roll=0))
    actor.set_actor_label(label)
    return actor

if not ue.EditorAssetLibrary.does_asset_exist(path):
    assert levels.new_level(path)
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode",ue.PryorsGameMode.static_class())
    spawn(ue.PlayerStart,"Entrada",-51.2,360,1).set_editor_property("player_start_tag","Nascente")
    illuminate(spawn)
    assert levels.save_current_level()
