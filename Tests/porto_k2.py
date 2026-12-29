"""Verify the Porto K2 reservation, placement, grade, stock and clear lanes."""
import csv,json,math,re,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base=root/'Assets/Environments/CornerMarket/K2'
river=root/'Assets/Maps/PortoGaia/River'
read=lambda p:json.loads(p.read_bytes())
game=read(river/'game.json')
assert 111 in game['reserved']
site=next(s for s in game['sitios'] if s['id']==7)
pose=read(base/'placement.json')
assert math.isclose(site['yaw']-180,pose['yaw_deg'])
assert all(math.isclose(a,b) for a,b in zip(pose['world_pivot_cm'],[site['x']*100,site['y']*100,site['z']*100-3.5]))
t=read(river/'terrain.json')
a=math.radians(site['yaw'])
c,s=math.cos(a),math.sin(a)
vs=[]
for x,z,y in zip(*[iter(t['positions'])]*3):
    x-=site['x']
    y-=site['y']
    vs.append((x*c+y*s,y*c-x*s,z))
faces=0
for i,j,k in zip(*[iter(t['indices'])]*3):
    points=[vs[i],vs[j],vs[k]]
    if any(max(p[n] for p in points)<lo or min(p[n] for p in points)>hi for n,lo,hi in [(0,-13.5,13.5),(1,-17,13.5)]):
        continue
    assert all(abs(p[2]-site['z'])<.001 for p in points)
    faces+=1
assert faces>0
header=(root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsK2Plan.h').read_text()
with (base/'K2.csv').open() as f:
    rows=list(csv.reader(f))[1:]
assert [(n[9:],x,y,r) for n,x,y,z,r in rows if n.startswith('SM_Market') and 'Goods_' not in n]==re.findall(r'\{(\w+),(-?\d+),(-?\d+),(-?\d+)\}',header)
assert len({(x,y,z) for n,x,y,z,r in rows if 'Goods_' in n})==3608
import json,csv,pathlib,runpy,math
D=base
T=runpy.run_path(str(root/'Tests/market_hall_layout.py'))
pieces=T['manifest']('Displays')['pieces']
walls=[(x-w/2,y-d/2,x+w/2,y+d/2) for x,y,z,w,d,h in json.loads((D/'boxes.json').read_text()) if z-h/2<188 and z+h/2>4]
walls.extend([(-340,1107,-220,1130),(220,1107,340,1130)])
targets=set()
house=(root/'Source/Pryors/Gameplay/Heists/PryorsHouse.cpp').read_text()
assert 'FVector(-1200,440,54)' in house and 'FVector(1200,720,54)' in house
obs=walls.copy()+[(1150,660,1250,780),(-1250,390,-1150,490)]
units=0
count=0
for n,x,y,z,a in list(csv.reader((D/'K2.csv').open()))[1:]:
 x,y,z,a=map(float,(x,y,z,a))
 if 'Goods_' in n:
  units+=1
  continue
 if n in ('SM_K2Hall','CashRegister'):continue
 c,s=round(math.cos(math.radians(a))),round(math.sin(math.radians(a)))
 if n in pieces:
  count+=1
  w,d,h=pieces[n]['size_cm']
  for u,v,h in pieces[n]['slots_cm']:
   targets.add((10*round((x+c*(w/2+55)-s*v)/10),10*round((y+s*(w/2+55)+c*v)/10)))
 else:
  w,d=(68,180) if n=='Counter' else (68,72)
  targets.add((10*round((x+140*c)/10),10*round((y+(40 if n=='Counter' else 0))/10)))
 if s:w,d=d,w
 box=(x-w/2,y-d/2,x+w/2,y+d/2)
 assert not any(T['overlap'](box,b) for b in obs),(n,box)
 obs.append(box)
visited=T['reachable']((-1260,-1130,1260,1340),obs,(0,1310))
print(count,units,len(targets),len(targets-visited),list(targets-visited)[:8])
assert not targets-visited
for radius in (45,90):
 T['reachable'].__globals__['RADIUS']=radius
 v=T['reachable']((-1260,-1130,1260,1340),obs,(0,1310))
 for y in (-880,-200,460):
  for x in (-960,-530,0,530,960):
   assert (x,y) in v,(x,y,radius)
print('PASS entry, rear, cross and front lanes')



