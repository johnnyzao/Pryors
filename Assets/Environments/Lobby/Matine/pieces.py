"""Folders and prop.json of every piece, with the solid boxes a player can touch. python pieces.py"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent; box = lambda x, y, z, w, d, h: dict(centre_cm=[round(-y*100, 1), round(-x*100, 1), round((z + h/2)*100, 1)], size_cm=[round(d*100, 1), round(w*100, 1), round(h*100, 1)])
L, D, H, G, F = 13.2, 5.4, 3.25, .19, -2.7
BAR = [box(0, 0, 0, L + 1.6, D + 2.6, G), box(0, D/2 - .1, G, L, .2, H), *[box(s*(L/2 - .1), 0, G, .2, D, H) for s in (-1, 1)], box(1.25, 0, G, .18, D, H), box(-6, F + .1, G, 1.2, .2, H), box(1.25, F + .1, G, 1.7, .2, H), box(6.15, F + .1, G, .9, .2, H),
       box(-2.5, F - .02, G, 6, .62, 1.05), box(3.9, D/2 - 1.9, G, 5, .08, H), box(3.9, -1.75, G, 3.5, .44, 2.5), box(0, 0, H + .12, L + .7, D + .9, .24), box(-3.6, .7, H + .36, 3.9, 3.2, 2.3), *[box(x, F - 2.5, 0, .1, .1, 2.6) for x in (-5.95, .95)]]
P = {'SnackBar': ('Snack-bar', 3600, BAR), 'Popcorn': ('Máquina de pipocas', 420, [box(0, 0, 0, .66, .5, .97)]), 'FilmCan': ('Bobine', 190, []),
     'FilmCanRust': ('Bobine enferrujada', 190, []), 'SpeakerPost': ('Coluna de som', 420, [box(0, 0, 0, .32, .32, .36), box(0, 0, .3, .5, .16, 1.1)]), 'TicketBooth': ('Bilheteira', 760, [box(0, 0, 0, 2.5, 2.3, .14), box(0, .1, .14, 2.2, 2, 2.35), box(0, -1.02, 1.09, 1.6, .34, .06)]),
     'MovieScreen': ('Ecrã', 1900, [box(0, 0, 4.1, 31, .3, 13.6), *[box((i - 3)*5, .4, 0, 1.1, 1.6, .5) for i in range(7)], *[box((i - 3)*5, .45, 0, .32, .32, 4.1) for i in range(7)]]),
     'MarqueeSign': ('Letreiro', 340, [box(0, 0, 2.1, 5.4, .35, 2), *[box(s*2.3, 0, 0, .16, .16, 2.1) for s in (-1, 1)]]), 'PlasticChair': ('Cadeira', 260, [box(0, 0, 0, .46, .46, .45), box(0, .22, .45, .44, .06, .42)]),
     'PlasticChairRed': ('Cadeira vermelha', 260, [box(0, 0, 0, .46, .46, .45), box(0, .22, .45, .44, .06, .42)]), 'PlasticTable': ('Mesa', 240, [box(0, 0, 0, .92, .92, .74)])}
for n, (title, budget, solid) in P.items():
    (HERE/n).mkdir(exist_ok=True)
    (HERE/n/'prop.json').write_text(json.dumps(dict(id=n, title=title, family='MatineProps', sheet='..', atlas=[2048, 2048], size_cm=[1, 1, 1], mount='floor' if 'FilmCan' not in n else 'wall', budget=budget, tile='x', content='Matine', moves={},
        meshes={'': dict(parts=['Body'], collision=solid)}, lod_screen=[1, .3, .1]), indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    (HERE/n/'build.py').write_text(f'import sys\nfrom pathlib import Path\nsys.path.append(str(Path(__file__).resolve().parents[1]))\nfrom common import Matine  # noqa: E402\nimport shapes  # noqa: E402\nkit = Matine(__file__)\nkit.done(lambda lod: {{"Body": shapes.{n}(kit, lod)}})\n', encoding='utf-8', newline='\n')
print(' '.join(P))
