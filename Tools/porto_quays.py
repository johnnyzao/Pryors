"""Street 06 quay sockets. Coordinates are metres, increasing inland on both banks."""
from math import hypot, atan2, degrees
from struct import Struct
if __package__:
    from .porto_joints import split, smooth
else:
    from porto_joints import split, smooth

END = 128
TRI = Struct('<9f')


def corners(bank, side):
    # The two tangents follow the actual kerb, including the quay's small bend.
    slope = .086 if side > 0 else -.074
    yield 8,END,1,0
    yield 8,END+.65,1,0
    for i in range(-1, 21):
        t = max(i, 0)/20
        x = 8+6*t*t
        y = 137.16+slope*x-6*(1-t)**2 if i>=0 else END+1
        dx, dy = t, 1-t+slope*t
        norm = hypot(dx,dy)
        yield x,y,dy/norm,-dx/norm
    yield 22,139.06 if side>0 else 135.537,0,-1


def rail(bank,side):
    return [(9.84,128), (12,128.4 if side<0 else 130),
            (22,(133.58 if bank>0 else 132.6) if side>0 else (129.58 if bank>0 else 128.6))]


def returns(bank):
    for side in (-1,1):
        path = rail(bank,side)
        for x,y in path:
            yield 'Granite',side*x,bank*y,4.62,.48,.48,1.34,0,0,True
        for (x,y),(u,v) in zip(path,path[1:]):
            yield 'Iron',side*(x+u)/2,bank*(y+v)/2,4.59,hypot(u-x,v-y),.32,1.18,degrees(atan2(bank*(v-y),side*(u-x))),0,True


class Quay:
    def __init__(self,bank):
        self.bank = bank

    def trim(self,blocks):
        bank = self.bank
        out = [bytearray() for _ in blocks]

        def face(slot,a,b,c):
            area = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(area)>1e-8:
                out[slot].extend(TRI.pack(*a,*(b+c if area<0 else c+b)))

        for k,block in enumerate(blocks):
            view = memoryview(block)
            for i,f in enumerate(TRI.iter_unpack(block)):
                if (min(f[::3])>=22 or max(f[::3])<=-22 or min(f[2::3])>7 or
                    max(f[1::3]) < 140*bank-30 or min(f[1::3]) > 140*bank+30):
                    out[k].extend(view[i*36:i*36+36])
                    continue
                polys = [[(x,bank*y,z) for x,y,z in zip(f[::3],f[1::3],f[2::3])]]
                for axis,value in ((0,-22),(0,22),(1,154)):
                    polys = [r for p in polys for r in split(p,axis,value)]
                for poly in polys:
                    x,y,_ = [sum(col)/len(poly) for col in zip(*poly)]
                    if abs(x)<22 and 100<y<154:
                        continue
                    points = [(a,bank*b,c+.065*smooth((22-abs(a))/8)*smooth((158-b)/4))
                              for a,b,c in poly]
                    for j in range(2,len(points)):
                        face(k,points[0],points[j-1],points[j])

        def quad(k,a,b,c,d):
            face(k,a,b,c)
            face(k,a,c,d)

        def stripe(x,y,w,h):
            def pt(a,b):
                return a,bank*b,4.0015
            quad(3,pt(x,y),pt(x+w,y),pt(x+w,y+h),pt(x,y+h))

        for side in (-1,1):
            def point(a,b,h=0):
                return side*a,bank*b,4+h
            prev = None
            pivot = point(0,154)
            walk = point(12,131.7)
            for x,y,n,m in corners(bank,side):
                lip = .09*max(smooth((131-y)/3),smooth((y-134)/1.4))
                blend = smooth((y-END-.65)/1.8)
                edge = point(x-.08*(1-blend),y)
                top = point(x+.32*n*blend-.005*(1-blend),y+.32*m,lip)
                back = point(x+1.32*n,y+1.32*m,.09*smooth((130-y)/2))
                offset = .32+.215*smooth((x-8)/6)
                row = [edge,top,back,point(x-n*(offset-.06),y-m*(offset-.06),.0015),
                       point(x-n*(offset+.06),y-m*(offset+.06),.0015)]
                if prev:
                    face(0,pivot,prev[0],edge)
                    for k,j in [(2,0),(1,1),(3,3)]:
                        if k!=3 or y<131 or prev[0][1]*bank>=134:
                            quad(k,prev[j],prev[j+1],row[j+1],row[j])
                    face(1,walk,prev[2],back)
                else:
                    face(0,pivot,point(0,END),edge)
                    face(1,walk,point(10,END,.09),back)
                prev = row
            face(0,pivot,edge,point(22,154))
            path = [point(10,END,.09),point(22,126 if side<0 else 129),back]
            for a,b in zip(path,path[1:]):
                face(1,walk,a,b)
        for x in range(-7,8):
            stripe(x-.24,131,.48,3)
        for i in range(7):
            stripe(bank*(i+.64)-.34,129.45,.68,.38)
        return out


def side_street(joint,blocks):
    """Rebuild only the bank socket. Preserve the measured outer and uphill profiles."""
    bank = 1 if joint.y>0 else -1
    ramp = joint.road['kind']=='link'
    start = -3 if ramp else 0
    half = joint.half
    out = [bytearray() for _ in blocks]
    borders = {-1:[],1:[],0:[]}

    def face(slot,a,b,c):
        f = TRI.pack(*(a+b+c))
        x,y,_,u,v,_,r,s,_ = TRI.unpack(f)
        area = (u-x)*(s-y)-(r-x)*(v-y)
        if abs(area)>1e-8:
            out[slot].extend(f if area<0 else TRI.pack(*(a+c+b)))

    def quad(k,a,b,c,d):
        face(k,a,b,c)
        face(k,a,c,d)

    for k,block in enumerate(blocks):
        view = memoryview(block)
        for i,f in enumerate(TRI.iter_unpack(block)):
            if (max(f[::3])<joint.x-14 or min(f[::3])>joint.x+14 or
                max(f[1::3])<joint.y-16 or min(f[1::3])>joint.y+16 or
                min(f[2::3])>joint.z+4 or max(f[2::3])<joint.z-4):
                out[k].extend(view[i*36:i*36+36])
                continue
            polys = [[(x-joint.x,bank*(y-joint.y),z-joint.z)
                      for x,y,z in zip(f[::3],f[1::3],f[2::3])]]
            for axis,v in ((0,-14),(0,14),(1,12),(1,start)):
                polys = [r for p in polys for r in split(p,axis,v)]
            for poly in polys:
                x,y,_ = [sum(col)/len(poly) for col in zip(*poly)]
                if abs(x)<14 and start<y<12:
                    if k<3:
                        for a,b,h in poly:
                            if abs(abs(a)-14)<1e-5:
                                borders[1 if a>0 else -1].append((b,h))
                            if abs(b-12)<1e-5:
                                borders[0].append((a,h))
                    continue
                points = [(joint.x+a,joint.y+bank*b,joint.z+h) for a,b,h in poly]
                for n in range(2,len(points)):
                    face(k,points[0],points[n-1],points[n])

    def sample(key,v):
        items = borders[key]
        if v<=items[0][0]:
            return items[0][1]
        for (x,a),(y,b) in zip(items,items[1:]):
            if x<v<=y:
                return a+(b-a)*(v-x)/(y-x)
        return items[-1][1]

    for key in borders:
        borders[key] = sorted(set(borders[key]))
    for side in (-1,1):
        end = (8.928 if side<0 else 3.373) if ramp else (8.279 if side<0 else 9.653)

        def pt(x,y,lip=0,paint=0):
            h = joint.height(-y) if ramp else 0
            h += lip
            if ramp and y>4:
                # Match both the old uphill crossfall and its tangent. Never fan
                # across the two sides at different longitudinal stations.
                t = (y-4)/8
                a = sample(0,side*x)-.635
                h = .635+a*smooth(t)+8*t*(1-t)*(.135*(1-t)-.11*t)+lip
            elif not ramp:
                # A shallow crown clears the existing Infante stone bedding.
                h += .004*smooth(y/1.5)*smooth((8-y)/3)
                h += (sample(0,side*x)-h)*smooth((y-7)/5)
            if x>half:
                h += (sample(side,y)-h)*smooth((x-half)/(14-half))*max(smooth((y-start)/3),smooth((x-10)/4))
            return joint.x+side*x,joint.y+bank*y,joint.z+h+paint

        radius = min(5,end-start-1)
        rows = [(half,start+(end-radius-start)*i/10,1,0) for i in range(10)]
        for i in range(21):
            t = i/20
            n = hypot(t,1-t)
            rows.append((half+(14-half)*t*t,end-radius*(1-t)**2,(1-t)/n,-t/n))
        last = None
        for x,y,n,m in rows:
            lip = .15-.06*smooth((y-start)/3)
            offset = (.29 if ramp else .264)+.25*(1-n)
            bevel = 0 if ramp else smooth((2-y)/1.7)
            row = [pt(0,y),pt(min(half,x-.08*bevel),y),pt(x-.08*bevel,y),
                   pt(min(14,x+.32*n*(1-bevel)-.005*bevel),y+.32*m,lip),
                   pt(min(14,x+1.32*n),y+1.32*m,.15*smooth(1-(y-start)/3)),
                   pt(x-n*(offset-.06),y-m*(offset-.06),paint=.009 if ramp else .0015),
                   pt(x-n*(offset+.06),y-m*(offset+.06),paint=.009 if ramp else .0015)]
            if last:
                for k,i in [(0,0),(0,1),(2,2),(1,3),(3,5)]:
                    if ramp and i==0:
                        continue
                    quad(k,last[i],last[i+1],row[i+1],row[i])
                if last[0][1]==joint.y+bank*start:
                    face(1,pt(10,start,.15),last[4],row[4])
                    face(1,pt(14,start),pt(10,start,.15),row[4])
                else:
                    face(1,pt(14,start),last[4],row[4])
            last = row
        if ramp:
            # Shared sampling on the centre line prevents a short diagonal ridge.
            for i in range(15):
                x = i/2
                for j in range(-6,24):
                    y = j/2
                    quad(0,pt(x,y),pt(x+.5,y),pt(x+.5,y+.5),pt(x,y+.5))
        xs = [half, *range(8,15)] if ramp else list(range(15))
        for x,u in zip(xs,xs[1:]):
            for j in range(10):
                a,b = end+(12-end)*j/10,end+(12-end)*(j+1)/10
                quad(0,pt(x,a),pt(u,a),pt(u,b),pt(x,b))
    return out
