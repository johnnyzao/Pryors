"""Places of the goods on T_ContainerGoodsLight, for roomlight.py. The three levels share them."""
SIZE = 256
SPOTS = {'rack': ((4, 4, 132, 100), (0, 385, 115), (2, 262, 16)), 'stack': ((4, 112, 180, 64), (0, 35, 430), (2, 164, 16)), 'stacktop': ((4, 184, 180, 50), (0, 35, 430), (1, -140, -240)),
         'end': ((192, 4, 16, 16), None, None), 'back': ((192, 28, 16, 16), None, None), 'top': ((192, 52, 16, 16), None, None), 'dim': ((192, 76, 16, 16), None, None)}
PLAIN = {'end': .26, 'back': .16, 'top': .34, 'dim': .06}


def choose(n, c, uv):
    a = max(range(3), key=lambda i: abs(n[i])); rack = c[1] > 0
    if a == 2: return 'dim' if n[2] < 0 else ('top' if c[2] > 200 else 'back') if rack else 'stacktop'
    if a == 1: return ('rack' if n[1] < 0 else 'dim') if rack else ('stack' if n[1] > 0 else 'dim')
    return 'back' if rack and 125 < c[0] < 368 else 'end'       # between two goods little light arrives
