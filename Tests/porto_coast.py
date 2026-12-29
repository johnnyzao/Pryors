"""Verify the coastal rebuild against the source terrain and street mesh."""
import json
from pathlib import Path
import sys

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'Tools'))
from porto_coast import shape, ledges

folder = root/'Assets/Maps/PortoGaia/River'
terrain = json.loads((folder/'terrain.json').read_text())
layout = json.loads((folder/'layout.json').read_text(encoding='utf8'))
layers = (folder/'surfaces.bin').read_bytes()
cover = (folder/'cover.bin').read_bytes()
original = np.array(terrain['positions']).reshape(-1,3)[:,[0,2,1]]
faces = np.array(terrain['indices']).reshape(-1,3)
vertices = original.tolist()
slots, rocks, shrubs = shape(vertices, terrain['indices'], layers, cover, layout['coast'][0])
modified = np.asarray(vertices)
changed = np.any(original != modified,axis=1)
assert not changed[faces[np.frombuffer(layers,'u1')!=0]].any()
assert not changed[(original[:,0]<0)|(original[:,1]>-215)].any()
assert np.all(modified[original[:,2]<-1,2]<0)
assert np.isfinite(modified).all()
assert slots.count(2)>3000 and 20<len(shrubs)<500
triangles = modified[faces]
normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
slope = np.degrees(np.arctan2(np.linalg.norm(normals[:,:2],axis=1),abs(normals[:,2])))
x,y,z = triangles.mean(1).T
s = 700*np.arctan2(-y,x)
for centre in (470,657):
    ramp = changed[faces].any(axis=1)&(abs(s-centre)<4)
    assert z[ramp].min()<0 and z[ramp].max()>35 and slope[ramp].max()<44
    print('Access',centre,'maximum slope',round(slope[ramp].max(),2))
templates = json.loads((folder/'ledges.json').read_text())
stone = np.array(list(ledges(rocks,templates))).reshape(-1,3,3)
assert len(stone)<18000 and np.isfinite(stone).all()
print('Coast',slots.count(2),'sand faces',len(stone),'granite faces',len(shrubs),'shrubs')
