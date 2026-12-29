import math,json,csv
from pathlib import Path
d=Path(__file__).resolve().parents[3]/'output/porto-h2-prep/Rooms'
g=json.loads((d.parents[2]/'Assets/Maps/PortoGaia/River/terrain.json').read_text())
p=g['positions']
v=list(zip(p[::3],p[2::3],p[1::3]))
idx=g['indices']
tris=[]
for i in range(0,len(idx),3):
 a,b,c=[v[j] for j in idx[i:i+3]]
 if abs(a[0]+368)<36 and abs(a[1]-711)<36:tris.append((a,b,c))
def height(x,y):
 for (a,b,h),(c,e,k),(f,g,l) in tris:
    det=(c-a)*(g-b)-(e-b)*(f-a)
    if abs(det)<1e-10:continue
    u=((x-a)*(g-b)-(y-b)*(f-a))/det
    w=((y-b)*(c-a)-(x-a)*(e-b))/det
    if min(u,w,1-u-w)>-1e-6:return round(h+u*(k-h)+w*(l-h),5)
 raise ValueError((x,y))
rows=[]
t=math.radians(14.44)
def sample(tag,x,y):
 X=-367.990+x*math.cos(t)-y*math.sin(t)
 Y=711.698+x*math.sin(t)+y*math.cos(t)
 rows.append((tag,x,y,round(X,4),round(Y,4),height(X,Y)))
for s in [-1,1]:
 for i in range(-16,17):
    sample('front' if s<0 else 'back',i/2,s*6.5)
    sample('walk strip',i/2,s*7.5)
 for i in range(-13,14):sample('side',s*8,i/2)
 for x in [-1.4,0,1.4]:
    for y in [5,6.2,6.4,6.6,7,8]:sample('threshold',x,s*y)
for x in range(-7,8):
 for y in range(-6,7):sample('inside',x,y)
with (d/'grade.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['location','local_x','local_y','world_x','world_y','terrain_m']);w.writerows(rows)
print(len(rows),min(r[-1] for r in rows),max(r[-1] for r in rows))
