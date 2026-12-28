from pathlib import Path
import json, math
root=Path(__file__).resolve().parents[1]
folder=root/'Assets/Maps/PortoGaia/River'
entries=json.loads((folder/'arrivals.json').read_text())
def row(p):
    return '{'+','.join(f'{v:.7f}' for v in p)+'}'
lines=['// Generated from the approved river layout by Tools/porto_gates.py.','inline constexpr FStation Slots[][3]={']
for e in entries: lines.append('    {'+','.join(map(row,e['slots']))+'},')
lines+=['};','inline constexpr FStation Gates[]={']
for e in entries[:6]:lines.append('    '+row(e['gate'])+',')
lines+=['};']
(root/'Source/Pryors/Gameplay/PryorsRiverData.inl').write_text('\n'.join(lines)+'\n',encoding='utf8')
