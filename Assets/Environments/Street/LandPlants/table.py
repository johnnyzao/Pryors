"""Writes Source/Pryors/Visuals/PryorsNeighbourhoodField.inl from placement.json. Decimetres, degrees and hundredths; the height comes from the land of the game."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
data = json.loads((HERE/'placement.json').read_text())
out = ['// Written by Assets/Environments/Street/LandPlants/table.py from the approved layout of the open land. Do not edit.',
       '// Metres of the street x 10, turn in degrees, size x 100 and slope of the ground x 100.']
def table(name, sets):
    out.append(f'constexpr FSown {name}[]={{')
    line = ''
    for mesh, rows in sets:
        for x, y, z, yaw, size, tone, sx, sy in rows:
            line += '{%d,%d,%d,%d,%d,%d,%d},' % (KINDS.index(mesh), round(x*10), round(y*10), round(math.degrees(yaw)) % 360, round(size*100), round(sx*100), round(sy*100))
            if len(line) > 170: out.append('    '+line); line = ''
    out.append('    '+line.rstrip(',')+'};')
KINDS = ['SM_LandPine', 'SM_LandCork', 'SM_LandRound', 'SM_LandHeath', 'SM_LandBroom', 'SM_LotShrub', 'SM_LandRush']
table('Sown', data['plants'].items()); table('Thickets', data['tallThickets'].items())
(HERE.parents[3]/'Source/Pryors/Visuals/PryorsNeighbourhoodField.inl').write_text('\n'.join(out)+'\n', encoding='utf-8', newline='\n')
