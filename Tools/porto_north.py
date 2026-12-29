"""Apply the street rendering policy and open the north junction on an existing Porto level."""
import json
from math import atan2, degrees, hypot, dist
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
NORTH = (31., -728.)
SETBACK = 12.


def approach(road, setback):
    (x,y),(u,v) = road['p'][0],road['p'][-1]
    length = hypot(u-x,v-y)
    dx,dy = (u-x)/length,(v-y)/length
    yaw = degrees(atan2(dy,dx))
    w,z = road['w'],road['z']
    for side in (-1,1):
        for color,offset,width,h,level in (('pearl',w*.45,w*.1,.18,z),('ink',w/2-.16,.32,1.18,z+.59)):
            yield (color,(x+u+dx*setback)/2-dy*offset*side,
                   (y+v+dy*setback)/2+dx*offset*side,level,length-setback,width,h,yaw)


def deck(road):
    """Keep the original outer end and meet the street with a three metre bevel."""
    (x,y),(u,v) = road['p'][0],road['p'][-1]
    length = hypot(u-x,v-y)
    dx,dy = (u-x)/length,(v-y)/length
    yaw = degrees(atan2(dy,dx))
    w,z = road['w'],road['z']
    start = SETBACK if (x,y)==NORTH else 0.
    yield ('shale',(x+u+dx*start)/2,(y+v+dy*start)/2,z-.5,length-start,w,1.,yaw,0.)
    if start:
        # The apron is 65 mm below the deck. Overlap the high end by 1 cm.
        run,rise,thickness = 3.01,.066,.12
        pitch = degrees(atan2(rise,run))
        span = hypot(run,rise)
        mid = start-3+run/2+thickness*.5*rise/span
        yield ('shale',x+dx*mid,y+dy*mid,z-rise/2-thickness*.5*run/span,
               span,w,thickness,yaw,pitch)


def edges(road):
    return approach(road,SETBACK if tuple(road['p'][0])==NORTH else 0.)


def update(api,verify=False):
    ue=api['ue']
    layout=json.loads((ROOT/'Assets/Maps/PortoGaia/River/layout.json').read_text(encoding='utf8'))
    north,=[r for r in layout['access'] if tuple(r['p'][0])==NORTH]
    actors=api['actors'].get_all_level_actors()
    for layer in (1,2):
        actor,=[a for a in actors if a.get_actor_label()=='RiverGround'+str(layer)]
        c=actor.static_mesh_component
        assert c.static_mesh.get_name()=='SM_RiverGround'+str(layer)
        if not verify:
            actor.modify()
            c.modify()
            c.set_cast_shadow(False)
        assert not c.get_editor_property('cast_shadow')
    flat,bevel=deck(north)
    old_deck=('shale',*(sum(p)/2 for p in zip(*north['p'])),north['z']-.5,
              dist(*north['p']),north['w'],1.,flat[-2],0.)
    pairs=list(zip(approach(north,0),edges(north)))+[(old_deck,flat)]
    for old,new in pairs:
        matches=[]
        for actor in actors:
            if not actor.get_actor_label().startswith('Porto '+old[0]+' '):
                continue
            c=actor.get_editor_property('pieces')
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,world_space=True)
                pos=tuple(v/100 for v in (t.translation.x,t.translation.y,t.translation.z))
                for spec in (old,new):
                    if dist(pos,spec[1:4])<.02 and abs(t.scale3d.x-spec[4])<.02:
                        matches.append((actor,c,i,spec))
        assert len(matches)==1,(old,matches)
        actor,c,i,spec=matches[0]
        if spec==old:
            assert not verify
            actor.modify()
            c.modify()
            assert c.update_instance_transform(i,api['transform'](*new[1:]),True,True,True)
        if new==flat:
            bevels=[]
            for j in range(c.get_instance_count()):
                transform=c.get_instance_transform(j,world_space=True)
                pos=tuple(v/100 for v in (transform.translation.x,transform.translation.y,transform.translation.z))
                if dist(pos,bevel[1:4])<.01 and abs(transform.scale3d.x-bevel[4])<.001:
                    bevels.append(j)
            if not bevels and not verify:
                actor.modify()
                c.modify()
                bevels.append(c.add_instance(api['transform'](*bevel[1:]),True))
            assert len(bevels)==1
        ue.log(f'PORTO_NORTH {actor.get_name()} {i} length={new[4]}')


def install():
    sys.path.insert(0,str(ROOT/'Tools'))
    import build_porto_gaia as builder
    level=ROOT/'Content/Pryors/Maps/PortoGaia.umap'
    stamp=level.stat().st_mtime_ns
    assert builder.levels.load_level(builder.MAP)
    update(vars(builder))
    for _ in range(36):
        if level.stat().st_mtime_ns!=stamp:
            raise RuntimeError('Porto changed, reload the latest level')
        if builder.levels.save_current_level():
            break
        time.sleep(5)
    else:
        raise RuntimeError('Porto is locked')
    assert builder.levels.load_level(builder.MAP)
    update(vars(builder),True)
    builder.ue.log('PORTO_NORTH PASS')


if __name__=='__main__':
    install()
