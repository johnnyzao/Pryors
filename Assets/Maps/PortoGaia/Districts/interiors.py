"""Map-owned indoor locations. All local layout coordinates are in metres."""
import json
import math
from pathlib import Path
import unreal as ue
from placement import tagged, v, TRACE, ACT
from plan import offset

ROOT = Path(__file__).resolve().parent
TAG = 'PortoDistrictMarkers'
FLOORS = {5:'StationHall',22:'CasaDaMusica/Detail',23:'Stadium/Grand'}
LABELS = {5:'SaoBento',10:'Market',11:'Bookshop',18:'BeiraRio',22:'CasaDaMusica',23:'Stadium'}


def plans():
    data = {int(k):r for k,r in json.loads((ROOT/'stock.json').read_bytes()).items()}
    assert set(data)=={10,11,18}
    data[11] = json.loads((ROOT.parent/'LiteraryDetail/BookshopHall/interior.json').read_bytes())
    for key,folder in FLOORS.items():
        data[key] = json.loads((ROOT.parent/folder/'interior.json').read_bytes())
        assert len(data[key]['routes'])>=2
    return data


def pose(site):
    name=f'Porto{site:02}_{LABELS[site]}'
    owner, = [a for a in tagged(f'Porto{site:02}') if a.get_actor_label()==name]
    p=owner.get_actor_location()
    scale=owner.get_actor_scale3d()
    yaw=owner.get_actor_rotation().yaw
    def point(local):
        a,b,c=local[:3]
        return p+v(*offset(yaw,a*scale.x,b*scale.y),c*scale.z)
    return point,yaw


def floor(world,p,up=20,down=20):
    hit=ue.SystemLibrary.line_trace_single(world,p+ue.Vector(0,0,up),p-ue.Vector(0,0,down),*TRACE)
    return hit.to_tuple()[5].z if hit else None


def suitable(world,p,yaw):
    z=floor(world,p)
    if z is None or abs(z-p.z)>19:
        return None
    rot=ue.Rotator(yaw=yaw)
    base=ue.Vector(p.x,p.y,z)
    for x in (-36,36):
        for y in (-62,62):
            h=floor(world,base+ue.Vector(*offset(yaw,x,y),0),2,2)
            if h is None or abs(h-z)>1.:
                return None
    probe=base+ue.Vector(0,0,61)
    if ue.SystemLibrary.box_trace_single(world,probe,probe+ue.Vector(0,0,.1),ue.Vector(46,74,59),rot,*TRACE):
        return None
    for side in (-108,108):
        spot=base+ue.Vector(*offset(yaw,side,0),0)
        h=floor(world,spot,12,30)
        if h is None:
            continue
        a=ue.Vector(spot.x,spot.y,h+99)
        if not ue.SystemLibrary.capsule_trace_single(world,a,a+ue.Vector(0,0,.1),42,96,*TRACE):
            return base
    return None


def rows(world,data):
    for site,spec in sorted(data.items()):
        point,yaw=pose(site)
        used=[]
        for i,local in enumerate(spec['loot']):
            p=point(local)
            angle=yaw+(local[3] if len(local)>3 else 0)
            for delta in (0,90):
                base=suitable(world,p,angle+delta)
                if base is not None:
                    assert all((base-q).length()>60 for q in used)
                    used.append(base)
                    yield f'Porto stock {site:02} {i}', ['PortoLandmarkLoot',f'PortoStock{site:02}'],base,angle+delta
                    break
            else:
                ue.log_warning(f'LANDMARKS stock rejected {site} {i} {p}')
        assert len(used)>=3,(site,used)
        p=point(spec['mission'])
        h=floor(world,p)
        assert h is not None and abs(p.z-h)<20,(site,p,h)
        p.z=h
        a=p+ue.Vector(0,0,101)
        assert not ue.SystemLibrary.capsule_trace_single(world,a,a+ue.Vector(0,0,.1),42,96,*TRACE),(site,p)
        assert min((p-q).length() for q in used)>135,(site,p,used)
        yield f'Porto objective {site:02}',['PortoLandmarkMission',f'PortoMission{site:02}'],p+ue.Vector(0,0,100),yaw


def place(ue):
    old=tagged(TAG)
    if old:
        assert ACT.destroy_actors(old)
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    for label,tags,p,angle in rows(world,plans()):
        actor=ACT.spawn_actor_from_class(ue.TargetPoint,p,ue.Rotator(yaw=angle))
        actor.set_actor_label(label)
        actor.set_editor_property('tags',['FozWorld',TAG,*tags])
        actor.set_actor_enable_collision(False)
    ACT.select_nothing()
    return dict(markers=len(tagged(TAG)))


def verify(world):
    data=plans()
    actors=tagged(TAG)
    by_name={a.get_actor_label():a for a in actors}
    assert len(actors)==len(by_name)
    for label,tags,p,angle in rows(world,data):
        a=by_name.pop(label)
        assert isinstance(a,ue.TargetPoint) and all(a.actor_has_tag(t) for t in tags)
        assert not a.get_editor_property('is_editor_only_actor')
        assert (a.get_actor_location()-p).length()<.2
        assert (a.get_actor_scale3d()-ue.Vector(1,1,1)).length()<.0001
        assert abs(math.remainder(a.get_actor_rotation().yaw-angle,360))<.01
    assert not by_name
    counts={}
    for site in FLOORS:
        point,_=pose(site)
        sweeps=0
        for ri,path in enumerate(data[site]['routes']):
            assert len(path)>1
            prev=None
            for start,end in zip(path,path[1:]):
                a,b=point(start),point(end)
                n=max(1,math.ceil((a-b).length()/13))
                for i in range(int(prev is not None),n+1):
                    p=a+(b-a)*(i/n)
                    h=floor(world,p,45,45)
                    # The centre ray can land exactly on a contact seam.
                    # Confirm support on both sides within a centimetre.
                    if site==22 and (h is None or abs(h-p.z)>=36):
                        edge=[floor(world,p+ue.Vector(0,side,0),45,45) for side in (-1,1)]
                        if all(z is not None and abs(z-p.z)<36 for z in edge):
                            h=max(edge)
                    assert h is not None and abs(h-p.z)<36,(site,ri,p,h)
                    p.z=h
                    if prev is not None:
                        assert abs(prev.z-h)<36,(site,ri,prev,p)
                        # Allow a 5.2 cm lip at the station doors.
                        head=max(h,prev.z)+(103 if site==5 else 99)
                        if site==22:
                            # The leading edge can already be on the next
                            # tread. The external riser is 20.18 cm in game,
                            # while the inner stair may span two 14.25 cm steps.
                            direction=ue.Vector(p.x-prev.x,p.y-prev.y,0)
                            length=direction.length()
                            if length>.01:
                                reach=direction*(41/length)
                                for q in (prev-reach,p+reach):
                                    step=floor(world,q,31,2)
                                    if step is not None:
                                        head=max(head,step+99)
                        hit=ue.SystemLibrary.capsule_trace_single(world,ue.Vector(prev.x,prev.y,head),
                            ue.Vector(p.x,p.y,head+.1),42,96,*TRACE)
                        assert not hit,(site,ri,prev,p,hit.to_tuple()[-5:] if hit else '')
                        sweeps+=1
                    prev=p
        counts[str(site)]=sweeps
    report=dict(sweeps=counts,sites=len(data),stock=len(actors)-len(data))
    ue.log(f'LANDMARKS interior checks {report}')
    return report
