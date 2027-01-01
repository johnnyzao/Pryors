"""Run both saved-package checks in a fresh editor under Tools/RunTest.py."""
from pathlib import Path
import runpy
import unreal as ue

root = Path(__file__).resolve().parents[1]
args = ue.SystemLibrary.get_command_line()
assert '-CheckInventoryIcons' in args and '-CheckPortoKeys' in args
icons = args.split('-OnlyIcons=')[1].split()[0].strip('"').split(',')
assert icons == [str(i) for i in range(188, 248)]
runpy.run_path(str(root / 'Assets/Interface/Inventory/V3/import_icons.py'))
runpy.run_path(str(root / 'Assets/Equipment/PortoKeys/import_keys.py'))
