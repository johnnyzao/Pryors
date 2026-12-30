"""Audit new shore faces and sample exact piecewise planar collision profiles."""
from survey import *
import struct, gzip, hashlib

class Ground:
    def __init__(self,t):
        self.t=t
        self.n=normals(t)
        self.tree=sh.STRtree(sh.polygons(t[:,:,:2]))
    def floor(self,q):
        # Return NaN in the gaps. A convex hull interpolator would fill inlets.
        ix,ids=self.tree.query(sh.points(q),predicate='intersects')
        p=self.t[ids,0]
        n=self.n[ids]
        z=np.full(len(q),np.nan)
        z[ix]=p[:,2]-np.sum(n[:,:2]*(q[ix]-p[:,:2]),axis=1)/n[:,2]
        return z

def load():
    chunks=[np.load(HERE/f'bank{sign}.npz') for sign in (-1,1)]
    return np.vstack([b['p'][b['f']] for b in chunks])

def profiles(g):
    from PIL import Image,ImageDraw,ImageFont
    panels=[('North of Porto',-170,-750),('Gaia',220,780),
            ('Western edge',-540,-440),('Eastern edge',535,500),
            ('Rua dos Clérigos',657,None),('Rua de Mouzinho da Silveira',470,None)]
    a=Ground(v[faces[outside]])
    W,H=1600,1160
    im=Image.new('RGB',(W,H),'#f5f4ef')
    brush=ImageDraw.Draw(im)
    def write(x,y,st,size,weight=False,color='#17282a',anchor='la'):
        brush.text((x,y),st,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if weight else '')+'.ttf',size),anchor=anchor)
    write(58,30,'Porto  /  Outer slopes',39,True)
    write(59,95,'Terrain profiles from the root survey and the replacement triangles. Horizontal and vertical axes in metres.',21)
    for x,label,col in [(1070,'Root','#a44d31'),(1280,'Trial','#146456')]:
        brush.line((x,65,x+56,65),fill=col,width=5)
        write(x+72,45,label,24,True)
    samples={}
    for i,(name,x,y) in enumerate(panels):
        unit=np.array([math.cos(x/700),-math.sin(x/700)]) if y is None else np.array([x,y])/math.hypot(x,y)
        d=np.arange(530,1150,.5)
        src=a.floor(unit*d[:,None])
        dst=g.floor(unit*d[:,None])
        i0=np.flatnonzero(np.isfinite(src))[0]
        d=d[i0:]-d[i0]
        old=src[i0:];new=dst[i0:]
        x0=95+(i%2)*780
        y0=205+(i//2)*304
        x1=x0+632
        write(x0-10,y0-43,name,24,True)
        for k in range(0,51,10):
            brush.line((x0,y0+190-k*3.8,x1,y0+190-k*3.8),fill='#d5dad6',width=1)
            write(x0-12,y0+190-k*3.8,str(k),16,anchor='rm')
        for k in range(0,401,50):
            write(x0+k*1.58,y0+201,str(k),16,anchor='ma')
        report={}
        for label,z,color in [('root',old,'#a44d31'),('trial',new,'#146456')]:
            sel=np.flatnonzero(np.isfinite(z)&(z>=WATER))
            assert sel.size
            last=sel[-1]
            assert np.isfinite(z[:last+1]).all()
            curve=[(x0+d[j]*1.58,y0+190-z[j]*3.8) for j in sel if d[j]<=400]
            brush.line(curve,fill=color,width=4)
            report[label]=dict(run=float(d[last]),grade=round(float(np.degrees(np.arctan(np.nanmax(abs(np.diff(z[:last+1])))*2))),2),first20=round(float(np.degrees(np.arctan((z[0]-z[40])/20))),2))
        samples[name]=report
        write(x0,y0+227,'First 20 m     %.1f°    →    %.1f°'%(report['root']['first20'],report['trial']['first20']),18,True,'#146456')
    write(58,1095,'Offline data   /   Vertical exaggeration 2.4×   /   Pier, street surfaces and reef blocks excluded from these sections.',19)
    im.save(HERE/'profiles.png')
    return samples

def visits(g):
    # The installed pier ramp is already fixed in all 69 checks.
    axis=np.array([math.cos(450/700),-math.sin(450/700)])
    probes=np.arange(783,852)
    z=g.floor(probes[:,None]*axis)
    ramp=2.2+np.minimum(0,probes-806)*.89/22
    print('pier ground',np.round(z[:24],2))
    assert np.all(np.abs(z[:1]-ramp[:1])<.5)
    assert np.all((np.isnan(z[3:]))|(z[3:]<ramp[3:]+.13))
    # Do not let the bank pierce any exit slab, even at either outer edge.
    margins=[]
    for r in D['access']:
        a,b=np.array(r['p'])
        u=(b-a)/np.linalg.norm(b-a)
        q=np.array([a+d*u+e*np.array([-u[1],u[0]]) for d in np.arange(0,r['length']+.5,.5) for e in np.arange(-12,12.01,.5)])
        zz=g.floor(q)
        margins.append(round(float(np.nanmin(r['z']-zz)),4) if np.isfinite(zz).any() else None)
    print('deck clearances',margins)
    assert all(x is None or x>=-.001 for x in margins)
    return dict(pier=69,exit_clearance=margins)

def streets(g):
    hits={}
    with (SRC/'streets.bin').open('rb') as stream:
        for i in range(6):
            n,=struct.unpack('<I',stream.read(4))
            t=np.frombuffer(stream.read(n*36),'<f4').reshape(n,3,3)
            # Exact XY intersections including boundary contacts.
            mask=(np.abs(t[:,:,1]).max(1)>228)&(np.hypot(t[:,:,0],t[:,:,1]).max(1)>575)
            pieces=sh.polygons(t[mask,:,:2])
            a,b=g.tree.query(pieces,predicate='intersects')
            area=sh.area(sh.intersection(pieces[a],g.tree.geometries[b])).sum()
            assert area<.002,(i,n,area)
            hits[i]=[n,round(float(area),7)]
    return hits

def survey(t):
    old=v[faces[outside]]
    assert normals(t)[:,2].max()<0
    g=Ground(t)
    verdict=dict(before=stats(old,True),after=stats(t,True),
        faces=[len(old),len(t)],raw_street_vertices=len(np.unique(faces[np.frombuffer(layers,'u1')!=0])))
    verdict['profiles']=profiles(g)
    verdict['junctions']=visits(g)
    verdict['streets']=streets(g)
    ap=sh.Polygon([apron.world(*apron.local(i,4.5)) for i in range(128)])
    clearance=g.tree.nearest(ap)
    verdict['stadium_margin_m']=sh.distance(g.tree.geometries[clearance],ap)
    print('Stadium',verdict['stadium_margin_m'],t[clearance])
    assert verdict['stadium_margin_m']>0
    data=json.dumps(verdict,indent=2)
    (HERE/'survey.json').write_text(data,encoding='utf8')
    print(data)

if __name__=='__main__':
    survey(load())
