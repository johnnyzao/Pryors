"""J2 source checks. Run independently from the queued Development network visit."""
import json, math, sys, re
from pathlib import Path
import numpy as np
from scipy.ndimage import label

root=Path(__file__).resolve().parents[1]
src=root/'Assets/Environments/PortoJ2'
river=root/'Assets/Maps/PortoGaia/River'
read=lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sys.path[:0]=[str(src),str(src.parent/'LegendaryJeweller')]
from fitted import make
plan=read(river/'layout.json')['buildings'][365]
a,b,c,d=np.array(plan['p'][:4])
assert np.allclose((a+c)/2,[197.9895,464.912],atol=.001)
assert abs(math.dist(a,b)-31)<.001 and abs(math.dist(b,c)-27)<.001
assert (plan['low'],plan['base'],plan['floors'])==(44.4,44.824,2)
base=read(src/'foundation.json')
angle=math.radians(base['yaw_deg'])
axes=np.array([[math.cos(angle),math.sin(angle)],[-math.sin(angle),math.cos(angle)]])
origin=np.array(base['origin_m'])
assert np.allclose(origin[:2]+.55*axes[1],(a+c)/2,atol=.001)
terrain=read(river/'terrain.json')
xyz=np.array(terrain['positions']).reshape(-1,3)[:,[0,2,1]]
xyz-=origin
xyz[:,:2]=xyz[:,:2]@axes.T
faces=xyz[np.array(terrain['indices']).reshape(-1,3)]
faces=faces[((faces[:,:,:2].min(1)<[16,16])&(faces[:,:,:2].max(1)>[-16,-14])).all(1)]
def ground(x,y):
    p,q,r=faces.transpose(1,0,2)
    u,v=q-p,r-p
    t=[x,y]-p[:,:2]
    def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    with np.errstate(divide='ignore',invalid='ignore'):
        i,j=cross(t,v)/cross(u,v),cross(u,t)/cross(u,v)
    ids=np.where((i>=-1e-6)&(j>=-1e-6)&(i+j<=1.000001))[0]
    assert len(ids)
    return max(p[h,2]+i[h]*u[h,2]+j[h]*v[h,2] for h in ids)*100
ramp=np.array(base['faces_cm'][base['firstRampFace']:]).reshape(-1,3)
for x,y,z in np.unique(ramp,axis=0):
    if y==1405 or abs(x)==450:assert abs(z-ground(x/100,y/100))<.05
    if y==1250 and abs(x)<=200:assert z==4
assert max(ground(x,y) for x in range(-15,16) for y in np.linspace(-12.5,12.5,51))<1
coll=read(src/'collision.json')
for lod in range(3):
    parts,boxes=make(lod)
    assert list(map(list,boxes))==coll['shell']
    p=np.array([v[:3] for vs in parts.values() for v in vs])
    assert np.abs(p[:,0]).max()<=1550 and np.abs(p[:,1]-55).max()<=1350
    print('LOD',lod,len(p)//3,'triangles',len(boxes),'boxes')
rows=read(src/'fixtures.json')
stock=(root/'Source/Pryors/Gameplay/Modes/Simulation/PryorsPortoJ2Stock.inl').read_text()
kinds=['Case','Ring','Watch','Necklace','Diamonds','WindowBust']
expected=[[kinds.index(tag.split('_')[0]),x,y,z,(yaw+(0 if tag.startswith('Case') else 180))%360] for tag,x,y,z,yaw in rows]
assert [json.loads('['+line+']') for line in re.findall(r'\{([^}]+)\}',stock)]==expected
assert len(expected)==814 and sum(item[0]==0 for item in expected)==16
Y,X=np.ogrid[-1250:1351:5,-1500:1501:5]
D=np.full((len(Y),X.size),np.inf)
for x,y,z,w,d,h in coll['shell']+coll['caseProxies']:
    if z-h/2>=188 or z+h/2<=4:continue
    D=np.minimum(D,np.hypot(np.maximum(abs(X-x)-w/2,0),np.maximum(abs(Y-y)-d/2,0)))
targets=[(0,0),(0,-900),(-1050,-990),(1050,-990)]
targets.extend((x+220*s,y) for x in (-1000,-350,350,1000) for y in (-70,705) for s in (-1,1))
for radius in [40,90]:
    area,_=label(D>radius)
    at=lambda x,y:area[(y+1250)//5,(x+1500)//5]
    assert at(0,1310) and all(at(x,y)==at(0,1310) for x,y in targets)
print('PASS J2 terrain, approach, 814 placements, 20 routes at both radii')
