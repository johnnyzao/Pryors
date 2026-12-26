"""Where each face of the plantation room finds its light in T_PlantationRoomLight, 512 x 512. Unreal axes, centimetres from the middle of the floor.
Position and direction decide, so the three levels share the picture."""
SIZE = 512; X, Y, Z = (0, -900, 900), (1, -600, 600), (2, 350, 0)
SPOTS = {'ceil': ((3, 3, 246, 166), X, Y), 'floor': ((257, 3, 246, 166), X, Y), 'south': ((3, 177, 246, 50), X, Z), 'north': ((257, 177, 246, 50), X, Z), 'far': ((3, 235, 166, 50), Y, Z), 'lift': ((177, 235, 166, 50), Y, Z),
         'full': ((360, 235, 16, 16), None, None), 'dim': ((384, 235, 16, 16), None, None)}
CARDS = {'ceil': (348.8, -1), 'floor': (1.2, 1), 'south': (598.8, -1), 'north': (-598.8, 1), 'far': (898.8, -1), 'lift': (-898.8, 1)}
for i, x in enumerate((-560, 560)):                                    # beams under the ceiling, then the four columns
    SPOTS[f'ceil_u{i}'] = ((3 + 174*i, 293, 166, 10), Y, (0, x - 26, x + 26)); CARDS[f'ceil_u{i}'] = (312.8, -1)
    for j, s in enumerate((-1, 1)):
        SPOTS[f'ceil_s{i}{j}'] = ((3 + 174*i, 311 + 18*j, 166, 10), Y, (2, 350, 314)); CARDS[f'ceil_s{i}{j}'] = (x + s*27.2, s); k = 3 + 72*(2*i + j)
        SPOTS[f'c{i}{j}f'] = ((k, 347, 16, 50), (0, x - 27, x + 27), Z); CARDS[f'c{i}{j}f'] = (s*544.8, -s); back = (1, 546, 600) if s > 0 else (1, -600, -546)
        for n, t in (('a', -1), ('b', 1)): SPOTS[f'c{i}{j}{n}'] = ((k + 24*(1 + (t > 0)), 347, 16, 50), back, Z); CARDS[f'c{i}{j}{n}'] = (x + t*28.2, t)


def chooser(regions, size):
    def choose(n, c, uv):
        for r in ('lamp', 'strip'):
            x, y, w, h = [v/size for v in regions[r]]
            if x < uv[0] < x + w and y < uv[1] < y + h: return 'full'
        a = max(range(3), key=lambda i: abs(n[i])); i = int(c[0] > 0); j = int(c[1] > 0); near = abs(abs(c[0]) - 560)
        if near < 34 and abs(c[1]) > 541 and a < 2 and abs(c[1]) < 599: return f'c{i}{j}' + ('f' if a == 1 else 'ab'[int(c[0] > (560 if i else -560))])
        if near < 27 and c[2] > 312: return f'ceil_u{i}' if a == 2 else f'ceil_s{i}{int(c[0] > (560 if i else -560))}'
        if a == 2: return 'ceil' if n[2] < 0 or c[2] > 200 else 'floor'
        if abs(c[1]) > 440: return 'south' if j else 'north'
        if abs(c[0]) > 880: return 'far' if i else 'lift'
        return 'ceil' if c[2] > 200 else 'floor'
    return choose
