"""Verify the current Porto terrain under the approved shop and all its approaches."""
import json, math, re
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
folder=root/'Assets/Maps/PortoGaia/River'
read=lambda p: json.loads(p.read_text(encoding="utf-8-sig"))
site=next(s for s in read(folder/'game.json')['sitios'] if s['id']==6)
a=math.radians(site['yaw'])
axes=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
center=np.array([site['x'],site['y']])
terrain=read(folder/'terrain.json')
tri=np.array(terrain['positions']).reshape(-1,3)[:,[0,2,1]][np.array(terrain['indices']).reshape(-1,3)]
local=(tri[:,:,:2]-center)@axes.T
sel=((local.max(1)>=[-13.6,-10.3])&(local.min(1)<=[13.6,13])).all(1)
assert np.allclose(tri[sel,:,2],site['z'],rtol=0,atol=.001)
print('Terrain faces',sum(sel),'flat at',site['z'],'m')
xy=local[sel]
def verify(name,points):
    for point in points:
        u,v,w=(xy-point).transpose(1,0,2)
        def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
        area=np.array([cross(u,v),cross(v,w),cross(w,u)])
        assert np.any(((area.min(0)>=-1e-6)|(area.max(0)<=1e-6))&(abs(area.sum(0))>1e-6)),(name,point)
    print(name,len(points),'samples',site['z'],'m')
verify('lot corners',[(x,y) for x in (-13.5,13.5) for y in (-10,10)])
verify('side walls',[(x,y) for x in (-12.9,12.9) for y in np.linspace(-9.6,8,90)])
verify('back and frontage',[(x,y) for x in np.linspace(-12.9,12.9,131) for y in (-9.8,-9.6,-9.4,8,8.2,9.5,9.7,10.5,12)])
verify('threshold and apron',[(x,y) for x in np.linspace(-2.2,2.2,23) for y in (7.7,7.99,8.01,8.3,9.59,9.61)])
base=root/'Assets/Environments/CornerMarket/K1'
m=read(base/'manifest.json')
assert m['footprint_cm']==[2580,1760] and len(m['collision'])==19
assert m['entry_cm']==[-220,220,860,880,4,316]
assert m['pavement_cm']==[-1290,1290,880,1040,4]
lot=read(base/'lot.json')['placements']
assert sum(row[0].startswith('SM_MarketGoods_') for row in lot)==2274
plan=(root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsK1Plan.h').read_text()
assert [(n[9:],x,y,r) for n,x,y,z,r,i in lot if n in ('SM_MarketBay','SM_MarketFruit','SM_MarketCooler','SM_MarketWindow')]==[(n,int(x),int(y),int(r)) for n,x,y,r in re.findall(r'\{(\w+),(-?\d+),(-?\d+),(-?\d+)\}',plan)]
assert 'FVector(0,-80,-3.5)' in (root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsMarket.cpp').read_text()
print('PASS K1 shell, plan and terrain. Finished floor and apron +0.5 cm, rear has no entrance.')
