"""Reopen all three GLBs on the shop grid. Verify horizontal and vertical clearance per fixture."""
from pathlib import Path
import json
import struct
import numpy as np

D=Path(__file__).resolve().parent
R=D.parents[3]
O=R/'output/PurpleJeweller/Goods'

def load(level):
    b=(D/f'SM_PJ_LOD{level}.glb').read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+n])
    parts={}
    for node in doc['nodes']:
        tri=doc['meshes'][node['mesh']]['primitives'][0]
        acc=doc['accessors'][tri['attributes']['POSITION']]
        buf=doc['bufferViews'][acc['bufferView']]
        off=28+n+buf.get('byteOffset',0)+acc.get('byteOffset',0)
        data=np.frombuffer(b,dtype='<f4',count=acc['count']*3,offset=off).reshape(-1,3)
        data=data+np.array(node.get('translation',[0,0,0]))
        name=node['name'][6:-5]
        parts[name]=100*data[:,[0,2,1]]*[1,-1,1]
    assert len(parts)==9
    return parts

def test(level):
    parts=load(level)
    result={}
    def fixture(name,pts,centre,width,depth,top):
        x,y,z=centre
        lower,upper=pts.min(0),pts.max(0)
        assert np.all(lower>=[x-width/2-.001,y-depth/2-.001,z-.001]),(name,lower)
        assert np.all(upper<=[x+width/2+.001,y+depth/2+.001,top+.001]),(name,upper)
        assert abs(lower[2]-z)<.001,(name,lower)
        result[name]=dict(minimum=lower.round(3).tolist(),maximum=upper.round(3).tolist(),
                          headroom=round(float(top-upper[2]),3))
    for name,x,y in [('Watch',-60,369),('Necklace',0,378),('Diamonds',60,369)]:
        stand,loot=parts[name+'Stand'],parts[name]
        fixture(name,np.vstack([stand,loot]),(x,y,99),40,32,140)
        assert loot[:,2].min()>99 and np.all(abs(loot[:,:2]-[x,y])<[15,10])
    dressed=parts['Dressing']
    check=0
    for side,title in ((-1,'Left'),(1,'Right')):
        tray=title+'Tray'
        fixture(tray,parts[tray],(side*175,45,65.5),145,56,98)
        window=dressed[(dressed[:,1]<-350)&(dressed[:,0]*side>0)]
        wall=dressed[(dressed[:,1]>-350)&(dressed[:,0]*side>0)]
        fixture(title+'Window',window,(side*247,-419,76),290,56,201)
        fixture(title+'Wall',wall,(side*401,-95,84),36,400,141)
        check+=len(window)+len(wall)
    assert check==len(dressed)
    return result

result={level:test(level) for level in range(3)}
(O/'Clearance.json').write_text(json.dumps(result,indent=2))
for level,fixtures in result.items():
    print('PASS',level,'headroom in cm',{k:v['headroom'] for k,v in fixtures.items()})
