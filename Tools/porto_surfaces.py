from pathlib import Path
import json
import numpy as np
from scipy.spatial import cKDTree

folder=Path(__file__).resolve().parents[1]/'Assets/Maps/PortoGaia/River'
layout=json.loads((folder/'layout.json').read_text(encoding='utf8'))
terrain=json.loads((folder/'terrain.json').read_text())
vertices=np.array(terrain['positions']).reshape(-1,3)
faces=np.array(terrain['indices']).reshape(-1,3)
centres=vertices[faces].mean(axis=1)
surface=np.zeros(len(faces),dtype=np.uint8)
for road in layout['roads']:
    if road['kind'] in ('lower','upper'): continue
    line=np.array(road['profile'])
    width=road['w']/2
    lo,hi=line.min(axis=0)-width,line.max(axis=0)+width
    ids=np.flatnonzero(((centres>=lo)&(centres<=hi)).all(axis=1))
    distance=cKDTree(line).query(centres[ids])[0]
    surface[ids[distance<width]]=np.maximum(surface[ids[distance<width]],1)
    if road['kind']!='stairs':surface[ids[distance<width*.76]]=2
(folder/'surfaces.bin').write_bytes(surface.tobytes())
print(np.bincount(surface))
