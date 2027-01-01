"""Street 06 bridge mouths in metres. Keep the street origin and the deck datum."""
from collections import defaultdict
from math import atan2, degrees, hypot, dist
from pathlib import Path
import json
import struct

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
BRIDGE = '/Game/Pryors/Environments/PortoBridge/M_Bridge_'
TRIAL = '/Game/Developers/PortoJoints/PortoGaia'


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def split(poly, axis, value):
    """Split once, sharing the intersection vertices on both halves."""
    halves = [], []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        halves[a[axis] >= value].append(a)
        if min(a[axis], b[axis]) < value < max(a[axis], b[axis]):
            t = (value-a[axis])/(b[axis]-a[axis])
            q = tuple(u+(v-u)*t for u,v in zip(a,b))
            for half in halves:
                half.append(q)
        elif a[axis] == value and any(v[axis] < value for v in poly):
            halves[0].append(a)
    return [h for h in halves if len(h) >= 3]


class Joint:
    def __init__(self, road, half, start=0):
        self.road, self.half, self.start = road, half, start
        self.outer = road['kind']=='access'
        self.edge = road['w']/2
        (x,y),(u,v) = road['p']
        self.length = hypot(u-x,v-y)
        self.c, self.s = (u-x)/self.length, (v-y)/self.length
        self.x, self.y, self.z = x, y, road['z']
        self.yaw = degrees(atan2(self.s,self.c))

    def local(self,x,y,z):
        x,y = x-self.x,y-self.y
        return x*self.c+y*self.s, y*self.c-x*self.s, z-self.z

    def point(self,d,l,h):
        return self.x+self.c*d-self.s*l,self.y+self.s*d+self.c*l,self.z+h

    def width(self,d):
        return self.half + (9.6-self.half)*smooth((d-self.start+16)/16)

    def approach(self,d,l,h):
        if not self.outer or self.start:
            a = abs(l)
            lip = .09*min(1.,max(0.,(a-self.half)/.32))
            blend = smooth((d-self.start+8)/8)*smooth(self.edge+1-a)*smooth((self.start+4-d)/4)
            return d,l,h+(lip-h)*blend
        t = smooth((d-self.start+16)/16)
        a = abs(l)
        # Preserve the width of the stone lip and the outer edge of the bank.
        limit = 12.6 if self.half<12 else 15.
        fade = smooth((4-d)/4)
        weight = min(a/self.half,1.,max(0.,(limit-a)/(limit-self.half-.32)))
        offset = (self.half-9.6)*weight*t*fade
        lip = .09*min(1.,max(0.,(a-self.half)/.32))
        h += (lip-h)*smooth((d-self.start+16)/8)*min(1.,max(0.,(limit-a)/.35))*fade
        return d,l-offset*(1 if l>0 else -1),h

    def trim(self, blocks):
        """Keep triangles outside the local strip byte-for-byte identical."""
        if self.road['kind']=='lower':
            from porto_quays import Quay
            return Quay(1 if self.y>0 else -1).trim(blocks)
        result = [bytearray() for _ in blocks]
        pack = struct.Struct('<9f')
        for slot, block in enumerate(blocks):
            view = memoryview(block)
            for i, face in enumerate(pack.iter_unpack(block)):
                if (max(face[::3]) < self.x-42 or min(face[::3]) > self.x+42 or
                    max(face[1::3]) < self.y-42 or min(face[1::3]) > self.y+42):
                    result[slot].extend(view[i*36:i*36+36])
                    continue
                tri = [self.local(*face[j:j+3]) for j in (0,3,6)]
                if (max(q[0] for q in tri) <= self.start-16 or min(q[0] for q in tri) >= self.start+24
                    or min(q[1] for q in tri) >= 16 or max(q[1] for q in tri) <= -16
                    or min(abs(q[2]) for q in tri)>2):
                    result[slot].extend(view[i*36:i*36+36])
                    continue
                polys = [tri]
                for d in (*range(self.start-16,self.start+5,2),self.start+24):
                    polys = [piece for poly in polys for piece in split(poly,0,d)]
                for poly in polys:
                    d = sum(q[0] for q in poly)/len(poly)
                    active = self.start-16 <= d < self.start+24
                    items = [poly]
                    if active:
                        limits = {16,15,self.edge,self.half+.32,self.half,0}
                        if self.outer and not self.start:
                            limit = 12.6 if self.half<12 else 15.
                            limits.update((limit,limit-.35))
                        for edge in sorted(limits | {-v for v in limits}):
                            items = [piece for item in items for piece in split(item,1,edge)]
                    for item in items:
                        mapped = [self.approach(*q) for q in item] if active else item
                        cap = active and d >= self.start
                        pieces = [mapped]
                        if cap:
                            for edge in (-self.edge,self.edge):
                                pieces = [piece for a in pieces for piece in split(a,1,edge)]
                        for piece in pieces:
                            side = abs(sum(q[1] for q in piece)/len(piece))
                            if cap and side < self.edge:
                                continue
                            dest = 1 if cap and side < 14 and self.outer else slot
                            if self.start and self.start-5 < d < self.start and side < self.edge:
                                dest = 0 if side < self.half else 2 if side < self.half+.32 else 1
                            a,*rest = [self.point(*q) for q in piece]
                            for b,c in zip(rest,rest[1:]):
                                raw = pack.pack(*a,*b,*c)
                                x,y,_,u,v,_,r,s,_ = pack.unpack(raw)
                                if (u-x)*(s-y)-(r-x)*(v-y) < -1e-8:
                                    result[dest].extend(raw)
        return result

    def surface(self):
        batches = defaultdict(list)
        def quad(material,a,b,c,d):
            batches[material].extend(self.point(*q) for q in (a,b,c,a,c,d))
        start,end = self.start,self.length
        def strip(mat,lo,hi,h,k):
            quad(mat,(start,lo,h),(start,hi,k),(end,hi,k),(end,lo,h))
        strip('Road',-9.6,9.6,0,0)
        strip('Setts',-12,-9.92,.09,.09)
        strip('Granite',-9.92,-9.6,.09,0)
        strip('Granite',9.6,9.92,0,.09)
        strip('Setts',9.92,12,.09,.09)
        strip('Granite',-12,-12,-1,.09)
        strip('Granite',12,12,.09,-1)
        strip('Granite',12,-12,-1,-1)
        quad('Granite',(end,-12,-1),(end,-12,0),(end,12,0),(end,12,-1))
        return batches

    def boxes(self):
        def box(mat,d,l,h,length,width,height,solid=True):
            return mat,solid,(*self.point(d,l,h),length,width,height,self.yaw,0)
        end = self.length
        for sign in (-1,1):
            for d in range(self.start-4 if self.start else -8,self.start):
                a = sign*(9.06+(self.width(d)-9.6)*(1-.54/self.half))
                b = sign*(9.06+(self.width(d+1)-9.6)*(1-.54/self.half))
                yield 'White',False,(*self.point(d+.5,(a+b)/2,.003),hypot(1,b-a),.12,.006,
                                     self.yaw+degrees(atan2(b-a,1)),0)
            wall = 12 if self.start else 0
            yield box('Iron',(wall+end)/2,sign*11.84,.59,end-wall,.32,1.18)
            for d in (wall+.20,end-.20):
                yield box('Granite',d,sign*11.78,.18,.46,.48,2.36,False)
            yield box('White',(self.start+end)/2,sign*9.06,.003,end-self.start,.12,.006,False)
        for d in range(20,int(end),35):
            yield box('Granite',d,0,(-self.z-6)/2,3,14,self.z+4)
        for d in range(self.start-5,int(end)-40,9):
            yield box('White',d,0,.003,3,.14,.006,False)
        yield box('White',end-25,0,.012,.45,19.2,.02,False)


class Infante(Joint):
    """Replace the raised crossing over the old transverse kerb at both ends."""
    def __init__(self, bank):
        super().__init__(dict(kind='infante',w=14,z=4,
                              p=[(400,bank*148.13),(400,0)]),7,-12)

    def approach(self,d,l,h):
        return d,l,h

    def trim(self, blocks):
        from porto_quays import side_street
        return side_street(self,blocks)


class Link(Joint):
    """Blend the steep cross street over the buried end of the Arrabida link."""
    def __init__(self, bank, station, elevation):
        super().__init__(dict(kind='link',w=15,z=elevation,
                              p=[(-485.8,bank*station),(-485.8,0)]),7.5,-4)

    def height(self,d):
        # Match the first convex hull at the start of the divider.
        end = .0062 if self.y<0 else .0033
        if d <= -4:
            return .635-.135*(d+4)
        t = min(1.,(d+4)/7)
        return end+(.635-end)*(1-smooth(t))-.135*7*t*(1-t)**2

    def approach(self,d,l,h):
        weight = smooth((d+10)/6)*smooth((10-abs(l))/2.5)*smooth((4-d)/2)
        return d,l,h+(self.height(d)-h)*weight

    def trim(self, blocks):
        from porto_quays import side_street
        return side_street(self,blocks)


def access(plan):
    from porto_north import NORTH
    for road in plan['access']:
        origin = road['p'][0]
        if tuple(origin)==NORTH:
            yield Joint(road,9.6,9)
        else:
            street, = [r for r in plan['roads'] if origin in (r['p'][0],r['p'][-1])]
            yield Joint(road,street['w']*.32)


def landings(plan):
    for road in plan['roads']:
        if road['kind'] in ('upper','lower'):
            for points in (road['p'],road['p'][::-1]):
                ends = [points[0],points[-1]]
                if road['kind']=='lower':
                    from porto_quays import END
                    ends = [(x,END if y>0 else -END) for x,y in ends]
                yield Joint(dict(road,p=ends),road['w']*.4)
    yield Link(-1,386,34.37)
    yield Link(1,416,37.75)
    yield Infante(-1)
    yield Infante(1)


def legacy(joint):
    from porto_north import deck, edges
    yield from deck(joint.road)
    yield from edges(joint.road)
    for d in range(20,int(joint.length),35):
        yield ('shade',*joint.point(d,0,(-joint.z-6)/2),3,14,joint.z+4,joint.yaw)
    yield ('ivory',*joint.point(joint.length-25,0,.012),.45,19.2,.02,joint.yaw)


def remove_originals(b, joints):
    expected = [piece for joint in joints for piece in legacy(joint)]
    removals = defaultdict(list)
    for actor in b.actors.get_all_level_actors():
        label = actor.get_actor_label().split()
        # Facade installation separated the east walks from the house instances.
        if label[:2]==['Access','kerb']:
            label = ['Porto','pearl','','']
        if len(label)!=4 or label[0]!='Porto' or label[1] not in ('shade','ink','pearl','ivory','shale'):
            continue
        comp = actor.get_editor_property('pieces')
        for i in range(comp.get_instance_count()):
            tr = comp.get_instance_transform(i,world_space=True)
            v,s = tr.translation,tr.scale3d
            if abs(s.y-14)>.001 and label[1]=='shade':
                continue
            for piece in expected:
                if label[1]==piece[0] and dist((s.x,s.y,s.z),piece[4:7])<.001 and dist((v.x/100,v.y/100,v.z/100),piece[1:4])<.001:
                    removals[actor].append(i)
                    expected.remove(piece)
                    break
    if expected:
        raise RuntimeError(f'Original bridge geometry changed: {expected}')
    for actor,indices in removals.items():
        comp = actor.get_editor_property('pieces')
        if len(indices)==comp.get_instance_count():
            assert b.actors.destroy_actor(actor)
        else:
            actor.modify()
            comp.modify()
            for i in reversed(indices):
                assert comp.remove_instance(i)


def assemble(b, joints):
    groups = defaultdict(list)
    for joint in joints:
        batches = joint.surface()
        mesh = b.ue.DynamicMesh()
        for index,vertices in enumerate(batches.values()):
            b.merge(mesh,vertices,index)
        name = 'PortoAccess'+str(round(joint.x+1000))
        b.save(name,mesh,None,True,tuple(BRIDGE+k if k=='Granite' else k for k in batches))
        for mat,solid,coords in joint.boxes():
            groups[mat,solid].append(b.transform(*coords))
    cube = b.load('/Engine/BasicShapes/Cube')
    for (mat,solid),items in groups.items():
        b.group('Porto access '+mat+('' if solid else ' detail'),cube,b.load(BRIDGE+mat),items,
                solid_block=solid,shadow=solid,extra=['PortoAccess'])


def install(trial=True, approaches_only=False):
    import sys
    import shutil
    sys.path.insert(0,str(ROOT/'Tools'))
    import build_porto_gaia as b
    import porto_river
    u = b.ue
    u.SystemLibrary.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    ed = u.EditorLoadingAndSavingUtils
    level = ROOT/'Content/Pryors/Maps/PortoGaia.umap'
    stamp = level.stat().st_mtime_ns
    target = TRIAL if trial else b.MAP
    if not trial:
        backup = ROOT/'output/pontes-porto'/f'PortoGaia-{stamp}.umap'
        backup.parent.mkdir(parents=True,exist_ok=True)
        if not backup.exists():
            shutil.copy2(level,backup)
        assert backup.read_bytes()==level.read_bytes()
    world = ed.load_map(b.MAP)
    if trial:
        assert world and ed.save_map(world,TRIAL)
        world = ed.load_map(TRIAL)
        b.ART = TRIAL.rsplit('/',1)[0]+'/'
    assert world.get_path_name().startswith(target+'.')
    plan = json.loads((RIVER/'layout.json').read_text('utf8'))
    joints = list(access(plan))
    if not approaches_only:
        remove_originals(b,joints)
    else:
        assert sum(a.get_actor_label().startswith('PortoAccess') for a in b.actors.get_all_level_actors())==6
    old = {'Porto20_'+side+part for side in ('North','South') for part in ('Entry','Apron','Exit')}
    actors = {a.get_actor_label():a for a in b.actors.get_all_level_actors()}
    if old.intersection(actors):
        assert old.issubset(actors)
        for key in old:
            assert b.actors.destroy_actor(actors[key])
        for side in ('North','South'):
            for i in range(6):
                mark = actors['Porto20_'+side+'Yield'+str(i)]
                mark.modify()
                loc = mark.get_actor_location()
                loc.z = 400.85
                mark.set_actor_location(loc,False,False)
    porto_river.streets(vars(b),False,joints+list(landings(plan)))
    folder = b.ART if trial else b.ART+'Quays/'
    changed = []
    for actor in b.actors.get_all_level_actors():
        name = actor.get_actor_label()
        if name in ('RiverGround1','RiverGround2'):
            actor.modify()
            actor.static_mesh_component.modify()
            assert actor.static_mesh_component.set_static_mesh(b.load(folder+'SM_'+name))
            changed.append(name)
    assert sorted(changed)==['RiverGround1','RiverGround2']
    if not approaches_only:
        assemble(b,joints)
    b.actors.select_nothing()
    if not trial:
        if level.read_bytes()!=backup.read_bytes() or level.stat().st_mtime_ns!=stamp:
            raise RuntimeError('Porto changed during preparation. Reload the latest map.')
    assert ed.save_map(world,target)
    world = ed.load_map(target)
    assert world.get_path_name().startswith(target+'.')
    u.log('PORTO_JOINTS saved '+target)


if __name__=='__main__':
    import unreal
    install('-PortoJointsInstall' not in unreal.SystemLibrary.get_command_line())
