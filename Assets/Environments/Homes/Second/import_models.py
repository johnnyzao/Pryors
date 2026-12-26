"""Run with Unreal -ExecutePythonScript via Tools/RunTest.py."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parent.parent/'import_residence.py'), init_globals={'FOLDER': Path(__file__).resolve().parent})
