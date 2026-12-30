"""Additional street lines only. Run after install_laundry.place() and V3."""
from collections import defaultdict
from pathlib import Path
import math
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import install_laundry as original
from install_laundry import city, ART
from city_lines import extra

TAG = 'Porto29City'


def supports(schedule=None):
    rows = list(extra() if schedule is None else schedule)
    walls, openings = set(),set()
    index = defaultdict(list)
    for row in rows:
        lot,model,centre,kind,t,target = row
        for label,point in [(('ivory','sand','salmon','oat','pearl')[lot%5],centre),(kind,t)]:
            for i in (-1,0,1):
                for j in (-1,0,1):
                    index[label,round(point[0])+i,round(point[1])+j].append(row)
    for a in city.actors.get_all_level_actors():
        if not isinstance(a,u.PryorsScenery):
            continue
        fields = a.get_actor_label().split()
        if len(fields)!=4:
            continue
        label = fields[1]
        detail = a.actor_has_tag('PortoStreetV3') and label in ('Window1','Balcony')
        wall = fields[0]=='Porto' and label in ('ivory','sand','salmon','oat','pearl')
        if not (detail or wall):
            continue
        c = a.get_editor_property('pieces')
        if not c.get_editor_property('visible') or (wall and not c.is_query_collision_enabled()):
            continue
        for j in range(c.get_instance_count()):
            t = c.get_instance_transform(j,world_space=True)
            p = t.translation
            xy = p.x/100,p.y/100
            for lot,model,centre,kind,expected,target in index.get((label,round(xy[0]),round(xy[1])),()):
                if wall and t.scale3d.z>=1 and math.dist(centre,xy)<.09:
                    walls.add(lot)
                if detail and math.dist((*xy,p.z/100),expected[:3])<.01:
                    delta = (t.rotation.rotator().yaw-expected[-1]+180)%360-180
                    if abs(delta)<.05 and math.dist(t.scale3d.to_tuple(),expected[3:6])<.005:
                        openings.add(lot)
    live = walls & openings
    u.log('PORTO29 skipped '+str(sorted({r[0] for r in rows}-live)))
    return [r for r in rows if r[0] in live]


def verify(rows):
    pending = {r[0]:(r[1],r[-1]) for r in rows}
    assert len(rows)==len(pending) and 57<=len(rows)<=72
    for a in city.actors.get_all_level_actors():
        if not a.actor_has_tag(TAG):
            continue
        c = a.get_editor_property('pieces')
        assert not c.is_query_collision_enabled() and c.get_instance_count()
        assert c.get_material(0).get_path_name()==ART+'M_Laundry.M_Laundry'
        model = c.get_editor_property('static_mesh').get_name()[3:]
        for j in range(c.get_instance_count()):
            t = c.get_instance_transform(j,world_space=True)
            x,y,z = [v/100 for v in t.translation.to_tuple()]
            match = [lot for lot,(name,p) in pending.items() if name==model and
                     math.dist((x,y,z),p[:3])<.005 and abs((t.rotation.rotator().yaw-p[3]+180)%360-180)<.05]
            assert len(match)==1,(model,x,y,z)
            del pending[match[0]]
    assert not pending,pending
    originals = original.supports()
    assert len(originals)==3
    original.verify(originals)
    u.log(f'PORTO29 CITY verified {len(rows)+3} buildings')


def place_city(schedule=None):
    rows = supports(schedule)
    assert 57<=len(rows)<=72,len(rows)
    groups = defaultdict(list)
    for lot,model,_,_,_,(x,y,z,yaw) in rows:
        groups[model,y>0].append(city.transform(x,y,z,1,1,1,yaw))
    mat = city.load(ART+'M_Laundry')
    meshes = {name:city.load(ART+'SM_'+name) for name,_ in groups}
    old = [a for a in city.actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if old:
        assert city.actors.destroy_actors(old)
    for (model,south),items in groups.items():
        city.group(f'Porto29City {model} {int(south)}',meshes[model],mat,items,
                   reach_m=85,shadow=True,extra=[TAG])
    city.actors.select_nothing()
    verify(rows)
    return rows
