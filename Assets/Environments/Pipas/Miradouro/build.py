"""Land and pictures round the Pipas yard, one set per proposal. python build.py  ->  out/<a|b|c>.json for the preview and, with 'ue <key>', out/ue/*.glb
Plan metres: x to the right, y to the screen, from where a player arrives. az is clockwise from the screen, seen from the middle of the yard."""
import json,math,sys,struct,random
from pathlib import Path
import numpy as np
H=Path(__file__).parent;O=H/'out';A=json.load(open(O/'atlas.json'));CX,CY=8,28;rad=math.radians
def sm(a,b,x):t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def away(x,y):return np.hypot(np.maximum(np.abs(np.asarray(x,float)-CX)-30,0),np.maximum(np.abs(np.asarray(y,float)-CY)-34,0))     # metres outside the yard
def wrap(a):return (np.asarray(a,float)+180)%360-180
def span(az,mid,half,soft):return 1-sm(half-soft,half+soft,np.abs(wrap(np.asarray(az)-mid)))
GORGE=dict(a=61,b=38)                                         # where the river cuts through, under the bridge
FLAT=13.                                                       # the map opens at 10, the ground stays level until here
def fall(u,k):return (1-np.exp(-u/k))*u/(u+14)
def height(key,x,y):
    d=away(x,y);az=np.degrees(np.arctan2(np.asarray(x,float)-CX,np.asarray(y,float)-CY));u=np.maximum(d-FLAT,0);a=np.radians(az)
    wave=(1.7*np.sin(3*a+.5)+1.1*np.sin(7*a+2))*sm(18,95,d);far=sm(300,900,d)*(88+15*np.sin(2*a+1)+10*np.sin(5*a+.7));far=far*(1-.97*span(az,GORGE[key],10,7)) if key in GORGE else far
    if key=='a':return -(41+21*np.cos(a-rad(35)))*fall(u,115)+wave+far*(.72+.28*np.cos(a-rad(35)))
    if key=='b':
        hill=span(az,-118,78,34);return -(58*(1-hill)+0)*fall(u,115)+hill*(25*sm(2,105,u)+16*sm(90,300,u))+wave*(1+hill*.6)+far*(1-hill)
    return -5*fall(u,90)+wave*.9+far*.30
def pos(az,r):return CX+r*math.sin(rad(az)),CY+r*math.cos(rad(az))
SUN=212                                                        # the sun stands behind the left shoulder of who arrives
def haze(r,z,az,k):
    if r>1300:return (.30+.20*min(1,(r-1300)/2000)+.12*float(sm(40,-60,z)))*(1+.15*float(span(az,SUN,75,45))),float(span(az,SUN,75,45))
    """How much air there is in front of something, and how warm that air is."""
    h=1-math.exp(-r/k);h+=.16*(1-h)*float(sm(25,-62,z))*float(sm(150,520,r));t=float(span(az,SUN,75,45));return min(.9,h*(1+.10*t)),t
def rim(az,d):                                                 # the point d metres outside the yard, that way
    lo,hi=30.,400.
    for _ in range(30):
        m=(lo+hi)/2;lo,hi=(m,hi) if away(*pos(az,m))<d else (lo,m)
    return hi
class Set:
    def __init__(s,key,k):s.key=key;s.k=k;s.v=[];s.i=[];s.n=0
    def quad(s,name,rows):                                     # rows of points from top to bottom, each (x,y,z,u,v,az,r)
        b=len(s.v);w=len(rows[0])
        for row in rows:
            for x,y,z,u,v,az,r,lit in row:h,t=haze(r,z,az,s.k);s.v.append((x,y,z,u,v,h,t,lit))
        for j in range(len(rows)-1):
            for i in range(w-1):q=b+j*w+i;s.i+=[q,q+w,q+1,q+1,q+w,q+w+1]
        s.n+=1
    def card(s,name,az,r,high,flip=False,lit=1.,down=.35,x=None,y=None):
        a=A[name];x,y=(x,y) if x is not None else pos(az,r);az=math.degrees(math.atan2(x-CX,y-CY));r=math.hypot(x-CX,y-CY);z=float(height(s.key,x,y))-down;w=high*a['ratio'];c,q=math.cos(rad(az)),math.sin(rad(az))
        # a wide card on a slope follows its lowest end
        z=min(z,*(float(height(s.key,x+e*w*.42*c,y-e*w*.42*q))-down for e in(-1,1)));u0,u1=(a['u1'],a['u0']) if flip else (a['u0'],a['u1'])
        s.quad(name,[[(x+e*w/2*c,y-e*w/2*q,z+t*high,u0 if e<0 else u1,a['v0'] if t else a['v1'],az,r,lit) for e in(-1,1)] for t in(1,0)])
    def flat(s,name,az,r,wide,base,high=None,flip=False,lit=1.,n=8):
        """A painted hill, bent round the yard. wide in degrees."""
        a=A[name];w=2*math.pi*r*wide/360;high=high or w/a['ratio'];rows=[]
        for t in(1,.5,0):
            row=[]
            for i in range(n+1):e=i/n;g=az+(e-.5)*wide;x,y=pos(g,r);f=1-e if flip else e;row.append((x,y,base+t*high,a['u0']+f*(a['u1']-a['u0']),a['v1']+t*(a['v0']-a['v1']),g,r,lit))
            rows.append(row)
        s.quad(name,rows)
    def hill(s,name,az,r,wide,flip=False,bury=.14,tall=.9,lit=1.):
        w=2*math.pi*r*wide/360;high=w/A[name]['ratio']*tall;z=np.mean([float(height(s.key,*pos(az+e*wide*.3,r))) for e in(-1,0,1)]);s.flat(name,az,r,wide,z-bury*high,high,flip,lit)
    def town(s,name,az,r,wide,flip=False):
        s.hill(name,az,r,wide,flip,.12);s.hill('hill_wood',az-wide*.47,r-42,wide*.52,flip,.16,.74);s.hill('hill_wood',az+wide*.47,r-34,wide*.50,not flip,.16,.70)
    def chain(s,R,r,a0,a1,step,wide,names,skip=()):
        a=a0
        while a<a1:
            if not any(abs(wrap(a-m))<h for m,h in skip):s.hill(R.choice(names),a,r*R.uniform(.93,1.07),wide*R.uniform(.85,1.2),R.random()<.5,.20,R.uniform(.62,.86),R.uniform(.92,1.03))
            a+=step*R.uniform(.8,1.2)
    def copses(s,R,n,r0,r1,ok):
        k=0
        for _ in range(n*30):
            if k>=n:break
            az=R.uniform(-180,180);r=R.uniform(r0,r1);x,y=pos(az,r)
            if not ok(az,r,x,y):continue
            w=R.uniform(26,70);h=R.uniform(10,17);s.flat('hill_wood',az,r,w/r*57.3,float(height(s.key,x,y))-h*.3,h*1.3,R.random()<.5,R.uniform(.86,1.),2);k+=1
    def ridge(s,r,base,high,turn=0,n=6,lit=.86):
        for i in range(4):s.flat('ridge',turn+45+i*90,r,90.4,base,high,bool(i%2),lit,n)
def groves(s,R,n,d0,d1,ok,pick,size=(.85,1.25),room=1.):
    """Clumps with clearings between them, thinner far away."""
    done=[];k=0
    while len(done)<n and k<n*80:
        k+=1;d=d0+(d1-d0)*R.random()**1.35;az=R.uniform(-180,180);r=rim(az,d);x,y=pos(az,r)
        if not ok(az,d,x,y):continue
        name,high=pick(R,az,d);high*=R.uniform(*size);w=high*A[name]['ratio']
        if any(math.hypot(x-a,y-b)<(w+c)*.40*room for a,b,c in done):continue
        done.append((x,y,w));s.card(name,0,0,high,R.random()<.5,R.uniform(.9,1.06),x=x,y=y)
    return done
ROAD={'a':[(35,76),(39,87),(45,99),(55,113),(70,128),(88,140),(108,150),(130,160),(152,174),(168,194)],'b':[(35,76),(39,87),(46,99),(57,111),(73,122),(92,130),(114,136),(136,144),(156,158),(170,178)],
      'c':[(35,76),(40,90),(47,108),(56,130),(67,156),(80,186),(94,220),(110,258),(128,300)]}
BACK=[(1.5,-18),(1.5,-32),(-1,-46),(-8,-62),(-19,-80),(-32,-98)]
def near_road(key,x,y,m):
    for p in(ROAD[key],BACK,[(31.5,56),(35,76)]):
        for (ax,ay),(bx,by) in zip(p,p[1:]):
            ux,uy=bx-ax,by-ay;t=max(0,min(1,((x-ax)*ux+(y-ay)*uy)/(ux*ux+uy*uy)))
            if math.hypot(x-ax-ux*t,y-ay-uy*t)<m:return True
    return False
def poles(s,line,first=0,high=8.6):
    for (x,y) in line[first:]:s.card('pole',0,0,high,x=x,y=y,down=.3)
def beside(line,off,step):
    """Points along a road, to one side."""
    q=[];left=0
    for (ax,ay),(bx,by) in zip(line,line[1:]):
        L=math.hypot(bx-ax,by-ay);t=left
        while t<L:q.append((ax+(bx-ax)*t/L+(by-ay)/L*off,ay+(by-ay)*t/L-(bx-ax)/L*off));t+=step
        left=t-L
    return q
def tall(R,az,d):
    n=R.choices(['pines','pine','oaks','gums','cypress'],[4,3,4,2 if d>60 else .6,1])[0];return n,dict(pines=11,pine=10,oaks=7.5,gums=15,cypress=9)[n]
def make(key):
    R=random.Random(dict(a=11,b=23,c=5)[key]);s=Set(key,dict(a=2300,b=2300,c=2100)[key]);clear=lambda x,y,m=9:not near_road(key,x,y,m)
    if key=='a':                                               # the yard is on top: everything goes down
        s.ridge(3400,-240,500,20);s.ridge(1700,-150,250,-28)
        s.chain(R,960,-180,180,15,24,['hill_wood','hill_wood','hill_farm'],((61,11),));s.flat('bridge',61,770,24,-84)
        s.chain(R,760,-180,180,17,22,['hill_wood','hill_farm','hill_wood'],((61,20),(-38,16),(100,16)))
        s.hill('hill_wood',47,725,13,tall=.95);s.hill('hill_wood',75,735,13,True,tall=.95);s.town('hill_porto',-36,660,27);s.town('hill_gaia',101,650,30);s.town('hill_porto',-122,860,18,True)
        s.copses(R,46,150,620,lambda az,r,x,y:clear(x,y,14) and away(x,y)>95 and not(r<430 and any(abs(wrap(az-m))<9 for m in(61,-36,101))))
        for n,az,d,h in(('farm',-47,58,7),('homes',72,64,8),('barn',118,52,7.5),('chapel',-96,74,11),('homes',-12,86,8),('tank',158,60,15),('farm',38,96,7)):s.card(n,az,rim(az,d),h)
        view=lambda az,d,x,y:clear(x,y) and not (d<75 and (abs(wrap(az-55))<13 or abs(wrap(az+40))<11 or abs(wrap(az-95))<9))
        groves(s,R,78,30,200,view,tall);groves(s,R,46,22,90,lambda az,d,x,y:clear(x,y,7),lambda R,az,d:('broom',2.6),room=.8)
    if key=='b':                                               # the yard is cut into the side of a hill
        s.ridge(3400,-240,500,55);s.ridge(1700,-150,250,-12)
        s.chain(R,960,-60,170,15,24,['hill_wood','hill_wood','hill_farm'],((38,11),));s.flat('bridge',38,770,24,-84)
        s.chain(R,760,-50,165,17,22,['hill_wood','hill_farm','hill_wood'],((38,20),(74,17),(112,16)))
        s.hill('hill_wood',24,725,13,tall=.95);s.hill('hill_wood',52,735,13,True,tall=.95);s.town('hill_porto',74,650,28);s.town('hill_gaia',113,650,30)
        s.chain(R,400,-195,-45,18,28,['hill_wood','hill_wood','hill_farm'])
        s.copses(R,40,150,620,lambda az,r,x,y:clear(x,y,14) and away(x,y)>95 and abs(wrap(az+118))>75 and not(r<430 and any(abs(wrap(az-m))<9 for m in(38,74,113))))
        for n,az,d,h in(('farm',-76,62,7),('chapel',-128,88,11.5),('barn',-160,46,7.5),('tank',-102,120,15),('homes',84,60,8),('homes',-40,96,8),('farm',122,58,7)):s.card(n,az,rim(az,d),h)
        def view(az,d,x,y):
            up=float(span(az,-118,78,34));return clear(x,y) and (up>.5 or not(d<80 and (abs(wrap(az-68))<13 or abs(wrap(az-30))<9 or abs(wrap(az-104))<9)))
        groves(s,R,88,30,210,view,tall);groves(s,R,52,22,110,lambda az,d,x,y:clear(x,y,7),lambda R,az,d:('broom',2.6),room=.8)
    if key=='c':                                               # open fields, the town far away
        s.ridge(3400,-200,420,35);s.ridge(1700,-120,205,-20)
        s.chain(R,980,-180,180,15,23,['hill_wood','hill_farm','hill_wood'],((-58,14),(64,14)));s.town('hill_porto',-58,900,19);s.town('hill_gaia',64,900,22)
        s.copses(R,54,260,760,lambda az,r,x,y:clear(x,y,14))
        for n,az,d,h in(('farm',-52,70,7),('barn',64,62,7.5),('homes',104,118,8),('chapel',-104,92,11),('tank',150,84,15),('farm',172,150,7),('homes',-28,150,8)):s.card(n,az,rim(az,d),h)
        for d,n in((52,20),(105,26),(185,30),(300,34)):        # rows of trees between the fields, each one further
            for i in range(n):
                az=-180+(i+R.uniform(.15,.85))*360/n;x,y=pos(az,rim(az,d*R.uniform(.94,1.06)))
                if clear(x,y) and R.random()<.80:a,h=tall(R,az,d);s.card(a,0,0,h*R.uniform(.85,1.15),R.random()<.5,R.uniform(.9,1.06),x=x,y=y)
        groves(s,R,44,22,140,lambda az,d,x,y:clear(x,y,7),lambda R,az,d:('broom',2.6),room=.8)
    poles(s,beside(ROAD[key],6.5,34));poles(s,beside(BACK,-6.5,34),1)
    # the furthest first, so a renderer without sorting is right too
    # ground: rings that follow the yard's outline, close together where the land bends
    ds=[11,14,17,21,26,32,40,50,62,78,98,124,158,200,255,325,420,540,700,900];n=88;V=[];I=[]
    for d in ds:
        for i in range(n):x,y=pos(i*360/n,rim(i*360/n,d) if d<390 else 40+d);V.append((x,y,float(height(key,x,y)) if d>11 else -.03,d))
    for j in range(len(ds)-1):
        for i in range(n):p=j*n+i;q=j*n+(i+1)%n;I+=[p,q,p+n,q,q+n,p+n]
    from scipy.interpolate import LinearNDInterpolator
    mesh=LinearNDInterpolator(np.array([v[:2] for v in V]),np.array([v[2] for v in V]))
    def ribbon(line,lift):
        (ax,ay),(bx,by)=line[:2];L=math.hypot(bx-ax,by-ay);line=[(ax-(bx-ax)/L*1.5,ay-(by-ay)/L*1.5)]+line   # over the end of the level piece

        P=[];q=[];dens=[]
        for (ax,ay),(bx,by) in zip(line,line[1:]):
            m=max(1,round(math.hypot(bx-ax,by-ay)/6));dens+=[(ax+(bx-ax)*i/m,ay+(by-ay)*i/m) for i in range(m)]
        dens.append(line[-1]);run=0
        for i,(x,y) in enumerate(dens):
            a=dens[max(0,i-1)];b=dens[min(len(dens)-1,i+1)];L=math.hypot(b[0]-a[0],b[1]-a[1]);nx,ny=(b[1]-a[1])/L,-(b[0]-a[0])/L
            if i:run+=math.hypot(x-dens[i-1][0],y-dens[i-1][1])
            for e in(-1,1):X,Y=x+nx*3.5*e,y+ny*3.5*e;g=float(height(key,X,Y));m=float(mesh(X,Y));P.append((X,Y,(max(g,m) if m==m else g)+.012+lift*min(1,run/14),(e+1)/2,run/7))
        for i in range(len(dens)-1):k=2*i;q+=[k,k+1,k+2,k+1,k+3,k+2]
        return P,q
    r1,r2=ribbon(ROAD[key],.18),ribbon(BACK,.16)
    return dict(cards=[c for v in s.v for c in v],index=s.i,land=[c for v in V for c in v],landIndex=I,road=[c for v in r1[0]+r2[0] for c in v],roadIndex=r1[1]+[i+len(r1[0]) for i in r2[1]],pieces=s.n)
if __name__=='__main__':
    for key in 'abc':
        m=make(key);json.dump({k:([round(q,4) for q in v] if k in('cards','land','road') else v) for k,v in m.items()},open(O/f'{key}.json','w'),separators=(',',':'))
        print(key,'pictures',m['pieces'],'triangles: pictures',len(m['index'])//3,'land',len(m['landIndex'])//3,'road',len(m['roadIndex'])//3)
