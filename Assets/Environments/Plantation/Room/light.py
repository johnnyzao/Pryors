"""Light of the fixed lamps of the plantation room, with its bounces, into T_PlantationRoomLight.png (sRGB, 512).
blender -b --factory-startup --python-exit-code 1 -P light.py    then    python light.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = next(p for p in HERE.parents if (p/'AGENTS.md').exists() and (p/'Assets').exists())
sys.path[:0] = [str(HERE), str(ROOT/'.agents/skills/pryors-3d-assets/scripts')]
from roomlight import bake, box, join, mat  # noqa: E402
from lightmap import CARDS, SIZE, SPOTS  # noqa: E402
AMBER = (1, .80, .56); MIDDLE = .40
try: import bpy
except ImportError: join(HERE/'T_PlantationRoomLight.png', SIZE, SPOTS, [(HERE/'maps/light.npz', MIDDLE)], {'full': 1, 'dim': .08}, AMBER)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); wall, tile, con, wood, lit, white = mat('wall', (.44, .36, .25)), mat('tile', (.14, .05, .028)), mat('con', (.12, .10, .075)), mat('dark', (.05, .06, .06)), mat('lit', AMBER, 22), mat('white', (1, .90, .76), 9)
    for lo, hi, m in (((-930, -630, -30), (930, 630, 0), tile), ((-930, -630, 350), (930, 630, 380), con), ((900, -630, 0), (930, 630, 350), wall), ((-930, -630, 0), (930, -600, 350), wall), ((-930, 600, 0), (930, 630, 350), wall), ((-930, -600, 0), (-900, -235, 350), wall), ((-930, 235, 0), (-900, 600, 350), wall), ((-930, -235, 262), (-900, 235, 350), wall),
                      ((-1200, -235, 0), (-906, -60, 262), wood), ((-1200, 60, 0), (-906, 235, 262), wood), ((-1200, -60, 0), (-1190, 60, 262), wall), ((-1195, -60, 250), (-920, 60, 262), wall)): box(lo, hi, m)
    for x in (-560, 560):
        box((x - 26, -600, 314), (x + 26, 600, 350), con)
        for s in (-1, 1): box((x - 27, min(s*546, s*600), 0), (x + 27, max(s*546, s*600), 314), wall)
    for x in (-740, -150, 440):
        for y in (-330, 330): box((x - 12, y - 12, 333), (x + 12, y + 12, 342), lit)
    for y in (205, -205): box((797, y - 55, 335.5), (813, y + 55, 336), white)
    box((-85, -560, 188), (85, -556, 190), white); box((-1080, -30, 249), (-1000, 30, 250), white)                  # over the tool bench, and the cabin of the lift
    for lo, hi in (((-100, -590, 86), (100, -510, 92)), ((840, -265, 0), (890, -145, 180)), ((-890, 270, 0), (-866, 350, 120))): box(lo, hi, wood)
    for s in (-1, 1): box((-900, s*470 - 9, 289), (900, s*470 + 9, 307), wood)
    bake(HERE/'maps/light.npz', SPOTS, CARDS, 96)
