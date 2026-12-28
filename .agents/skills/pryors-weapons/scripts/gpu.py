"""Shared turn for the graphics card. python .agents/skills/pryors-weapons/scripts/gpu.py -- blender -b ...
One render or bake at a time on the whole computer; the others wait. When output/weapon-base/TURN names a weapon,
only that one may work: the player asked for one weapon at a time. The turn is a locked file, so it is free again
even if the program is killed. Use it for every bake, beauty, views and check_backs. Unreal has its own queue (RunTest.py)."""
import msvcrt, os, re, subprocess, sys, tempfile, time
from pathlib import Path
SLOTS = 1
folder = Path(tempfile.gettempdir()) / 'Pryors-GpuQueue'
folder.mkdir(exist_ok=True)
command = sys.argv[sys.argv.index('--') + 1:]
assert command, __doc__
turn = Path(__file__).resolve().parents[4] / 'output/weapon-base/TURN'
weapon = re.search(r'weapon-base[/\\](\w+)', ' '.join(command) + ' ' + os.getcwd())
if turn.exists() and weapon and weapon[1] != turn.read_text().strip():
    sys.exit(f'NOT YOUR TURN: only {turn.read_text().strip()} works now. Stop here and wait for the message of the main session.')
start = time.time()
while True:
    for i in range(SLOTS):
        f = open(folder / f'slot{i}', 'a+')
        try:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            f.close(); continue
        print(f'GPU turn {i + 1} of {SLOTS} after {time.time() - start:.0f} s', flush=True)
        # Below normal priority: the player and the game come first.
        sys.exit(subprocess.run(command, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS).returncode)
    time.sleep(2)
