"""python measure.py: open share of the finished model at eye height, bays, stretch and joints per run, triangles per plot."""
import json, numpy as np
from pathlib import Path
R = json.loads((Path(__file__).parent/'report.json').read_text()); y = np.linspace(-266, 266, 20000)
def opened(deg):
    t = np.tan(np.radians(deg)); z = np.linspace(130, 260, 400); k = np.zeros_like(y, bool); x = lambda c, h, d: (lambda s: abs(s) <= h + d*t)((y - c + 266) % 532 - 266)
    for s in (1, -1):
        for i in range(17): k |= x(s*(236 - (i + .5)*232/17), 1.5, 1.5)
    k |= x(0, 4, 4); solid = k | x(266, 30, 22); pil = x(266, 30, 22); rail = ((z > 134) & (z < 139)).mean(); return (1 - solid.mean()) - (~solid).mean()*rail
print('open straight %.0f%%, 45 degrees %.0f%%' % (100*opened(0), 100*opened(45)))
for plot, runs in dict(resident=(53.05, 21.05, 79.7, 55.7, 55.7), owner=(59.05, 31.05, 95.7, 63.7, 63.7)).items():
    n = [round(r/5.32) for r in runs]; s = [r/k/5.32 for r, k in zip(runs, n)]; bays, pil = sum(n), sum(n) - 5
    print(plot, 'bays', n, 'stretch', ['%+.1f%%' % (100*v - 100) for v in s], 'plate reaches', ['%.1f..%.1f' % (25*v, 31.2*v) for v in s], 'pillar face 30')
    for l in range(3): q = {k.split('_')[2]: v for k, v in R[f'LOD{l}'].items() if k.startswith('SM')}; print('  level', l, bays*(q['Base'] + q['Bars'] + q['Post']) + pil*q['Pillar'] + 4*q['Corner'], 'triangles')
