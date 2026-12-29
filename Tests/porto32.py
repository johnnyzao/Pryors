"""Stage the cart in its own level, then validate the saved world."""
from pathlib import Path
import sys
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "Tools"))
import porto32 as cart

SOURCE = "/Game/Pryors/Maps/PortoGaia"
TEST = "/Game/Pryors/Maps/Porto32/PortoGaia"
editor = ue.EditorLoadingAndSavingUtils
cart.import_models()
world = editor.load_map(SOURCE)
assert world and editor.save_map(world, TEST)
world = editor.load_map(TEST)
assert world and world.get_path_name().startswith(TEST + ".")


def neighbors():
    return {a.get_name() for a in cart.ACTORS.get_all_level_actors() if not a.actor_has_tag(cart.TAG)}


before = neighbors()
assert cart.place() == cart.place() == 1
assert neighbors() == before
cart.verify(world)
assert editor.save_map(world, TEST)
cart.verify(editor.load_map(TEST))
ue.log("PORTO32_NATIVE_PASS")
