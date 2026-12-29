"""Verify the palace envelope, exterior collision and materials before native import."""
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'Assets/Maps/PortoGaia/PalacioBolsa'
layout = json.loads((ART.parent/'River/layout.json').read_bytes())['buildings']
lot = layout[288]
a, b, c, d, _ = lot['p']
assert lot['kind'] == 'scenery' and lot['base'] == 45 and not lot['interior']
width, depth = math.dist(a,b), math.dist(b,c)
assert abs(width-33)<.002 and abs(depth-20)<.002
cx, cy = [(p+q)/2 for p,q in zip(a,c)]
co, si = (a[0]-b[0])/width, (a[1]-b[1])/width
assert math.dist((si,-co),(-.3024,-.9532)) < .0001
with (ART/'PalacioBolsa.glb').open('rb') as f:
    magic, version, size, length, kind = struct.unpack('<4sIII4s',f.read(20))
    assert magic==b'glTF' and version==2 and kind==b'JSON'
    gltf = json.loads(f.read(length))
    assert f.seek(0,2)==size
primitives = gltf['meshes'][0]['primitives']
assert len(primitives)==len(gltf['materials'])==7
materials = json.loads((ART/'unreal.json').read_bytes())
for m in gltf['materials']:
    assert (ROOT/(materials[m['name']].replace('/Game/','Content/')+'.uasset')).exists()
    assert 'normalTexture' in m
    assert {'baseColorTexture','metallicRoughnessTexture'} <= m['pbrMetallicRoughness'].keys()
triangles = 0
limits = []
for p in primitives:
    assert {'POSITION','TEXCOORD_0','TANGENT','NORMAL'} <= p['attributes'].keys()
    triangles += gltf['accessors'][p['indices']]['count']//3
    pos = gltf['accessors'][p['attributes']['POSITION']]
    limits.extend([pos['min'],pos['max']])
    for x,z,front in limits[-2:]:
        assert abs(x)<width/2 and abs(front)<depth/2 and z>=-.0001
boxes = json.loads((ART/'collision.json').read_bytes())
assert len(boxes)==17
for box in boxes:
    x,y,z = box['center']
    w,l,h = box['size']
    assert min(w,l,h)>0 and z-h/2>=-.0001
    assert abs(x)+w/2<width/2 and abs(y)+l/2<depth/2
steps = sorted((b for b in boxes if b['center'][2]<.5),key=lambda b:b['center'][1])
assert len(steps)==5
for i,step in enumerate(steps,1):
    assert abs(step['size'][2]-.162*i)<.001
    if i>1:
        prev = steps[i-2]
        assert abs(step['center'][1]-prev['center'][1]-(step['size'][1]+prev['size'][1])/2)<.001
# Project the entire neighbouring lot onto the inward axis. A separating
# line here excludes overlap even for a rotated neighbouring footprint.
gap = min((x-cx)*(-si)+(y-cy)*co for x,y in layout[289]['p'])-depth/2
assert gap>0, gap
print(f'Porto12 PASS: {triangles} triangles, {len(boxes)} boxes, '
      f'front margin {depth/2-max(p[2] for p in limits):.3f} m, lot 289 gap >= {gap:.3f} m')
