import json,math,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parents[1]/'Assets/Maps/PortoGaia/River'
read=lambda f:json.loads((P/f).read_text(encoding='utf8'))
layout=read('layout.json')
site=next(s for s in read('game.json')['sitios'] if s['id']==29)
a=math.radians(site['yaw'])
M=np.array([[math.cos(a),math.sin(a)],[math.sin(a),-math.cos(a)]])
origin=np.array([site['x'],site['y']])
floor=site['z']+.04
t=read('terrain.json')
tri=np.array(t['positions']).reshape(-1,3)[np.array(t['indices']).reshape(-1,3)][:,:,[0,2,1]]
tri[:,:,:2]=(tri[:,:,:2]-origin)@M
tri=tri[(tri[:,:,0].min(1)<16)&(tri[:,:,0].max(1)>-16)&(tri[:,:,1].max(1)>-11)&(tri[:,:,1].min(1)<25)]
def height(x,y):
 x,y=np.broadcast_arrays(x,y)
 z=np.full(x.shape,-np.inf)
 for p,q,r in tri:
  u,v=q-p,r-p
  det=u[0]*v[1]-v[0]*u[1]
  if abs(det)<1e-10:continue
  i=((x-p[0])*v[1]-(y-p[1])*v[0])/det
  j=((y-p[1])*u[0]-(x-p[0])*u[1])/det
  z=np.maximum(z,np.where((i>=-1e-7)&(j>=-1e-7)&(i+j<=1.0000001),p[2]+i*u[2]+j*v[2],-np.inf))
 assert np.isfinite(z).all()
 return z
for y in range(10,25):print(y,height(np.array([-6,-3,-2,0,2,3,6]),y).round(3))
def distance(b):
 p=(np.array(b['p'])-origin)@M
 return min(np.linalg.norm(i+np.clip(np.dot(np.array([0,15])-i,j-i)/max(np.dot(j-i,j-i),1e-10),0,1)*(j-i)-[0,15]) for i,j in zip(p,p[1:]))
print('roads',sorted((round(float(distance(b)-b['w']/2),3),b['name']) for b in layout['roads'])[:4])
print('near',sorted((round(float(distance(b)),3),i) for i,b in enumerate(layout['buildings']) if i!=3)[:4])

import bpy
from mathutils import Vector
assert abs(floor-44.947)<.00001
s=bpy.context.scene
assert s.unit_settings.system=='METRIC'
def smooth(u):
 u=np.clip(u,0,1)
 return u*u*(3-2*u)
def profile(x,y):
 h=height(x,y)
 v=np.clip(y-11.5,0,10)
 # Constant grade between short parabolic transitions.
 e=1.
 r=np.where(v<e,v*v/(2*e),np.where(v>10-e,9-(10-v)**2/(2*e),v-.5))/9
 target=floor+(height(x,21.5)-floor)*r
 target+=smooth((v-9))*(h-height(x,21.5))
 return h+np.maximum(0,target-h)*(1-smooth((abs(x)-2)/3))
# Roll into the measured outgoing terrain tangent without dipping below the terrain.
def surface(x,y):
 h=height(x,y)
 return np.where(y>20.5,h+(profile(x,np.minimum(y,20.5))-height(x,np.minimum(y,20.5)))*np.maximum(0,21.5-y)**1.5,profile(x,y))
X,Y=np.meshgrid(np.linspace(-5,5,41),np.linspace(10,21.5,47))
Z=surface(X,Y)
G=height(X,Y)
verts=np.stack([X,Y,Z-floor],axis=-1).reshape(-1,3).tolist()
faces=[]
for j in range(len(Y)-1):
 for i in range(len(X[0])-1):
  k=j*41+i
  faces.extend([(k,k+1,k+42),(k,k+42,k+41)])
def mesh(name,verts,faces,material,scale):
 m=bpy.data.meshes.new(name)
 m.from_pydata(verts,[],faces)
 m.update()
 o=bpy.data.objects.new(name,m)
 s.collection.objects.link(o)
 m.materials.append(bpy.data.materials[material])
 uv=m.uv_layers.new()
 for f in m.polygons:
  for i in f.loop_indices:
   x,y,z=m.vertices[m.loops[i].vertex_index].co
   uv.data[i].uv=(x/scale,(z if abs(f.normal.z)<.5 else y)/scale)
 return o
ramp=mesh('E1_RearApron',verts,faces,'ES_sidewalk',2)
# Close the exposed plinth below the slab without blocking either opening.
base=[]
for x,y in [(-15,-10),(15,-10),(15,10),(-15,10)]:
 base.extend([(x,y,-.11),(x,y,-1.2)])
skirt=mesh('E1_Foundation',base,[(i,i+1,(i+3)%8,(i+2)%8) for i in (0,2,4,6)],'ES_stone',.8)
for f in skirt.data.polygons:
 if abs(f.normal.x)>.5:
  for i in f.loop_indices:
   v=skirt.data.vertices[skirt.data.loops[i].vertex_index].co
   skirt.data.uv_layers.active.data[i].uv=(v.y/.8,v.z/.8)
# Sample the actual exported triangle edges and seam.
maxSlope=np.max(abs(np.diff(Z[:,12:29],axis=0)))/.25
edgeError=0
for x,y in [(X[-1],Y[-1]),(X[:,0],Y[:,0]),(X[:,-1],Y[:,-1])]:
 h=height(x,y)
 edgeError=max(edgeError,float(np.max(abs((h[:-1]+h[1:])/2-height((x[:-1]+x[1:])/2,(y[:-1]+y[1:])/2)))))
assert np.max(abs(Z[:7,12:29]-floor))<1e-6 and np.min(Z-G)>-1e-6
assert maxSlope<.12 and edgeError<.002
clear=min(distance(b) for i,b in enumerate(layout['buildings']) if i!=3)-math.hypot(5,6.5)
assert clear>1.9
assert min(distance(b)-b['w']/2 for b in layout['roads'])>9
# Reflected Y requires reversing face winding for conventional outward normals.
toUE=lambda p:[round(p[0]*100,4),round(-p[1]*100,4),round(p[2]*100,4)]
data=dict(origin_cm=[round(float(t)*100,4) for t in [*origin,floor]],yaw=site['yaw'],vertices_cm=list(map(toUE,verts)),triangles=[list(reversed(t)) for t in faces],foundation_cm=[-1500,-1000,-120,1500,1000,-11])
(D/'RearCollision.json').write_text(json.dumps(data))
report=dict(site=site,terrain_sha256=hashlib.sha256((P/'terrain.json').read_bytes()).hexdigest(),grade_percent=float(maxSlope*100),seam_error_mm=edgeError*1000,clearance_lower_bound_m=float(clear),threshold_m=floor,toe_m=float(Z[-1,20]),triangles=len(faces),landing_m=1.5,run_m=10,width_m=4,terrain_at_door_m=float(G[0,20]),toe_world_xy_m=(origin+np.array([0,21.5])@M).tolist())
print('E1_CHECK',report)
(D/'RearChecks.json').write_text(json.dumps(report,indent=2))
# Survey the entire slab and each threshold at the current map transform.
import csv,struct
def row(x,y):
 wx,wy=origin+np.array([x,y])@M
 return [x,y,wx,wy,float(height(x,y))]
samples=[]
for side in [-1,1]:
 for x in np.linspace(-15,15,121):
  for y in [10*side]+([-11,-12] if side<0 else []):samples.append(row(x,y))
 for y in np.linspace(-10,10,81):samples.append(row(15*side,y))
 for x in [-1.8 if side<0 else -1.5,0,1.8 if side<0 else 1.5]:
  for dist in [9.5,9.9,10,10.1,10.5,11,11.5,12]:samples.append(row(x,side*dist))
with (D/'Survey.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['local_x_m','local_y_m','world_x_m','world_y_m','ground_z_m']);w.writerows(samples)
# Exact extrema of the clipped triangles under the slab.
def clip(poly,k,bound,sign):
 result=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  inside=lambda r:sign*(r[k]-bound)>=0
  if inside(p):result.append(p)
  if inside(p)!=inside(q):result.append(p+(q-p)*((bound-p[k])/(q[k]-p[k])))
 return result
points=[]
for tr in tri:
 poly=list(tr)
 for k,b in [(0,15),(1,10)]:
  for sign in (-1,1):poly=clip(poly,k,-sign*b,sign)
 points.extend(poly)
low,high=min(v[2] for v in points),max(v[2] for v in points)
print('GROUND',low,high)
assert low>floor-1.2 and high<floor
for o in list(s.objects):
 if o.name.startswith('Street ') and o.type=='MESH':bpy.data.objects.remove(o,do_unlink=True)
fx,fy=np.meshgrid(np.linspace(-15,15,121),np.linspace(-12,-10,17))
fh=height(fx,fy)
u=(fy+12)/2
fz=fh+u*(floor-height(fx,-10))
fz+=u*u*(floor-fz)
print('FRONT',fz.min(),fz.max(),float(np.min(fz-fh)))
assert np.min(fz-fh)>-1e-6
fv=np.stack([fx,fy,fz-floor],axis=-1).reshape(-1,3).tolist()
ff=[]
for j in range(16):
 for i in range(120):
  k=j*121+i
  ff.extend([(k,k+1,k+122),(k,k+122,k+121)])
front=mesh('E1_FrontWalk',fv,ff,'ES_sidewalk',2)
# Close short exposed pavement ends only. Keep these out of the walking collision.
ends=[]
ef=[]
for col in [0,120]:
 for j in range(17):
  ends.extend([fv[j*121+col],(fx[j,col],fy[j,col],fh[j,col]-floor-.08)])
  if j:
   k=len(ends)-4
   ef.append((k,k+1,k+3,k+2) if col else (k,k+2,k+3,k+1))
cap=mesh('E1_PavingEnds',ends,ef,'ES_stone',.8)
for loop in cap.data.loops:
 v=cap.data.vertices[loop.vertex_index].co
 cap.data.uv_layers.active.data[loop.index].uv=(v.y/.8,v.z/.8)
frontSlope=float(np.max(abs(np.diff(fz,axis=0)))/.125)
frontSeam=float(np.max(abs(height((fx[0,1:]+fx[0,:-1])/2,-12)-(fh[0,1:]+fh[0,:-1])/2)))
assert frontSlope<.12 and frontSeam<.002
report.update(slab_ground_range_m=[low,high],front_grade_percent=frontSlope*100,front_seam_mm=frontSeam*1000,front_ground_m=[float(height(x,-10)) for x in [-1.8,0,1.8]],rear_ground_m=[float(height(x,10)) for x in [-1.5,0,1.5]],corners_m=[float(height(x,y)) for x,y in [(-15,-10),(15,-10),(15,10),(-15,10)]],front_outer_ground_range_m=[float(fh[0].min()),float(fh[0].max())])
print('FINAL',report)
data['front_vertices_cm']=list(map(toUE,fv))
data['front_triangles']=[list(reversed(t)) for t in ff]
data['shell_boxes_cm']=[[-1500,-1000,-11,1500,1000,0],[-1500,-1000,400,1500,1000,421],[-1500,-980,0,-1480,980,400],[1480,-980,0,1500,980,400]]
for y,w in [(-1000,150),(980,180)]:
 data['shell_boxes_cm'].extend([[-1500,y,0,-w,y+20,400],[w,y,0,1500,y+20,400],[-w,y,300,w,y+20,400]])
(D/'SiteCollision.json').write_text(json.dumps(data))
(D/'SiteChecks.json').write_text(json.dumps(report,indent=2))

bpy.ops.object.select_all(action='DESELECT')
for o in [ramp,skirt,front,cap]:o.select_set(True)
bpy.context.view_layer.objects.active=ramp
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'E1-Site.blend'))
