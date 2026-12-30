"""Adapt the original 35 installed sites without regenerating the city."""
from collections import Counter, defaultdict
import json
import math
import unreal as ue
import facades
import plan
import skyline
import porto_24_boavista

ACT = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LIB = ue.EditorAssetLibrary
STAMP = 'PortoDistrictFit'
TRACE = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
GRAND = '/Game/Pryors/Art/PortoGaia/Stadium/SM_StadiumGrand'


def tagged(tag):
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(tag)]


def v(x,y,z):
    return ue.Vector(100*x,100*y,100*z)


def remove_shells():
    """Target only complete pairs of roofs, V3 fronts, bodies and hidden panes."""
    reserved=json.loads((plan.HERE.parent/'River/game.json').read_bytes())['reserved']
    assert not set(plan.REPLACE).intersection(reserved)
    assert not set(plan.REPLACE).intersection(facades.RUNTIME_SITES)
    expected=defaultdict(list)
    for lot in plan.REPLACE:
        b=plan.LOTS[lot]
        assert b['kind']=='scenery' and not b['interior']
        x,y,yaw=plan.axes(lot)
        front,end,back=b['p'][:3]
        name=('ivory','sand','salmon','oat','pearl')[lot%5]
        expected['Porto',name].append((x,y))
        for sign in (-1,1):
            expected['Porto','terracotta'].append((x+sign*(back[0]-end[0])*.25,y+sign*(back[1]-end[1])*.25))
            n=max(1,int(math.dist(front,end)/3.5))
            for j in range(n):
                t=(j+.5)/n-.5
                for k in range(b['floors']):
                    expected['Porto','shade'].append((x+t*(end[0]-front[0])+sign*(back[0]-end[0])*.501,
                        y+t*(end[1]-front[1])+sign*(back[1]-end[1])*.501,b['base']+k*3.35+1.85))
        for key,t in facades.parts(lot,b):
            expected['Street',key].append(t[:3])
    found=defaultdict(list)
    counts=Counter()
    index=defaultdict(list)
    for key,points in expected.items():
        for point in points:
            for i in (-1,0,1):
                for j in (-1,0,1):
                    index[key,round(point[0])+i,round(point[1])+j].append(point)
    for a in ACT.get_all_level_actors():
        if not isinstance(a,ue.PryorsScenery):
            continue
        fields=a.get_actor_label().split()
        key=tuple(fields[:2])
        if len(fields)!=4 or key not in expected:
            continue
        c=a.get_editor_property('pieces')
        for j in range(c.get_instance_count()):
            p=c.get_instance_transform(j,world_space=True).translation
            xyz=p.x/100,p.y/100,p.z/100
            if any(math.dist(q,xyz[:len(q)])<.012 for q in index.get((key,round(xyz[0]),round(xyz[1])),())):
                found[a].append(j)
                counts[key]+=1
    wanted=Counter({k:len(rows) for k,rows in expected.items()})
    ue.log(f'LANDMARKS shell matches {sum(counts.values())} missing={wanted-counts} extra={counts-wanted}')
    assert counts==wanted, (wanted-counts,counts-wanted)
    for a,items in found.items():
        c=a.get_editor_property('pieces')
        a.modify()
        c.modify()
        for j in reversed(items):
            assert c.remove_instance(j)
    # Rebuild the street laundry from surviving wall and balcony anchors.
    import install_city_lines
    changes=skyline.shorten(ue)
    laundry=install_city_lines.place_city(skyline.clotheslines())
    return dict(removed=sum(counts.values()),laundry=len(laundry)+3,skyline=changes)


def fit(site):
    lot,sx,sy,sz,dx,dy=plan.SITES[site]
    x,y,a=plan.axes(lot)
    anchor=8.1 if site==18 else plan.LOTS[lot]['base']
    actors=tagged(f'Porto{site:02}')
    if site==13:
        actors+=tagged('Porto30')
    assert actors
    for actor in actors:
        label=actor.get_actor_label()
        if label=='Porto09_Aliados' or (site==2 and label!='Porto02_SerraPilar'):
            continue
        assert not actor.actor_has_tag(STAMP),label
        actor.modify()
        p=actor.get_actor_location()
        u,w=plan.offset(-a,p.x/100-x,p.y/100-y)
        if site==14:
            # Retain the chapel's offset from the parcel centre.
            m,n=plan.offset(a,u+dx,w+dy)
        else:
            m,n=plan.offset(a,u*sx+dx,w*sy+dy)
        z=anchor+(p.z/100-anchor)*sz
        pos=v(x+m,y+n,z)
        rot=actor.get_actor_rotation()
        if site in plan.MOVED:
            cx,cy,cz,angle=plan.MOVED[site]
            mx,my=plan.offset(angle,u*sx,w*sy)
            pos=v(cx+mx,cy+my,cz+z-anchor)
            rot=ue.Rotator(roll=rot.roll,pitch=rot.pitch,yaw=rot.yaw+angle-a)
        if site==22:
            pos=v(*plan.MUSIC[:3])
            rot=ue.Rotator(yaw=plan.MUSIC[3])
        # Every attached blocker and the painted panel use the same local axes.
        actor.set_actor_location_and_rotation(pos,rot,False,True)
        if isinstance(actor,(ue.StaticMeshActor,ue.PryorsScenery)):
            s=actor.get_actor_scale3d()
            actor.set_actor_scale3d(ue.Vector(s.x*sx,s.y*sy,s.z*sz))
        actor.set_editor_property('tags',list(actor.tags)+[ue.Name(STAMP)])
    if site==11:
        # The taller, two-storey hall has its own ceiling grid.
        fixtures=json.loads((plan.HERE.parent/'LiteraryDetail/BookshopHall/reuse_lights.json').read_bytes())
        by_name={a.get_actor_label():a for a in actors}
        host=by_name['Porto11_Bookshop'].get_actor_transform()
        for i,point in enumerate(fixtures):
            by_name[f'Porto11_Lamp{i}'].set_actor_location(
                host.transform_location(v(*point)),False,True)
    return len(actors)


def place():
    actor,=tagged('Porto23')
    result={}
    if not actor.actor_has_tag(STAMP):
        result.update(remove_shells())
        for site in plan.SITES:
            result[str(site)]=fit(site)
        mesh=LIB.load_asset(GRAND)
        assert mesh
        actor.modify()
        c=actor.static_mesh_component
        c.modify()
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('BlockAll')
        actor.set_actor_location_and_rotation(v(*plan.STADIUM[:3]),ue.Rotator(yaw=plan.STADIUM[3]),False,True)
        actor.set_editor_property('tags',list(actor.tags)+[ue.Name(STAMP)])
        porto_24_boavista.install(ue,central=True)
    ACT.select_nothing()
    return result


def line(world,a,b):
    hit=ue.SystemLibrary.line_trace_single(world,a,b,*TRACE)
    return hit.to_tuple()[5].z/100 if hit else None


def sweep(world,points):
    for a,b in zip(points,points[1:]):
        hit=ue.SystemLibrary.capsule_trace_single(world,a,b,42,96,*TRACE)
        assert not hit,(a,b,hit.to_tuple() if hit else None)
    return len(points)-1


def verify(world,apron):
    skyline.verify(ue)
    actor,=tagged('Porto23')
    assert actor.static_mesh_component.static_mesh.get_path_name().split('.')[0]==GRAND
    assert actor.actor_has_tag(STAMP)
    assert len(tagged('Porto24'))==4
    for site in plan.SITES:
        assert any(a.actor_has_tag(STAMP) for a in tagged(f'Porto{site:02}'))
    anchor,=[a for a in tagged('Porto13') if a.get_actor_label()=='Porto13_CarmoPanel']
    panel,=tagged('Porto30')
    assert (anchor.get_actor_location()-panel.get_actor_location()).length()<.1
    z=plan.STADIUM[2]
    def local(x,y,h):
        return v(*plan.stadium_point(x,y),z+h)
    count=0
    for rx,ry in [(31.6,37.6),(27.55,31.55)]:
        path=[]
        for i in range(193):
            a=math.tau*i/192
            x,y=rx*math.cos(a),ry*math.sin(a)
            h=line(world,local(x,y,.4),local(x,y,-.4))
            assert h is not None and abs(z-h)<.05,(x,y,h)
            path.append(local(x,y,1.12))
        count+=sweep(world,path)
    for i in range(4):
        angle=i*math.pi/2
        outer=plan.STADIUM_RADII[i%2]
        # The eastern exit meets the coastal rim just past the promenade.
        s=outer+(4.6 if i==0 else 6) if apron else outer-.1
        end=(27.,31.)[i%2]
        prev=None
        path=[]
        for j in range(math.ceil((s-end)*10)+1):
            r=max(end,s-j*.1)
            x,y=r*math.cos(angle),r*math.sin(angle)
            h=line(world,local(x,y,.5),local(x,y,-4.))
            assert h is not None and (prev is None or abs(prev-h)<.24),(i,j,r,h,prev)
            path.append(local(x,y,h-z+1.12))
            prev=h
        count+=sweep(world,path)
    # The new west gate leads through the concourse. Its inside route is
    # tested by interiors.verify, separately from both public loops.
    def polar(r,t,h):
        return v(plan.JUNCTION[0]+r*math.cos(t),plan.JUNCTION[1]+r*math.sin(t),45+h)
    road=0
    for i in range(96):
        a,b=i*math.tau/96,(i+1)*math.tau/96
        for radius in (10.6,14.7):
            h=line(world,polar(radius,a,1.5),polar(radius,a,-.3))
            assert h and abs(h-45.095)<.03,(radius,i,h)
            hit=ue.SystemLibrary.box_trace_single(world,polar(radius,a,1.19),polar(radius,b,1.19),
                ue.Vector(235,102,77),ue.Rotator(yaw=math.degrees((a+b+math.pi)/2)),*TRACE)
            assert not hit,(radius,i,hit.to_tuple() if hit else '')
            road+=1
    for dx,dy in [(-81,5),(92,-30),(-1,75),(33.11,-65.17)]:
        t=math.atan2(dy,dx)
        hit=ue.SystemLibrary.box_trace_single(world,polar(12,t,1.2),polar(28,t,1.2),
            ue.Vector(235,102,77),ue.Rotator(yaw=math.degrees(t)),*TRACE)
        assert not hit,(t,hit.to_tuple() if hit else '')
        road+=1
    assert line(world,polar(8,0,2.),polar(0,0,2.)) is not None
    old=v(-255,-724,46.1)
    assert not ue.SystemLibrary.capsule_trace_single(world,old,old+ue.Vector(0,0,20),42,96,*TRACE)
    # Cross the north arm at the painted stripes and continue along the
    # east pavement. The former concert hall approach is now lot 377.
    count+=sweep(world,[v(-7.84,-581.97,46.2),v(8.73,-581.88,46.2),
                        v(23.4,-581.68,46.2),v(25.,-566.,46.2)])
    ue.log(f'LANDMARKS routes stadium={count} junction={road}')
    return dict(pedestrian_sweeps=count,traffic_sweeps=road)
