"""Checks the basement on foot without opening the game: every object can be reached and the way is open.

Reads the boxes and the places from Source/Pryors/UI/PryorsCave.cpp. Run: python Tests/cave_page.py
"""
from collections import deque
from pathlib import Path
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]
CODE = (ROOT / 'Source/Pryors/UI/PryorsCave.cpp').read_text(encoding='utf-8')
HEAD = (ROOT / 'Source/Pryors/UI/PryorsCave.h').read_text(encoding='utf-8')
SCENE = (ROOT / 'Source/Pryors/UI/PryorsMenuScene.cpp').read_text(encoding='utf-8')
RADIUS, STEP = 40, 10

names = [n.strip() for n in re.search(r'enum ESpot : int32 \{(.+?), Spots', HEAD).group(1).split(',')]
known = {}
for line in re.findall(r'constexpr double ([^;]+);', CODE):
    for name, value in re.findall(r'(\w+)=(-?[\d.]+)', line):
        known[name] = float(value)
places = [tuple(map(float, p)) for p in re.findall(r'\{(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)\}',
          re.search(r'Places\[APryorsCave::Spots\]=\{(.+?)\};', CODE, re.S).group(1))]
start = tuple(map(float, re.search(r'const FVector Start\(([^)]+)\)', CODE).group(1).split(',')))
assert len(names) == len(places), (names, places)


def value(text):
    return float(eval(text, {'__builtins__': {}}, known))


body = re.search(r'void APryorsCave::Solids\(\)\n\{(.+?)\n\}', CODE, re.S).group(1)
boxes = []
for low, high in re.findall(r'Block\(FVector\(([^)]+)\),FVector\(([^)]+)\)', body):
    if '-26,-26' in low:
        continue
    for y in ((-300, 84, 380) if 'Y-19' in low else (0,)):
        known['Y'] = y
        a, b = [value(v) for v in low.split(',')], [value(v) for v in high.split(',')]
        assert all(p < q for p, q in zip(a, b)), (low, high)
        if b[2] > 0 and a[2] < 184:
            boxes.append((a, b))
seats = [tuple(map(float, s)) for s in re.findall(r'FVector\((\d+),(\d+),0\)',
         re.search(r'bool APryorsMenuScene::Chair.+?\n\}', SCENE, re.S).group(0))]
assert len(seats) == 3, seats

for seat in seats:
    solid = boxes + [((seat[0] - 26, seat[1] - 26, 0), (seat[0] + 26, seat[1] + 26, 60))]

    def free(x, y):
        return all(math.hypot(max(a[0] - x, 0, x - b[0]), max(a[1] - y, 0, y - b[1])) > RADIUS for a, b in solid)

    assert free(*start[:2]), f'the player starts inside something with the seat at {seat}'
    seen, line = {start[:2]}, deque([start[:2]])
    while line:
        x, y = line.popleft()
        for dx, dy in ((STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP)):
            to = (x + dx, y + dy)
            if to not in seen and abs(to[0]) < 700 and abs(to[1]) < 700 and free(*to):
                seen.add(to)
                line.append(to)
    # The room is closed.
    assert all(known['Back'] < x < known['Front'] and known['Left'] < y < known['Right'] for x, y in seen), 'a wall is open'
    for name, place in zip(names, places):
        near = min(math.dist(place[:2], p) for p in seen)
        assert near < known['Reach'] - 15, f'{name}: the closest the player gets is {near:.0f} cm'
        if seat == seats[0]:
            print(f'{name}: {near:.0f} cm')
    print(f'seat {seat}: {len(seen) * STEP * STEP / 1e4:.0f} m2 to walk')

# Every camera of the pages stays in front of the walls that the cave adds.
for x, y in ((-485, 20), (261, -170), (240, -7), (278, 33), (205, -397), (260.5, -137.7), (-60, 348), (-250, 163), (-440, 20)):
    assert known['Back'] + 15 < x and known['Left'] + 15 < y < known['Right'], (x, y)

# The approved models: each one was imported, stands in the room and has a box where the feet could walk into it.
MODELS = json.loads((ROOT / 'Assets/Environments/Cave/models/models.json').read_text(encoding='utf-8'))
used = {'CaveRoom', 'CavePendant'} | set(re.findall(r'Model\(TEXT\("(Cave\w+)"\)', CODE))
solid = [b for b in boxes]
for name, x, y, z, yaw in re.findall(r'\{TEXT\("(Cave\w+)"\),([^,}]+),([^,}]+),([^,}]+),([^,}]+)', CODE):
    used.add(name)
    x, y, z, yaw = float(x), float(y), float(z), math.radians(float(yaw))
    low, high = MODELS['SM_' + name]['low'], MODELS['SM_' + name]['high']
    spots = [(x + a * math.cos(yaw) - b * math.sin(yaw), y + a * math.sin(yaw) + b * math.cos(yaw))
             for a in [low[0] + (high[0] - low[0]) * (i + .5) / 12 for i in range(12)]
             for b in [low[1] + (high[1] - low[1]) * (i + .5) / 12 for i in range(12)]]
    assert all(known['Back'] - 9 < a < known['Front'] + 1 and known['Left'] - 5 < b < known['Right'] + 3 for a, b in spots), f'{name} leaves the room'
    if z < 30 and high[2] > 31:
        out = sum(not any(l[0] <= a <= h[0] and l[1] <= b <= h[1] for l, h in solid) for a, b in spots) / len(spots)
        assert out < .1, f'{name}: {out:.0%} of it has no box'
assert used == {n[3:] for n in MODELS}, used ^ {n[3:] for n in MODELS}
for name in MODELS:
    assert (ROOT / f'Content/Pryors/Environments/Cave/{name}.uasset').is_file(), f'{name} was not imported'
assert '/Game/Pryors/Environments/Cave"' in (ROOT / 'Config/DefaultGame.ini').read_text(encoding='utf-8'), 'the package would leave the room out'

# The lamp of each page stands where the light of the page comes from, fits the room and stays out of every picture of the pages.
block = re.search(r'PageLamps\[\]=\{(.+?)\}\};', CODE, re.S).group(1)
number = r'(-?[\d.]+)'
triple = r'\{' + ','.join([number] * 3) + r'\}'
lamps = [(tuple(map(float, m[:3])), tuple(map(float, m[3:]))) for m in re.findall(triple + ',' + triple, block)]
assert len(lamps) == 5, lamps
FILES = SCENE + (ROOT / 'Source/Pryors/UI/PryorsMenuSceneShelf.cpp').read_text(encoding='utf-8')
for text in ('{-138,436,194},{-60,410,78}', '{-100,213,255},{-244,438,117}', '{262,-236,263},{400.5,-121,163}', '{175,-462,250},{405,-400,152.5}',
             'StoreAt({-115,62,156}),StoreAt({-21,2,13})'):
    assert text in FILES.replace('{{', '{'), f'the light of a page moved: {text}'
bulbs, aims = [a for a, _ in lamps] + [(120, -265, 312)], [b for _, b in lamps] + [(185, -505, 100)]
assert all(known['Back'] < x < known['Front'] and known['Left'] < y < known['Right'] and 186 < z < known['High'] for x, y, z in bulbs), bulbs
pages = {'map': ((261, -170, 196), (346.2, -180, 78), 50), 'phone': ((240, -7, 142), (343, -5, 80), 45), 'pad': ((278, 33, 150), (338.5, 33.5, 79), 45),
         'guild': ((205, -397, 156), (404, -398.8, 151.2), 43), 'store': ((215, 253, 199), (215, 410, 102), 41.5), 'file': ((-60, 348, 157), (-59.7, 412.2, 78.5), 39.5),
         'shelf': ((-250, 163, 225), (-250, 442, 131.2), 40), 'panel': ((260.5, -137.7, 167.2), (400.5, -121, 163), 40)}
for page, (eye, aim, angle) in pages.items():
    way = [b - a for a, b in zip(eye, aim)]
    long = math.hypot(*way)
    way = [v / long for v in way]
    side = [-way[1] / math.hypot(*way[:2]), way[0] / math.hypot(*way[:2]), 0]
    up = [way[1] * side[2] - way[2] * side[1], way[2] * side[0] - way[0] * side[2], way[0] * side[1] - way[1] * side[0]]
    wide = math.tan(math.radians(angle / 2))
    for i, bulb in enumerate(bulbs):
        # The whole model, below the ceiling. The first lamp is the arm on the right wall.
        # The arm in its three parts: shade, plate on the wall and thin cord.
        spot, arm = MODELS['SM_CaveSpot'], MODELS['SM_CaveWallLamp']
        parts = [(spot['low'], spot['high'])] if i else [((5, arm['low'][1], -13), arm['high']), ((-1.3, -5, 0), (5, 5, 24)), ((-1.3, -1, arm['low'][2]), (2, 1, 0))]
        turn = math.atan2(aims[i][1] - bulb[1], aims[i][0] - bulb[0]) if i else -math.pi / 2
        base = bulb if i else (bulb[0], known['Right'], bulb[2])
        for q, (low, high) in ((q, part) for part in parts for q in range(9 * 9 * 9)):
            x, y, z = (a + (b - a) * n / 8 for a, b, n in zip(low, high, (q % 9, q // 9 % 9, q // 81)))
            point = (base[0] + x * math.cos(turn) - y * math.sin(turn), base[1] + x * math.sin(turn) + y * math.cos(turn), min(base[2] + z, known['High']))
            to = [b - a for a, b in zip(eye, point)]
            deep, across, over = (sum(p * v for p, v in zip(axis, to)) for axis in (way, side, up))
            assert deep < 5 or abs(across) > deep * wide or abs(over) > deep * wide * 9 / 16, f'{page}: the lamp at {bulb} is in its picture'
print('CAVE OK')
