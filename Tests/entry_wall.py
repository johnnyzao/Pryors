"""The painted opening: its pieces, its runs of paint and its number.

python Tests/entry_wall.py

The movement is a copy of APryorsIntro::Step. The count never goes back, never passes what has loaded or painted, and ends at 100.
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'Source/Pryors/UI'
code, head, runs, shader = ((p).read_text(encoding='utf-8') for p in (UI / 'PryorsIntro.cpp', UI / 'PryorsIntro.h', UI / 'PryorsIntroPaint.inl', ROOT / 'Tools/Menu/entry_wall.hlsl'))
errors = []


def check(right, what):
    if not right:
        errors.append(what)


number = lambda what, text: float(re.search(what + r' = ([\d.]+)', text)[1])
wide, high = number('ArtWidth', head), number('ArtHeight', head)
rows = [[float(v.rstrip('f')) for v in row.split(', ')] for row in re.findall(r'\{([\d.f, -]+)\}', runs.split('LetterFrom')[0])]
letters = [float(v.rstrip('f')) for v in re.search(r'LetterFrom\[\] = \{([^}]+)\}', runs)[1].split(', ')]
check(len(rows) == 60 == number('Runs', head), f'{len(rows)} runs of paint')
check(all(0 < x < wide and 0 < top and top + long < high and 0 < half < 16 and 0 <= born <= 1 for x, top, long, half, born in rows), 'a run leaves the logo or its texture range')
check(len(letters) == 7 and letters == sorted(letters) and letters[0] == 0 and letters[-1] == 1, 'letters out of order')
for name, size in (('Order', (wide, high)), ('Runs', (wide, high)), ('Number', (1024, 128)), ('Marks', (230, 114))):
    art = (ROOT / f'Assets/Interface/Menu/Entry/T_Entry{name}.png').read_bytes()
    check(tuple(int.from_bytes(art[i:i + 4], 'big') for i in (16, 20)) == size, f'T_Entry{name} has another size')
check(f'float2({wide:g}, {high:g})' in shader, 'the shader has another logo size')
for text in ('FMath::Max(Count, FMath::Min(99, FMath::FloorToInt32(100 * FMath::Min<double>(Done, FMath::Clamp(Top, 0., 1.) + .006) + 1e-3)))',
             'Clock < .35 ? -.02 : Done, Pull = bFull ? 9 : 5.2, Most = (bFull ? 2.1 : 1.05) / PathLong', 'Place = FMath::Min(Place + Speed * Dt, Done + .004)'):
    check(text in code, f'the code changed: {text[:60]}')

clamp = lambda v, a, b: max(a, min(b, v))
step, path = 1 / 240, number('PathLong', code)
loads = {'fast': lambda t: 1 if t >= .6 else t, 'normal': lambda t: 1 if t >= 4.9 else min(.98, t / 5), 'slow': lambda t: 1 if t >= 18 else min(.98, t / 18),
         'stops': lambda t: 1 if t >= 9 else min(.4, t / 5), 'ready': lambda t: 1}
for name, load in loads.items():
    place, speed, top, count, t, done, seen = -.02, 0, 0, 0, 0, 0, None
    while t < 40:
        done = max(done, load(t))
        full = done >= 1
        goal, pull, most = -.02 if t < .35 else done, 9 if full else 5.2, (2.1 if full else 1.05) / path
        speed = clamp(speed + clamp(pull * pull * (goal - place) - 2 * pull * speed, -9, 9 if full else 5) * step, 0, most)
        place = min(place + speed * step, done + .004)
        top, was = max(top, place), count
        if full and 1 - place < .012:
            seen = t
            break
        count = max(count, min(99, math.floor(100 * min(done, clamp(top, 0, 1) + .006) + 1e-3)))
        check(count >= was and count <= 100 * done + .01 and count <= 100 * top + .7, f'{name}: {count} at {t:.2f}')
        t += step
    check(seen is not None and count >= 97, f'{name}: stopped at {count}')
print('ENTRY_WALL', 'OK' if not errors else '; '.join(errors[:6]))
raise SystemExit(bool(errors))
