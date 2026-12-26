"""Shared turn for the graphics card. python .agents/skills/pryors-weapons/scripts/gpu.py -- blender -b ...
Two renders or bakes at once on the whole computer; the others wait. The turn is a locked file, so it is free again
even if the program is killed. Use it for every bake, beauty, views and check_backs. Unreal has its own queue (RunTest.py)."""
import msvcrt, subprocess, sys, tempfile, time
from pathlib import Path
SLOTS = 2
folder = Path(tempfile.gettempdir()) / 'Pryors-GpuQueue'
folder.mkdir(exist_ok=True)
command = sys.argv[sys.argv.index('--') + 1:]
assert command, __doc__
start = time.time()
while True:
    for i in range(SLOTS):
        f = open(folder / f'slot{i}', 'a+')
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            f.close(); continue
        print(f'GPU turn {i + 1} of {SLOTS} after {time.time() - start:.0f} s', flush=True)
        sys.exit(subprocess.run(command).returncode)
    time.sleep(2)
