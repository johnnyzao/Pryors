"""The flat map of the lobby puts every destination where the paper map of the basement has it."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: (ROOT / name).read_text(encoding='utf-8-sig')
menu, flat, world = read('Tools/Menu/build_menu_basement.py'), read('Source/Pryors/UI/PryorsFlatMap.h'), read('Source/Pryors/UI/PryorsWorldMap.h')

left, right, top, foot = map(float, re.search(r'T_MapPaper shows (\S+) to (\S+) by (\S+) to (\S+) of the world', menu).groups())
wanted = {n: ((float(a) - left) / (right - left), (float(b) - top) / (foot - top))
          for n, a, b in re.findall(r"\('(\w+)', (\.\d+), (\.\d+)\)", menu.split('def world_map')[1].split('sharp = False')[0])}
order = re.search(r'enum EPlace : int32 \{ ([^}]+), PlaceCount \}', world)[1].split(', ')
marks = [tuple(map(float, m)) for m in re.findall(r'\{(\.\d+)f,(\.\d+)f\}', flat.split('Marks[')[1].split(';')[0])]
high, wide = re.search(r'width \* (\d+) / (\d+)', menu).groups()
size = re.search(r'SheetWide=(\d+),SheetHigh=(\d+)', flat).groups()

assert size == (wide, high), (size, wide, high)
assert set(order) == set(wanted) and len(marks) == len(order), (order, wanted, marks)
for name, mark in zip(order, marks):
    assert all(abs(a - b) < 1e-4 for a, b in zip(mark, wanted[name])), (name, mark, wanted[name])
print('PASS', len(marks), 'destinations')
