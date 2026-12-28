"""Check paint alignment against both the Porto deck and gameplay stations."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

river = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/River'
entries = json.loads((river / 'arrivals.json').read_text())
bridges = json.loads((river / 'layout.json').read_text())['access']
gates = [entry for entry in entries if entry.get('gate')]
assert gates == entries[:6] and len(bridges) == 6
mask = np.array(Image.open(river / 'T_ExitPaint.png'))[:, :, 3] > 127
assert mask.shape == (1024, 1024)
assert not (mask[[0, -1]].any() or mask[:, [0, -1]].any())


def bands(offset):
    column = round((.5 + offset / 18) * 1024)
    painted = mask[:, column-5:column+5].mean(axis=1) > .5
    runs = np.flatnonzero(np.diff(painted, prepend=False, append=False)).reshape(-1, 2)
    centres = [np.mean(pair) * 13 / 1024 for pair in runs if pair[1]-pair[0] > 40]
    assert len(centres) == 3, (offset, centres)
    return np.array(centres)


tips = bands(0)
for edge in (-8, 8):
    assert np.allclose(bands(edge) - tips, .49 * abs(edge), atol=.1)
for entry in gates:
    x, y, z, yaw = entry['gate']
    angle = math.radians(yaw)
    inward = np.array([math.cos(angle), math.sin(angle)])
    point = np.array([x, y])
    matching = [b for b in bridges if math.dist(b['p'][-1], point - 25*inward) < .001]
    assert len(matching) == 1
    bridge = matching[0]
    assert bridge['z'] == z and math.isclose(bridge['w'] * .4, entry['halfWidth'])
    assert entry['halfWidth'] > 9
    for slot in entry['slots']:
        assert (slot[:2] - point) @ inward > 13
print('PASS: 18 outbound chevrons, six departure lines, all arrival slots clear')
