"""Run from the root. Keep both costly steps in the shared queue, serially."""
import subprocess
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
root = here.parents[4]
gate = [sys.executable, "output/armas-finas/gate.py", "--"]
for command in (["blender", "--background", "--factory-startup", "--threads", "2",
                 "--python-exit-code", "1", "--python", str(here/"mesh.py")],
                [sys.executable, "-B", str(here/"seams.py")]):
    subprocess.run(gate+command, cwd=root, check=True)
