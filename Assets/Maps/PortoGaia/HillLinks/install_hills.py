"""Install complete public stair links in the loaded Porto world. The caller saves."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

import unreal as ue

TAG = 'PortoHillLinks'
PLAN = json.loads(gzip.decompress(Path(__file__).with_name('hills.json.gz').read_bytes()))
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
SYSTEM = ue.SystemLibrary
SURFACES = {'Stone':'Art/Town/PortoV3/M_PortoGranite',
            'Cap':'Environments/PortoBridge/M_Bridge_Granite',
            'Iron':'Environments/PortoBridge/M_Bridge_Iron',
            'Earth':'Environments/Farm/Coca/M_Soil'}
PLANTS = {'Rosemary','Shrub'}
SOFT = PLANTS | {'Earth'}


def path(kind):
    if kind in SURFACES:
        return '/Engine/BasicShapes/Cube'
    folder = 'Pipas/TreesV2' if kind in PLANTS else 'Interiors'
    return '/Game/Pryors/Environments/' + folder + '/SM_' + kind


def owned():
    return [actor for actor in ACTORS.get_all_level_actors() if actor.actor_has_tag(TAG)]


def trace(ignored):
    return ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignored, ue.DrawDebugTrace.NONE, False


def point(x,y,z,offset):
    return ue.Vector(100*x,100*y,100*z+offset)


def fit(world, group, args):
    for x,y,z,w,d,yaw in group['probes']:
        hit = SYSTEM.line_trace_single(world,point(x,y,z,39),point(x,y,z,-29),*args)
        if not hit or abs(hit.to_tuple()[5].z-100*z)>9:
            return 'terrain'
        if SYSTEM.box_trace_single(world,point(x,y,z,45),point(x,y,z,218),
                                   ue.Vector(50*w+2,50*d+2,7),ue.Rotator(yaw=yaw),*args):
            return 'existing obstacle'
    previous = None
    for x,y,z in group['walk']:
        p = point(x,y,z,130)
        if previous is not None and SYSTEM.capsule_trace_single(world,previous,p,42,94,*args):
            return 'blocked approach'
        previous = p
    return None


def survey(world, existing):
    assert world.get_name().endswith('PortoGaia')
    args = trace(existing)
    batches = defaultdict(list)
    accepted, omitted = [],{}
    for group in PLAN:
        reason = fit(world,group,args)
        if reason:
            omitted[group['id']] = reason
            continue
        accepted.append(group)
        for kind,x,y,z,w,d,h,pitch,roll,yaw in group['parts']:
            key = (kind,'Ribeira' if y<0 else 'Gaia')
            batches[key].append((100*x,100*y,100*z,w,d,h,pitch,roll,yaw))
    assert 'CaminhoNovo' in [g['id'] for g in accepted], omitted
    assert all(any(g['pose'][1]*sign>0 and g['steps'] for g in accepted) for sign in (-1,1)), omitted
    return batches, accepted, omitted


def transform(row):
    x,y,z,w,d,h,pitch,roll,yaw = row
    return ue.Transform(location=ue.Vector(x,y,z),
                        rotation=ue.Rotator(pitch=pitch,roll=roll,yaw=yaw),
                        scale=ue.Vector(w,d,h))


def spawn(batches, new):
    for (kind,bank),rows in sorted(batches.items()):
        asset = ue.EditorAssetLibrary.load_asset(path(kind))
        assert asset,kind
        actor = ACTORS.spawn_actor_from_class(ue.PryorsScenery,ue.Vector(),ue.Rotator())
        assert actor,kind
        new.append(actor)
        actor.set_actor_label(f'{TAG} {kind} {bank}')
        actor.set_editor_property('tags',['FozWorld',TAG])
        comp = actor.get_editor_property('pieces')
        comp.set_static_mesh(asset)
        if kind in SURFACES:
            material = ue.EditorAssetLibrary.load_asset('/Game/Pryors/'+SURFACES[kind])
            assert material,kind
            comp.set_material(0,material)
        comp.set_cast_shadow(True)
        if kind in SOFT:
            comp.set_collision_profile_name('NoCollision')
        else:
            actor.set_actor_enable_collision(True)
            comp.set_collision_profile_name('BlockAll')
            comp.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        comp.add_instances([transform(r) for r in rows],False,False,False)


def check_transforms(comp, rows):
    # HISM may reorder the instances on save. Index by a coarse position and
    # compare the actual position, rotation and scale, including inclined rails.
    centres = defaultdict(list)
    for row in rows:
        centres[tuple(round(q) for q in row[:3])].append(row)
    assert comp.get_instance_count()==len(rows)
    for i in range(len(rows)):
        pose = comp.get_instance_transform(i,world_space=True)
        xyz = pose.translation.to_tuple()
        r = pose.rotation.rotator()
        a,b,c = (round(q) for q in xyz)
        candidates = centres.get((a,b,c))
        if not candidates:
            keys = ((a+u,b+v,c+w) for u in (-1,0,1) for v in (-1,0,1) for w in (-1,0,1))
            candidates = next((centres[k] for k in keys if centres.get(k)
                               and any(math.dist(row[:3],xyz)<.15 for row in centres[k])),None)
        assert candidates, (i,xyz)
        row = min(candidates,key=lambda v: math.dist(v[:3],xyz))
        candidates.remove(row)
        assert math.dist(row[:3],xyz)<.15 and math.dist(row[3:6],pose.scale3d.to_tuple())<.001, row
        assert max(abs(math.remainder(u-v,360)) for u,v in zip(row[6:],(r.pitch,r.roll,r.yaw)))<.03, row


def check(actors, batches):
    pending = dict(batches)
    for actor in actors:
        tag,kind,bank = actor.get_actor_label().split()
        assert tag==TAG and actor.actor_has_tag('FozWorld') and actor.actor_has_tag(TAG)
        rows = pending.pop((kind,bank))
        comp = actor.get_editor_property('pieces')
        assert comp.get_editor_property('static_mesh').get_path_name().split('.')[0]==path(kind)
        assert comp.get_num_materials() and all(comp.get_material(j) for j in range(comp.get_num_materials()))
        if kind in SURFACES:
            assert comp.get_material(0).get_name()==SURFACES[kind].split('/')[-1]
        assert comp.get_editor_property('cast_shadow')
        assert bool(comp.is_query_collision_enabled())==(kind not in SOFT), kind
        check_transforms(comp,rows)
    assert not pending,list(pending)


def walk(world, groups, ignored):
    args = trace(ignored)
    count = 0
    for group in groups:
        previous = None
        for x,y,z in group['walk']:
            hit = SYSTEM.line_trace_single(world,point(x,y,z,30),point(x,y,z,-18),*args)
            assert hit and abs(hit.to_tuple()[5].z-100*z)<5, ('unsupported',group['id'],x,y,z)
            p = point(x,y,z,130)
            if previous is not None:
                assert not SYSTEM.capsule_trace_single(world,previous,p,42,94,*args),('obstacle',group['id'],x,y)
            previous = p
            count += 1
    return count


def verify(world):
    actors = owned()
    batches,accepted,omitted = survey(world,actors)
    check(actors,batches)
    result = dict(sites=[g['id'] for g in accepted],instances=sum(map(len,batches.values())),
                  batches=len(batches),omitted=omitted,steps=sum(g['steps'] for g in accepted),
                  contacts=walk(world,accepted,[]),roads=sorted({g['road'] for g in accepted}),
                  banks=dict(Counter('Ribeira' if g['pose'][1]<0 else 'Gaia' for g in accepted)))
    ue.log(f'{TAG} verified {result}')
    return result


def place(world):
    old = owned()
    batches,accepted,omitted = survey(world,old)
    new = []
    try:
        spawn(batches,new)
        check(new,batches)
        walk(world,accepted,old)
    except Exception:
        if new:
            ACTORS.destroy_actors(new)
        raise
    if old:
        assert ACTORS.destroy_actors(old)
    ACTORS.select_nothing()
    result = verify(world)
    assert result['omitted']==omitted
    return result
