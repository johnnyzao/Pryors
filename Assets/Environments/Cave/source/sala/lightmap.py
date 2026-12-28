"""Where each face of the cave finds its light in T_CaveRoomLight, 512 x 512. Unreal axes, centimetres, origin of MenuBasement.
Position and direction decide, so the three levels share the picture."""
SIZE = 512; X, Y, Z = (0, -575, 410), (1, -535, 450), (2, 330, 0); COLS = (-300, 84, 380)
SPOTS = {'ceil': ((3, 3, 190, 190), X, Y), 'floor': ((201, 3, 190, 190), X, Y), 'front': ((3, 201, 190, 64), Y, Z), 'right': ((201, 201, 190, 64), X, Z), 'left': ((3, 273, 190, 64), X, Z), 'back': ((201, 273, 190, 64), Y, Z),
         'stair_a': ((399, 3, 60, 90), (1, 450, 740), (2, 430, 0)), 'stair_b': ((399, 101, 60, 90), (1, 450, 740), (2, 430, 0)), 'stair_end': ((399, 199, 30, 90), (0, -549, -425), (2, 430, 0)),
         'full': ((440, 201, 16, 16), None, None), 'dim': ((440, 225, 16, 16), None, None)}
SPOTS['step'] = (SPOTS['stair_a'][0], (1, 450, 740), (2, 395, -35))                                    # steps take the light of the wall a little above them
CARDS = {'ceil': (328.8, -1), 'floor': (1.2, 1), 'front': (408.8, -1), 'right': (448.8, -1), 'left': (-533.8, 1), 'back': (-573.8, 1), 'stair_a': (-547.8, 1), 'stair_b': (-426.2, -1), 'stair_end': (718.8, -1)}
for i, y in enumerate(COLS):
    k = 3 + 66*i; SPOTS[f'c{i}f'] = ((k, 345, 14, 64), (1, y - 19, y + 19), Z); CARDS[f'c{i}f'] = (385.8, -1)
    for n, t in (('a', -1), ('b', 1)): SPOTS[f'c{i}{n}'] = ((k + 22*(1 + (t > 0)), 345, 14, 64), (0, 387, 410), Z); CARDS[f'c{i}{n}'] = (y + t*20.2, t)
BEAMS = (-270, 215)
for i, x in enumerate(BEAMS):
    SPOTS[f'ceil_u{i}'] = ((201, 345 + 18*i, 190, 10), Y, (0, x - 10, x + 10)); CARDS[f'ceil_u{i}'] = (304.8, -1)
    for j, s in enumerate((-1, 1)): SPOTS[f'ceil_s{i}{j}'] = ((201, 381 + 18*(2*i + j), 190, 10), Y, (2, 330, 306)); CARDS[f'ceil_s{i}{j}'] = (x + s*11.2, s)


def chooser(regions, size):
    lx, ly, lw, lh = [v/size for v in regions['lamp']]; bx, by, bw, bh = [v/size for v in regions['black']]

    def choose(n, c, uv):
        if lx < uv[0] < lx + lw and ly < uv[1] < ly + lh: return 'full'
        if bx < uv[0] < bx + bw and by < uv[1] < by + bh: return 'dim'
        a = max(range(3), key=lambda i: abs(n[i]))
        if c[1] > 451: return 'stair_end' if c[1] > 715 and a == 1 else 'step' if a != 0 else 'stair_a' if n[0] > 0 else 'stair_b'
        for i, y in enumerate(COLS):
            if c[0] > 384.5 and abs(c[1] - y) < 21.5 and c[2] < 256: return f'c{i}f' if a == 0 else f'c{i}{"ab"[int(c[1] > y)]}'
        for i, x in enumerate(BEAMS):
            if abs(c[0] - x) < 11 and c[2] > 304: return f'ceil_u{i}' if a == 2 else f'ceil_s{i}{int(n[0] > 0)}'
        if a == 2 and abs(c[2] - 330) < 24 and max(abs(c[0] + 82), abs(c[1] + 42)) < 440: return 'ceil'
        if a == 2 and c[2] < 3: return 'floor'
        if c[2] > 329: return 'ceil'
        return min((('front', 410 - c[0]), ('back', c[0] + 575), ('right', 450 - c[1]), ('left', c[1] + 535)), key=lambda q: q[1])[0]
    return choose
