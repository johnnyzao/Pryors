"""First plot repairs in centimetres, using the original room and litter atlases."""
import json
import math
import bpy
import kit
import moveis


class Fixtures(kit.Make):
    def __init__(self, sheet, source, lod):
        self.size = kit.SHEET[sheet][1]
        self.regions = json.loads((source / 'folhas' / (sheet + '_regions.json')).read_text())
        self.material = bpy.data.materials.new('FixtureSource')
        self.lod = lod

    def tilt(self,m,start,at,axis,deg):
        # The loose kitchen hinge has 1.5 cm of headroom below the worktop.
        if at == (59,-2,82) and axis == (1,0,0):
            deg = 1.0
        super().tilt(m,start,at,axis,deg)

    def bx(self, m, lo, hi, faces, *args):
        # Cut through both the worktop and its underside. Preserve the grain across the cut.
        if faces.get('f') == 'pine' and hi == (5,80,100):
            # Four boards share the dresser veneer. Offset the cuts and keep the grain lengthwise.
            for i,offset in enumerate((.015,.084,.045,.108)):
                finish=('venstrip',(offset,.04,offset+.88,.96))
                edge=('venstrip',(offset,.35,offset+.88,.53))
                super().bx(m,(0,-80,i*25),(5,80,(i+1)*25),
                           {'fk':finish,'lr':('venstrip',(.12,.05,.255,.23),True),'tb':edge},
                           .32 if self.lod==0 else .12)
        elif faces.get('t') == 'worktop':
            for a,b,c,d in [(0,-130,64,-36),(0,3,64,132),(0,-36,15,3),(49,-36,64,3)]:
                uv = ((132-d)/262,a/64,(132-b)/262,c/64)
                super().bx(m,(a,b,86),(c,d,90),{'t':('worktop',uv),'b':'hollow'})
            super().bx(m,lo,hi,{'flr':faces['flr']})
        elif faces.get('t') == 'sink':
            self.basin(m)
        elif lo != (6,-20,95):
            super().bx(m,lo,hi,faces,*args)

    def basin(self,m):
        metal = ('sink',(.08,.02,.53,.095))
        def plate(x,y,X,Y,z,h,region=metal):
            super(Fixtures,self).bx(m,(x,y,z),(X,Y,h),{'fklrtb':region})
        plate(12,-54,52,-36,90,90.7,('sink',(.715,0,1,1)))
        plate(12,3,52,6,90,90.7)
        for x in (12,49): plate(x,-36,x+3,3,90,90.7)
        # Rolled lip, sloping sides and rounded bottom corners.
        n = (4,2,1)[self.lod]
        def ring(inset,r,z):
            return [(x+r*math.cos(t),y+r*math.sin(t),z)
                    for i,(x,y) in enumerate(((49-inset-r,3-inset-r),(15+inset+r,3-inset-r),
                                              (15+inset+r,-36+inset+r),(49-inset-r,-36+inset+r)))
                    for t in [(i+j/n)*math.pi/2 for j in range(n+1)]]
        rings=[ring(0,0,90.7),ring(.5,3,91),ring(1,3,90.4),ring(2,4,77),ring(3,4,76)]
        for row,(a,b) in enumerate(zip(rings,rings[1:])):
            for i in range(len(a)):
                p=[a[i-1],a[i],b[i],b[i-1]]
                if p[0]==p[1]: p.pop(0)
                normal=kit.norm(kit.cross(kit.sub(p[1],p[0]),kit.sub(p[-1],p[0])))
                self.face(m,p,normal,'chrome' if row<2 else 'sink',[(0,.02),(.6,.02),(.6,.12),(0,.12)][-len(p):])
        self.face(m,rings[-1],(0,0,1),'sink',[(.14+x*.004,.21+y*.004) for x,y,z in rings[-1]])
        sides=(20,12,8)[self.lod]
        for r,z,material in [(4.4,76.2,'chrome'),(3.6,76.32,'black'),(2.9,76.45,'chrome')]:
            self.tube(m,(32,-16),2,r,76,z,sides,material,material)
        if self.lod==0:
            for i in range(8):
                t=i*math.pi/4
                self.tube(m,(32+2*math.cos(t),-16+2*math.sin(t)),2,.44,76.4,76.52,6,'black','black')
        if self.lod<2:
            for y in (-51,-48,-45,-42,-39):
                super().bx(m,(15,y,90.65),(49,y+.85,91.12),{'fklrt':metal},.18)
            plate(14,-76,24,-61,93.39,94,'grey')

    def sweep(self,m,pts,r,n,region,*args):
        # Keep the spout in front of the sill and connect the mixer lever to its spindle.
        n = 12 if not self.lod else 7
        for radius,a,b,finish in [(3.2,90,90.6,'black'),(3,90.6,91.5,'chrome'),(2.25,91.5,102,'chrome'),(2.3,101,101.45,'black')]:
            self.tube(m,(10,-20),2,radius,a,b,n,finish,finish)
        self.tube(m,(10,97),1,1.55,-19,-15,n,'chrome','chrome')
        self.tube(m,(10,-15),2,.68,96,105,n,'chrome','chrome')
        path=[(10,-20,101),(10,-20,110)]
        path.extend((19+9*math.cos(t),-20,110+9*math.sin(t)) for t in
                    (math.pi*(1-i/n) for i in range(1,n+1)))
        super().sweep(m,path,1.25,n,'chrome',60)
        self.tube(m,(28,-20),2,1.6,107.8,110.3,n,'chrome','chrome','black')

    def siding(self):
        import casca
        self.regions={'all':(0,0,1024,1024)}
        self.size=(1024,1024)
        m=casca.OldHouseSiding(self,self.lod)
        # Rear wall: a horizontal splash board and staggered butt joints in the lower course.
        back=-100*(casca.D+casca.O)
        low,high=-100*(casca.W+casca.O),-100*(casca.ST-casca.O)
        for i in range(4):
            a=low+(high-low)*i/4
            b=low+(high-low)*(i+1)/4
            self.bx(m,(back-2.2,a,-10),(back,b-.12,18),
                    {'k':('all',(.05*i,.13,.05*i+.049,1.13),True),'lrt':('all',(.1,.1,.12,.8))})
        if self.lod<2:
            for i in range(round((high-low)/10)):
                y=low+i*10
                if i%7 not in (0,1,4): continue
                z=42+(i*79)%155
                self.bx(m,(back-.55,y,z),(back+.1,y+10,z+.45),{'k':('all',(0,.1,.002,.2))})
        return m

    def carton(self):
        m=self.mesh()
        self.bx(m,(-22,-25,0),(22,25,1),{'t':'cardin','bfklr':'card'})
        for axis,sign,angle in [(0,1,-28),(0,-1,96),(1,1,12),(1,-1,-18)]:
            edge,span=(22,25) if axis==0 else (25,21.6)
            def point(a,b,z): return (sign*a,b,z) if not axis else (b,sign*a,z)
            def board(a,b,low,high,faces):
                p,q=point(a,-span,low),point(b,span,high)
                self.bx(m,tuple(map(min,p,q)),tuple(map(max,p,q)),faces)
            board(edge-.4,edge,.96,40,{'fklrtb':'cardin','flkr'[axis+(sign<0)*2]:'cardmark' if axis==0 and sign>0 else 'card'})
            start=len(m.faces)
            board(edge-.38,edge+20,39.76,40.12,{'t':'cardin','bfklr':'card'})
            self.tilt(m,start,point(edge,0,40),(0,1,0) if not axis else (1,0,0),sign*angle)
        return m


def rebuild(name,lod,source):
    if name=='OldHouseSiding': import casca
    build,sheet,_=kit.ALL[name]
    k=Fixtures('room' if name=='OldHouseSiding' else sheet,source,lod)
    m=k.siding() if name=='OldHouseSiding' else k.carton() if name=='OldBoxOpen' else build(k,lod)
    # Irregular chips expose the substrate along the edges that hands and chairs catch.
    marks={'OldDresser':(50,84.6,(-52,31,34),'pine'),'OldDesk':(75,74.9,(-72,-68,12,49),'pine'),
           'OldLocker':(49,12,(-39,38),'steel'),'OldKitchen':(64,89,(-103,-98,38,41,97),'pine'),
           'OldBed':(5,98,(-74,-71,58),'pine')}
    if name in marks and lod<2:
        x,z,spots,region=marks[name]
        for i,y in enumerate(spots):
            pts=[(x+.035,y+a*(1+i%3),z+b) for a,b in ((0,0),(.7,-.65),(2,-.25),(1.2,.18),(.4,.36))]
            k.face(m,pts,(1,0,0),region,[(.25+.04*j,.42+.07*(j%2)) for j in range(5)])
    obj=k._object(m,name,(0,0,0))
    data=obj.data
    bpy.data.objects.remove(obj,do_unlink=True)
    return data
