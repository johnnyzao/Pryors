import numpy as np,json,pathlib
out=pathlib.Path(__file__).resolve().parent
D=out.parents[1]/'Maps/PortoGaia/River'
g=json.loads((D/'terrain.json').read_bytes())
v=np.array(g['positions']).reshape(-1,3)[:,[0,2,1]]-[60.394,-387.039,44.922]
c,s=np.cos(np.deg2rad(-9.292)),np.sin(np.deg2rad(-9.292))
v[:,:2]=v[:,:2]@np.array([[c,-s],[s,c]])
t=v[np.array(g['indices']).reshape(-1,3)]
t=t[((t.min(1)[:,:2]<[11,11])&(t.max(1)[:,:2]>[-11,-8])).all(1)]
def z(x,y):
 a,b,d=t.transpose(1,0,2)
 u,v=b-a,d-a
 det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
 det[abs(det)<1e-10]=np.nan
 f=((x-a[:,0])*v[:,1]-(y-a[:,1])*v[:,0])/det
 h=(u[:,0]*(y-a[:,1])-u[:,1]*(x-a[:,0]))/det
 m=(f>=-1e-6)&(h>=-1e-6)&(f+h<=1.000001)
 return round(float((a[:,2]+f*u[:,2]+h*v[:,2])[m].max()),5)
points=[]
for y in [-5.5,-5.05,-3.6,-3.4,-3.2,0,3.2,3.4,3.6,5.05,5.5,6.5,8,9.8]:
 for x in [-8.9,-5,-2.2,-1.6,0,1.6,2.2,5,8.9]:points.append([x,y,z(x,y)])
for x in [-8.9,8.9]:
 for y in np.linspace(-5.05,5.05,102):points.append([x,y,z(x,y)])
ends=[[round(z(-2.2+.2*i,side*5.5)+.003,5) for i in range(23)] for side in [-1,1]]
for side,row in zip([-1,1],ends):
 for i,h in enumerate(row):
  for t0 in np.linspace(0,1,21):
   assert t0*h>=z(-2.2+.2*i,side*(3.5+2*t0))-.001
inside=[z(x,y) for x in np.linspace(-8.9,8.9,90) for y in np.linspace(-5.05,5.05,52)]
assert max(inside)<0 and min(inside)>-.48
print(min(inside),max(inside),ends)
(out/'fit.json').write_text(json.dumps(dict(samples=points,ends=ends,range=[min(inside),max(inside)]),indent=1))

