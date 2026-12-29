"""Run with the Development editor on a reserved copy with the funicular class."""
from pathlib import Path
import sys
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Tools'))
import porto15 as line

trial='/Game/Pryors/Maps/Porto15/PortoGaia'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert hasattr(u,'PryorsFunicular')
assert levels.load_level('/Game/Pryors/Maps/PortoGaia')
line.build()
assert u.EditorLoadingAndSavingUtils.save_map(editor.get_editor_world(),trial)
assert levels.load_level(trial)
world=editor.get_editor_world()
assert '/Porto15/' in world.get_path_name()
line.place()
line.place()
assert u.EditorLoadingAndSavingUtils.save_map(world,trial)
assert levels.load_level(trial)
line.verify(editor.get_editor_world())
