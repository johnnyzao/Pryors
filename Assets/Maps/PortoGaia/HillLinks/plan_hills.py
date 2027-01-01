"""Fit masonry and ironwork to the named stair corridors. Metres until export."""
from collections import defaultdict
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as s

HERE = Path(__file__).resolve().parent
CITY = HERE.parent
OUTPUT = HERE.parents[3] / 'output/porto-hill-links'
LINKS = CITY / 'StreetLinks'
sys.path.insert(0, str(LINKS))
from plan_details import footprints, line, reservations, unpack
from plan_links import Layout, direction, normal, rect, yaw

FILE = HERE / 'hills.json.gz'
# Road index, segment, station at the centre, perpendicular offset, turn
# towards the uphill side, distance between rails / 2, runs, landing, edge.
STAIRS = {
    'CaminhoNovo': (8, 0, 27.27, 0, 0, 1.88, [5.92]*3, 1.64, 'iron'),
    'Barredo': (7, 0, 49.5, -1.46, 0, 1.43, [5.65, 6.35, 4.8], 1.36, 'west'),
    'Codecal': (9, 0, 43.1, 0, 0, 1.98, [6.8, 5.4], 1.48, 'east'),
    'CaminhoBend': (8, 1, 20.0, 0, -19, 1.32, [4.25, 4.1], 1.15, 'plain'),
    'BoaPassagem': (45, 0, 18.5, 0, 0, 1.62, [4.2, 4.6], 1.3, 'east'),
    'Bica': (44, 0, 48, .85, 0, 1.55, [6.8, 5.16, 5.4], 1.45, 'plain'),
    'Campanario': (46, 0, 47.9, -.28, 0, 1.53, [6.3], 0, 'iron'),
    'CampanarioTurn': (46, 1, 34, 0, 36, 1.31, [3.1, 3.2], 1.07, 'west'),
    'Guarda': (47, 0, 26.4, 0, 0, 1.74, [4.6, 4.15, 5.65], 1.4, 'iron'),
}

# On the steep cross slopes keep the central route intact. Split the
# protection along the low side so a walker can still turn onto the slope.
EDGES = {
    'BarredoRim': (7, 1, 28, -2.54, [6.6, 4.75], 3.85),
    'CodecalRim': (9, 1, 7.35, 2.67, [4.6, 5.8], 3.1),
    'Guindais': (10, 1, 61.2, 2.46, [6.20, 6.25, 3.4], 2.7),
    'BicaRim': (44, 1, 52, 2.75, [5.4, 6.16], 4.6),
    'GuardaRim': (47, 1, 21, -2.65, [6.8, 4.4, 5.24], 3.74),
}


def exclusions(city):
    existing, boxes = reservations(city)
    groups = unpack(LINKS / 'details.json.gz')
    service = json.loads((CITY / 'ServiceYards/yards.json').read_bytes())
    # Remove only the eight stair corridor buffers from StreetLinks. The reservation
    # of the entrances, moving traffic, crossings, districts and public walks stays.
    corridors = [line(r['p']).buffer(.5*r['w']+2.5) for r in city.roads if r['kind']=='stairs']
    lookup = {p.bounds: p for p in corridors}
    reserve = [p for p in city.protected.geometries if not (
        p.bounds in lookup and p.equals(lookup[p.bounds]))]
    assert len(city.protected.geometries)-len(reserve) == len(corridors) == 8
    reserve.extend(s.box(*b).buffer(3) for b in boxes)
    reserve.extend(line(r['walk']).buffer(1.14) for r in groups+service)
    reserve.extend(s.Point(*r['pose'][:2]).buffer(6) for r in service)
    reserve.extend(g.buffer(.9) for g in [*existing.geometries, *footprints(groups)])
    reserve.extend(g.buffer(1.6) for g in city.poly)
    for group in unpack(CITY / 'StreetActivity/activity.json.gz')['groups']:
        reserve.append(line(group['walk']).buffer(1.14))
        reserve.extend(s.Point(*part[1:3]).buffer(2.2) for part in group['parts'])
    for group in unpack(CITY / 'ShopFronts/fronts.json.gz') + unpack(CITY / 'Terraces/terraces.json.gz'):
        reserve.append(line(np.asarray(group['walk'])/100).buffer(1.14))
        if 'polygon' in group:
            reserve.append(s.Polygon(np.asarray(group['polygon'])/100).buffer(.8))
        for table in group.get('tables', []):
            reserve.append(s.Point(*np.array(table[0][1:3])/100).buffer(2.2))
    return s.STRtree(reserve)


class Site:
    def __init__(self, city, name, road, segment, station, offset, turn=0):
        self.city, self.name, self.road = city, name, road
        row = city.roads[road]
        assert row['kind'] == 'stairs'
        a,b = np.array(row['p'][segment:segment+2])
        t = direction(a,b)
        self.corridor = rect((a+b)/2, t, math.dist(a,b), 10)
        self.origin = a + station*t + offset*normal(t)
        angle = math.radians(turn)
        self.t = math.cos(angle)*t + math.sin(angle)*normal(t)
        self.n = normal(self.t)
        self.rows, self.walk, self.areas, self.steps = [], [], [], 0

    def point(self, x, y):
        return self.origin + x*self.t + y*self.n

    def floor(self, x, y):
        return float(self.city.floor.sample([self.point(x,y)])[0])

    def put(self, kind, x, y, z, w, d, h, pitch=0, roll=0, turn=0):
        assert min(w,d,h)>0
        pos = self.point(x,y)
        self.rows.append([kind,*pos,z,w,d,h,pitch,roll,yaw(self.t)+turn])
        if kind in ('Stone','Cap'):
            self.areas.append(rect(pos, self.t, w+.04, d+.03))

    def beam(self, kind, x, y, z, length, d, h, rise):
        self.put(kind,x+length/2,y,z+rise/2,math.hypot(length,rise),d,h,
                 math.degrees(math.atan2(rise,length)))

    def slab(self, x, length, z, side, slope):
        for y in np.linspace(-side+.12,side-.12,7):
            assert z+slope*y > self.floor(x+length,y)+.006, (self.name,x,y,z)
        roll = -math.degrees(math.atan(slope))
        self.put('Stone',x+length/2,0,z-.376,length,2*side-.21,.60,roll=roll)
        self.put('Cap',x+length/2-.012,0,z-.039,length+.001,2*side-.20,.078,roll=roll)
        self.walk.append([*self.point(x+length/2,0),z])

    def pillar(self, x, y, sill):
        put = self.put
        put('Stone',x,y,sill-.33,.375,.385,1.52)
        put('Cap',x,y,sill+.448,.43,.435,.076)
        put('Cap',x,y,sill+.512,.385,.39,.052)
        put('Iron',x,y,sill+.549,.148,.148,.026)
        put('Iron',x,y,sill+.798,.082,.082,.51)
        put('Iron',x,y,sill+1.018,.112,.112,.04)
        put('Iron',x,y,sill+1.072,.092,.092,.068)

    def edge(self, x, y, base, length, rise, style):
        # A capped cheek, a painted gallery rail or a solid rising parapet.
        solid = style == 'solid'
        stone_top = .78 if solid else .29
        self.beam('Stone',x,y,base+(stone_top-.62)/2,length,.268,stone_top+.57,rise)
        self.beam('Cap',x,y,base+stone_top,length,.313,.08,rise)
        self.beam('Iron',x,y,base+1.027,length,.065,.044,rise)
        if solid:
            for j in range(1,math.ceil(length/1.6)):
                u = j/math.ceil(length/1.6)
                self.put('Iron',x+length*u,y,base+rise*u+.91,.047,.047,.21)
            return
        if style=='plain':
            for h in (.48,.73):
                self.beam('Iron',x,y,base+h,length,.034,.036,rise)
            count = math.ceil(length/1.05)
        else:
            self.beam('Iron',x,y,base+.448,length,.033,.031,rise)
            self.beam('Iron',x,y,base+.984,length,.038,.034,rise)
            count = 3*round(length/.495)
        for j in range(1,count):
            u,z = x+length*j/count,base+rise*j/count
            heavy = style=='plain' or j%9==0
            size = .052 if heavy else .017
            self.put('Iron',u,y,z+.665,size,size,.695)
            if heavy:
                self.put('Iron',u,y,z+.378,.088,.088,.11)
                self.put('Iron',u,y,z+.92,.081,.081,.067)
            elif j%2==0:
                self.put('Iron',u,y,z+.73,.045,.032,.045,pitch=45)

    def planter(self, x, y, length, width, reverse=False, top=None):
        if top is None:
            top = max(self.floor(x+u*length/2,y+v*width/2) for u in (-1,1) for v in (-1,1))+.36
        for sign in (-1,1):
            for u,v,w,d in [(x,y+sign*(width-.16)/2,length,.16),
                            (x+sign*(length-.16)/2,y,.16,width-.32)]:
                self.put('Stone',u,v,top-.69,w,d,1.38)
                self.put('Cap',u,v,top+.035,w+.03,d+.03,.07)
        self.put('Earth',x,y,top-.17,length-.32,width-.32,.205)
        for j,scale in enumerate((.68,.78,.62)):
            leaf = 'Shrub' if (j==1) != reverse else 'Rosemary'
            self.put(leaf,x+length*(j-1)*.245,y+.07*(1-2*(j%2)),top-.094,
                     scale,scale,scale,turn=67+j*83)

    def lamp(self, x, y):
        z = self.floor(x,y)
        self.put('Stone',x,y,z-.39,.61,.62,1.29)
        self.put('Cap',x,y,z+.288,.665,.665,.085)
        self.put('StreetLamp',x,y,z+.325,1,1,1,turn=90 if y<0 else -90)

    def pose(self, x, y, turn, pitch):
        a,b = self.point(x,y)
        self.camera = [a*100,b*100,self.floor(x,y)*100,yaw(self.t)+turn,pitch]

    def stair(self, side, runs, landing, style):
        half = (sum(runs)+(len(runs)-1)*landing)/2
        cross = (self.floor(0,side)-self.floor(0,-side))/(2*side)
        if self.name == 'CaminhoNovo':
            cross = -math.tan(math.radians(2.5))
        assert abs(cross)<.075, (self.name,cross)

        def level(x):
            return max(self.floor(x,y)-y*cross for y in (-side,0,side))+.026
        x = -half
        self.walk.append([*self.point(x-.67,0),self.floor(x-.67,0)])
        low = level(x)
        assert low-self.floor(x,0)<.065,(self.name,low-self.floor(x,0))
        for i,length in enumerate(runs):
            pause = landing if i+1<len(runs) else 0
            high = level(x+length+pause)
            count = max(3,round((high-low)/.153))
            if self.name=='CaminhoNovo':
                count = [10,10,9][i]
            assert .115 <= (high-low)/count <= .174 and length/count>.34,(self.name,i,count)
            for j in range(count):
                self.slab(x+length*j/count,length/count,low+(high-low)*(j+1)/count,side,cross)
            self.steps += count
            if pause:
                self.slab(x+length,pause,high,side,cross)
            for y in (-side,side):
                edge = ('solid' if (style=='west' and y<0) or (style=='east' and y>0)
                        else 'plain' if style=='plain' else 'iron')
                base = low+cross*y
                self.edge(x,y,base,length,high-low,edge)
                self.pillar(x,y,base)
                self.pillar(x+length,y,high+cross*y)
                if pause:
                    self.edge(x+length,y,high+cross*y,pause,0,edge)
            x,low = x+length+pause,high
        assert low-self.floor(half,0)<.065,(self.name,low-self.floor(half,0))
        self.walk.append([*self.point(half+.67,0),self.floor(half+.67,0)])
        if self.name=='CaminhoNovo':
            for x,y,l,w,r,z in [(-9.2,2.824,2.58,1.47,False,24.835),
                                 (-4.26,-2.89,2.72,1.58,True,26.024),
                                 (4.25,2.688,2.36,1.20,False,27.487),
                                 (8.99,-2.93,2.94,1.68,True,28.865)]:
                self.planter(x,y,l,w,r,z)
            self.lamp(-half,-2.65)
            self.lamp(half,2.65)
            self.pose(-half-4.50,-1.7,-57-yaw(self.t),0)
        else:
            if self.name in ('Barredo','Bica','Codecal','Guarda'):
                sign = -1 if self.name in ('Barredo','Guarda') else 1
                self.planter(-half+1.45,sign*(side+.94),2.7,1.42,sign<0)
                self.lamp(half,-sign*(side+.72))
                if self.name in ('Bica','Guarda'):
                    self.planter(1,sign*(side+.91) if self.name=="Bica" else -sign*(side+.91),2.54,1.34)
            elif self.name=='BoaPassagem':
                self.planter(.78,side+1,2.55,1.4)
            self.pose(-half-3.85,-.97,6,-3)

    def rim(self, side, runs, interval):
        x = 0
        for i,length in enumerate(runs):
            low,high = self.floor(x,0),self.floor(x+length,0)
            style = ('solid','iron','plain')[(i+self.road)%3]
            self.edge(x,0,low,length,high-low,style)
            self.pillar(x,0,low)
            self.pillar(x+length,0,high)
            if i==(self.road%2):
                self.planter(x+length*.48,math.copysign(.935,side),2.5,1.44,i==1)
            x += length+interval
        for u in np.linspace(-1,x-interval+1,24):
            self.walk.append([*self.point(u,-side),self.floor(u,-side)])
        sign = math.copysign(1,side)
        self.pose(-2.2,-side-sign*.9,sign*26,-9)

    def finish(self, reserve):
        area = s.union_all(self.areas)
        assert self.corridor.covers(area), ('corridor',self.name)
        collisions = reserve.query(area,predicate='intersects')
        assert len(collisions)==0, (self.name,'reservations',collisions)
        assert self.city.houses.query(s.Point(*np.array(self.camera[:2])/100),predicate='dwithin',distance=.9).size==0
        # Probe each occupied metre in the editor. Tile the bounds in local space
        # so the test follows the same steep ground as the rail and the treads.
        uv = (s.get_coordinates(area)-self.origin)@np.column_stack((self.t,self.n))
        lo,hi = uv.min(axis=0),uv.max(axis=0)
        nx,ny = np.ceil((hi-lo)/.98).astype(int)
        w,d = (hi-lo)/(nx,ny)
        probes = []
        for x in lo[0]+w*(.5+np.arange(nx)):
            for y in lo[1]+d*(.5+np.arange(ny)):
                point = self.point(x,y)
                if rect(point,self.t,w,d).intersects(area):
                    probes.append([*point,self.floor(x,y),w,d,yaw(self.t)])
        return dict(id=self.name,road=self.road,steps=self.steps,parts=self.rows,walk=self.walk,
                    probes=probes,pose=self.camera),area


def bake():
    city = Layout()
    protected = exclusions(city)
    groups,areas = [],[]
    for name,args in [*STAIRS.items(),*EDGES.items()]:
        if name in STAIRS:
            site = Site(city,name,*args[:5])
            site.stair(*args[5:])
        else:
            site = Site(city,name,*args[:4])
            site.rim(*args[3:])
        group,area = site.finish(protected)
        assert all(area.distance(a)>2.0 for a in areas)
        areas.append(area)
        groups.append(group)
    return groups


def save(groups, check):
    def rounded(value):
        if isinstance(value,dict):
            return {k:rounded(v) for k,v in value.items()}
        if isinstance(value,list):
            return list(map(rounded,value))
        return round(float(value),6) if isinstance(value,(np.floating,float)) else value
    plan = json.dumps(rounded(groups),separators=(',',':')).encode()
    if check:
        assert plan==gzip.decompress(FILE.read_bytes())
    else:
        FILE.write_bytes(gzip.compress(plan,mtime=0))
    OUTPUT.mkdir(exist_ok=True,parents=True)
    (OUTPUT/'ids.json').write_text(json.dumps([g['id'] for g in groups]))
    (OUTPUT/'poses.txt').write_text(''.join(
        'X={:.3f} Y={:.3f} Z={:.3f} Yaw={:.3f} Pitch={:.3f}\n'.format(*g['pose']) for g in groups))
    print(len(groups),'links',sum(g['steps'] for g in groups),'steps',
          sum(len(g['parts']) for g in groups),'instances')


if __name__=='__main__':
    save(bake(),'--check' in sys.argv)
