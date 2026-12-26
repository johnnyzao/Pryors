"""The workshop pieces of the garage into /Game/Pryors/Environments/Neighbourhood, beside the tarp and the car lift. Run through
the test queue with -ExecutePythonScript and -RenderOffscreen. Safe to repeat. Each piece ends with PROP_IMPORT PASS and the run
with PROP_IMPORT DONE 8. The car lift and the tarp are already imported and are left alone.
"""
from pathlib import Path
import os
import runpy

HERE = Path(__file__).resolve().parent
PIECES = ('Workbench', 'ToolChest', 'TyreRack', 'Compressor', 'Hoist', 'Drums', 'Welder', 'PaintShelf')
os.environ['PRYORS_PROP'] = ';'.join(str(HERE / name) for name in PIECES)
runpy.run_path(str(HERE.parents[2] / '.agents/skills/pryors-decor/scripts/import_prop.py'), run_name='__main__')
