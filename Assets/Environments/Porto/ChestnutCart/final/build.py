import bpy,sys,os,math,random
from math import sin,cos,pi
from mathutils import Vector
sys.path.insert(0,os.path.abspath('../../../../../.agents/skills/pryors-decor/scripts'))
from prop_kit import Kit
k=Kit(__file__)
def build(l):
 m=k.mesh(); near=l==0; mid=l<2
 def P(p):x,y,z=p;return Vector((-y,-x,z))*.01
 def face(ps,tag,n,uv=None):
  x,y,w,h=k.regions[tag]
  uv=uv or [(0,1),(1,1),(1,0),(0,0)]
  ns=n if type(n)==list else [n]*len(ps)
  if len(ps)>4:
   for i in range(1,len(ps)-1):face([ps[0],ps[i],ps[i+1]],tag,n,[uv[0],uv[i],uv[i+1]])
   return
  m.poly([P(p) for p in ps],[P(v).normalized() for v in ns],[(x+w*u,y+h*v) for u,v in uv])
 def box(x,y,z,w,d,h,t='steel',front=None,top=None,b=0):
  lo=P((x+w/2,y+d/2,z-h/2));hi=P((x-w/2,y-d/2,z+h/2))
  uv={}
  for a in range(3):
   u,v=[i for i in [1,0,2] if i!=a]
   for s in '-+':
    f=s+'xyz'[a];tag=(front if f=='-x' else top if f=='+z' else None) or t
    uv[f]=k.planar(tag,u,v,hi[u],hi[v],su=-1,fit=(hi[u]-lo[u],hi[v]-lo[v]))
  k.box(m,lo,hi,b*.01 if near else 0,uv,'worn')
 def ring(x,y,z,r,h,t,n=12,r2=None,cap=None,inside=False,axis=2):
  r2=r if r2 is None else r2
  def vec(a,b,c):return [(c,a,b),(a,c,b),(a,b,c)][axis]
  def pt(i,r,q):return Vector((x,y,z))+Vector(vec(cos(2*pi*i/n)*r,sin(2*pi*i/n)*r,q))
  for i in range(n):
   a,b=pt(i,r,0),pt(i+1,r,0);c,d=pt(i+1,r2,h),pt(i,r2,h)
   norms=[vec(cos(2*pi*j/n),sin(2*pi*j/n),(r-r2)/h) for j in [i,i+1,i+1,i]]
   face([a,b,c,d],t,norms,[(i/n,1),((i+1)/n,1),((i+1)/n,0),(i/n,0)])
   if inside:face([pt(i,r-.32,h-8),pt(i+1,r-.32,h-8),pt(i+1,r-.32,h+.3),pt(i,r-.32,h+.3)],'dark',[-Vector(u) for u in norms])
  if cap:
   face([pt(i,r2,h) for i in range(n)],cap,vec(0,0,1),[(.5+.49*cos(2*pi*i/n),.5+.49*sin(2*pi*i/n)) for i in range(n)])
 def rod(a,b,r,tag='steel',n=4):
  a,b=Vector(a),Vector(b);v=(b-a).normalized();p=v.orthogonal().normalized();q=v.cross(p)
  ds=[(p*cos(2*pi*i/n)+q*sin(2*pi*i/n))*r for i in range(n+1)]
  for i in range(n):
   u,w=ds[i:i+2];face([a+u,a+w,b+w,b+u],tag,[u,w,w,u])
 # Chassis and recessed front panel
 box(0,0,54.8,184,68,74.4,'body','print')
 box(0,0,94,190,74,4,'steel',b=.42)
 box(0,0,16,186,70,3,'dark')
 for s in [-1,1]:
  box(91*s,34,54,3,3,75.8,'steel')
  if mid:
   box(91*s,-34,54,3,3,75.8,'steel')
   box(0,34.4,18,181,1.3,2,'steel') if s==1 else None
   box(0,-34.4,55,1.4,1.2,72,'dark') if s==1 else None
   box(8*s,-35.6,76,10,2,1.7,'steel')
  for j in [-1,1]:
   if False:box(80*s,24*j,15,5,4,6,'steel')
   ring(80*s,24*j-3,8,8,6,'rubber',[12,8,4][l],cap='dark',axis=1)
   if mid:
    ring(80*s,24*j+3,8,5,.9,'steel',8,cap='steel',axis=1)
    ring(80*s,24*j-3.2,8,6,.1,'dark',8,cap='steel',axis=1)
 # Canopy, double sided fabric
 ring(0,-8,96,2,157,'steel',[10,6,4][l],cap='steel')
 corners=[(-130,-95,214),(130,-95,214),(130,95,214),(-130,95,214)]
 for i,a in enumerate(corners):
  b=corners[(i+1)%4];c=(0,-8,251)
  norm=(Vector(b)-Vector(a)).cross(Vector(c)-Vector(a))
  lo=[(p[0],p[1],201) for p in (a,b)]
  for sign in [1,-1]:
   face([(xx,yy,zz-(.14 if sign<0 else 0)) for xx,yy,zz in [a,b,c]],'cloth',norm*sign,[(0,1),(1,1),(.5,0)])
   face([(xx*(.998 if sign<0 else 1),yy*(.998 if sign<0 else 1),zz) for xx,yy,zz in lo+[b,a]],'hem',(Vector(b)-Vector(a)).cross(Vector((0,0,sign))))
  if mid:rod((0,-8,248),(a[0]*.987,a[1]*.985,213),1.2,'body')
  if near:rod((0,-8,206),(a[0]*.63,-8+(a[1]+8)*.63,226),.72)
 if mid:ring(0,-8,202,3,8,'dark',8,cap='body')
 # Twin charcoal stoves and open pan inserts
 for s in [-1,1]:
  x=s*57;y=-6;h=31 if s>0 else 21;z=96+h;top=z+ (27 if s>0 else 22)
  n=[20,12,8][l]
  ring(x,y,96,18,h,'dark',n)
  ring(x,y,z,17.6,top-z,'pan',n,inside=mid)
  ring(x,y,top-5,17.48,.5,'dark',n,cap='pile')
  if mid:
   for zz,r in [(96,19),(z-.8,18.9),(top-.7,18.1)]:ring(x,y,zz,r,1,'body' if zz==96 else 'steel',n,cap='dark' if zz==z-.8 else None)
   for j in [-1,1]:
    for k2 in [0,1]:rod((x+j*17,y,top-6-10*k2),(x+j*22,y,top-6-10*k2),.75,'body')
    rod((x+j*22,y,top-5),(x+j*22,y,top-17),1.25,'dark',6)
   if near:
    box(x,y+18,108,14,1.7,10,'body')
    box(x,y+19.2,109,8,1.4,1.3,'dark')
    for j in [-1,1]:rod((x+5*j,y+17,z+7),(x+5*j,y+21,z+7),.6)
    rod((x-5,y+21,z+7),(x+5,y+21,z+7),.8)
 # Tray and vendor box
 box(24,22,97.6,39,24,3.2,'steel',top='pile')
 box(-7,16,103,19,15,14,'wood')
 if mid:
  for x in [-13,-1]:box(x,16,103,1.6,15.5,14.4,'dark')
  box(-7,23.9,104,3.4,1,3.4,'body')
  for j in [-1,1]:
   box(24+j*19.5,22,99.5,1,24.3,2.4)
   box(24,22+j*11.65,99.5,37.9,1,2.4)
  box(-25,7,97.4,15,21,2.8,'paper')
  for j in [-1,1]:box(-32+j*8,26,109,1.6,2,26,'wood')
  box(-32,28,112,22,2,22,'wood','chalk')
  box(-32,29,100.5,24,3,1.6,'wood')
 def fruit(x,y,z,r,tag):
  a=random.random()*pi
  lower=[Vector((x+r*cos(a+j*2*pi/5),y+.86*r*sin(a+j*2*pi/5),z+r*(.55+.18*sin(j)))) for j in range(5)]
  upper=[Vector((x+.74*r*cos(a+j*2*pi/5),y+.67*r*sin(a+j*2*pi/5),z+r*(1.17+.12*cos(j)))) for j in range(5)]
  core=Vector((x,y,z+.48*r))
  for j in range(5):
   for ps,t in [([lower[j-1],lower[j],upper[j],upper[j-1]],tag),([upper[j-1],upper[j],Vector((x+.23*r,y,z+r*1.41))],tag if j!=2 else 'paper'),([lower[j-1],lower[j],Vector((x,y,z-.3*r))],tag)]:
    face(ps,t,[a-core for a in ps],None if len(ps)==4 else [(0,1),(1,1),(.5,0)])
 random.seed(8)
 if near:
  for i in range(3):
   for j in range(7):
    x=8+5*j+random.uniform(-.45,.65);y=14+6.6*i+random.uniform(-1,1)
    fruit(x,y,99.15,random.uniform(1.9,2.5),'nut' if (j+i)%3 else 'ash')
  for j in range(3):
   x=57+j*9;y=24+(j%2)*3
   fruit(x,y,96.3,3.5,'nut')
   for s in [-1,1]:
    fruit(x+s*2.85,y,96.6,2.85,'burr')
    for a in range(18):
     theta=a*2.4
     p=Vector((x+s*2.9+cos(theta)*2,y+sin(theta)*2,97+a*.2))
     face([p+Vector((-.5,0,-1)),p+Vector((.5,0,-1)),p+Vector((s*random.uniform(.75,2),random.uniform(-1,2),random.uniform(1,2.5)))],'burr',(0,1,1),[(0,1),(1,1),(.5,0)])
 elif mid:box(66,24,98.5,25,7,5,'burr')
 return {'Body':(m,(0,0,0))}
k.finish(build)

