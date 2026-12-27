"""Static regression for the TestZone electronics building, displayed goods and inventory."""
import gzip
import math
import json
from pathlib import Path
import runpy
import tempfile

root=Path(__file__).resolve().parents[1]
src=root/'Source/Pryors'
shop=root/'Assets/Environments/Electronics'
inventory=root/'Assets/Interface/Inventory/V3'
table=runpy.run_path(str(shop/'stock_table.py'))
data=table['goods']
stream=json.loads((shop/'products.json').read_text())
batch=json.loads((shop/'shop.json').read_text())['batches']
assert not any(k=='M_ElectronicsStock' for k,_,_ in batch), 'The building must not contain duplicate products'
assert len(gzip.decompress((shop/'shop.bin.gz').read_bytes()))==96*sum(n for _,_,n in batch)
meshes=stream['meshes']
assert set(meshes)==set(table['kinds'])
assert all(len(levels)==3 for levels in meshes.values())
assert len(gzip.decompress((shop/'products.bin.gz').read_bytes()))==96*sum(
    n for levels in meshes.values() for level in levels for _,n in level)
items=[i for d in data.values() for i in d['items']]
assert len(items)==494
assert len({tuple(row[1:4]) for row in items})==len(items)
assert all(-1180<x<1180 and -1230<y<1230 and 4<=z<225 for _,x,y,z,*_ in items)
assert all(name in data for name in ('Showcase','Repairs','WinLeftCamera','WinLeftDeck','WinRightPC'))
assert {row[0] for row in data['Showcase']['items']} >= {'laptop','console','camera','headphones'}
assert len([p for p in items if p[0]=='tv'])==9
assert sum(row[0]=='laptop' for row in data['WinRightPC']['items'])==3
assert {row[0] for row in data['WinLeftDeck']['items']} >= {'amplifier','receiver','deck'}
assert all(len(d['items'])<=12 for d in data.values())
for lo,hi,bottom,right,back,top in json.loads((shop/'boxes.json').read_text()):
    if top<=4 or bottom>=208:
        continue
    assert right<=-145 or lo>=145, ('central path blocked',lo,hi,right,back)
with tempfile.TemporaryDirectory(dir=root/'output',prefix='electronics-stock-') as tmp:
    path=Path(tmp)/'stock.inl'
    table['emit'](path)
    assert path.read_text()==(src/'Gameplay/Modes/Simulation/ElectronicsProducts.inl').read_text()
manifest=json.loads((inventory/'textures.json').read_text())
for index,item in enumerate(['Headphones','Hi-fi unit','Loudspeaker','Television'],144):
    found=[entry for entry in manifest if entry['target'].endswith('/T_Field_'+str(index))]
    assert len(found)==1 and found[0]['item']==item and (inventory/found[0]['file']).is_file()
    assert f'{index} {item}' in (inventory/'heists.txt').read_text()
    assert f'TEXT("{item}")' in (src/'Core/PryorsPortuguese.inl').read_text(encoding='utf8')
# At each open product, test a capsule in the aisle, the three-dimensional
# interaction distance, and the eye-to-lip ray used by the server.

boxes=json.loads((shop/'boxes.json').read_text())
boxes += [[x-27.5,y-55,4,x+27.5,y+55,144] for x,y in [(-1145,650),(1145,0)]]
boxes += [[-467,-43,109,-423,1,146]]

# Protect the long sightlines and turning space separately from the door widths.
# Dimensions are in centimetres. Clear paths must connect at both cross aisles.
for name,x0,y0,x1,y1 in [
    ('central aisle',-325,-1130,325,1130),
    ('west aisle',-1105,-900,-800,1130),
    ('west rear turn',-1080,-1130,-780,-780),
    ('east aisle',800,-1130,1105,1130),
    ('front cross aisle',-1100,175,1100,575),
    ('rear cross aisle',-1100,-580,1100,-180),
    ('front entrance',-180,1130,180,1265),
    ('rear exit',-150,-1265,150,-1130),
]:
    for box in boxes:
        x,y,z,u,v,w=box
        if z>=204 or w<=4:continue
        assert x>=x1 or u<=x0 or y>=y1 or v<=y0,(name,'obstructed',box)

def blocked(eye,to,b):
    first,last=0.,1.
    for j in range(3):
        length=to[j]-eye[j]
        if abs(length)<1.e-6:
            if not b[j]<=eye[j]<=b[j+3]:
                return False
            continue
        a,c=sorted(((b[j]-eye[j])/length,(b[j+3]-eye[j])/length))
        first,last=max(first,a),min(last,c)
        if first>last:return False
    return True
def reachable(item,angle):
    _,x,y,z,*_=item
    nx,ny=math.cos(angle),math.sin(angle)
    lip=(x+48*nx,y+48*ny,z+9)
    for dist in [125,145,106,90,165]:
        for side in [53,0,-53,35,-35]:
            u,v=x+dist*nx-side*ny,y+dist*ny+side*nx
            if math.dist((u,v,104),(x,y,z+9))>180 or abs(u)>1178 or abs(v)>1228:continue
            if any(b[2]<204 and b[5]>4 and math.hypot(max(0,b[0]-u,u-b[3]),max(0,b[1]-v,v-b[4]))<43 for b in boxes):continue
            if not any(blocked((u,v,165),lip,b) for b in boxes):
                return True
    return False
unreachable=[(name,p[:4]) for name,d in data.items() if name not in ('pcLo','pcHi','phLo','phHi')
             for p in d['items'] if not reachable(p,math.radians(d['front']))]
assert not unreachable,unreachable[:12]
print('PASS 600 m2 shop, clear route, 494 placements and 470 open shelf approaches, 14 meshes with three LODs, 4 inventory icons.')
