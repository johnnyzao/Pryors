"""Fit surveyed V3 entrances in the loaded PortoGaia map. The caller owns the save."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAG = 'PortoForecourts'
V3 = '/Game/Pryors/Art/Town/PortoV3/'
ENV = '/Game/Pryors/Environments/'
BRIDGE = ENV+'PortoBridge/M_Bridge_'
CUBE = '/Engine/BasicShapes/Cube'
SURFACES = {
    'Coursed': V3+'M_PortoGranite',
    'Dressed': BRIDGE+'Granite',
    'Cobble': BRIDGE+'Walk',
    'Iron': BRIDGE+'Iron',
    'Spindles': BRIDGE+'Iron',
    'Earth': ENV+'Farm/Coca/M_Soil',
}
PLANTS = {'Olive', 'Rosemary', 'Shrub'}
SOLIDS = SURFACES.keys() - {'Spindles'}


def sites():
    return json.loads(gzip.decompress((HERE/'sites.json.gz').read_bytes()))


def mesh(key):
    if key in SURFACES:
        return CUBE
    if key in PLANTS:
        return ENV+'Pipas/TreesV2/SM_'+key
    if key.startswith(('Door', 'Window')):
        return V3+'SM_'+key
    return V3+'Depth/SM_Portico01_'+key


def position(site, u, v, z):
    a = math.radians(site['yaw'])
    c, s = math.cos(a), math.sin(a)
    x, y = site['wall']
    u *= site['hand']
    return x+c*u-s*v, y+s*u+c*v, z


def pieces(site):
    """Local U runs along the wall. Only the plan is mirrored, never the imported meshes."""
    lot = site['lot']
    left, right, depth, door, width, nf, ns, bed, extra = site['shape']
    top, base = site['height'], site['base']
    cheek, tread, edge = site['cheek'], site['tread'], site['edge']
    rf, rs = site['front_rise'], site['side_rise']
    finish = (lot*7+site['side']) % 5 if lot != 93 else 0
    wall = 'Dressed' if finish == 1 else 'Coursed'
    paving = 'Cobble' if finish in (0, 1, 3) else 'Dressed'
    nosing = 'Coursed' if finish == 3 else 'Dressed'
    guard = max(nf, ns) >= 3
    # High ironwork on the longer flights. Low stone returns frame shorter steps.
    parapet = (32, 44, 38, 31, 51)[finish] if guard else 24 if nf == 2 else 0
    cut = 4 if lot == 93 else 0
    out = []
    posts = set()

    def add(key, u, v, z, scale, yaw=0, pitch=0):
        out.append((key, *position(site,u,v,z), site['yaw']+yaw, pitch, *scale))

    def box(key, x0, x1, y0, y1, z0, z1):
        assert x0 < x1 and y0 < y1 and z0 < z1, (lot, key, x0, x1, y0, y1, z0, z1)
        add(key, (x0+x1)/2, (y0+y1)/2, (z0+z1)/2,
            ((x1-x0)/100, (y1-y0)/100, (z1-z0)/100))

    def bar(a, b, lift, section):
        x, y, z = a
        dx, dy, dz = (end-start for start,end in zip(a,b))
        length = math.hypot(dx, dy)
        add('Iron' if section >= 5 else 'Spindles', x+dx/2, y+dy/2, z+dz/2+lift,
            ((math.hypot(length,dz)+1.2)/100, section/100, section/100),
            math.degrees(math.atan2(dy, dx*site['hand'])), math.degrees(math.atan2(dz,length)))

    def guardrail(a, b, connect=False):
        if not guard:
            return
        height = 100+cut-parapet
        bar(a, b, height, 5)
        bar(a, b, 12, 3)
        if finish in (0, 2):
            bar(a, b, height-14, 2.4)
        if connect:
            return
        gap = math.dist(a[:2], b[:2])
        spacing = (18, 30, 21, 28, 33)[finish]
        divisions = max(1, round(gap/spacing))
        if a[2] != b[2]:
            # A post socket belongs on the horizontal centre of a step.
            divisions = (nf-1 if a[0]==b[0] else ns-1)*(2 if spacing<25 else 1)
        for i in range(divisions+1):
            x,y,z = [lo+(hi-lo)*i/divisions for lo,hi in zip(a,b)]
            corner = round(x,2), round(y,2), round(z,2)
            if corner in posts:
                continue
            posts.add(corner)
            pier = i == divisions or i % 4 == 0
            half = 2.65 if pier else 1.15
            bottom = z-11 if pier else z+11
            box('Spindles', x-half, x+half, y-half, y+half, bottom, z+height-1)
            if pier and gap > 72:
                box('Spindles', x-4.1, x+4.1, y-4.1, y+4.1, z-1, z+4)

    # Door leaves stay closed on non-interactive shells. Keep the lintel clear of vents.
    box(wall, left, right, -2, depth, base, top-9)
    box(paving, left, right, -1, depth, top-9, top)
    sx = 1 if lot == 93 else (.84, .93, 1, .9, .88)[finish]
    add('Door0', door, 5, top, (sx, .63, 1))
    add('Portal', door, 0, top, (sx, .98, 1))
    box(nosing, door-93*sx, door+93*sx, 0, 29, top, top+5)
    for u in site['windows']:
        window = 'Window1' if lot == 93 else ('Window1','Window2','Window5','Window0')[lot%4]
        add(window, u, 2.5, top+87, (1, .53, 1))
        surround = 'Shutters' if window in ('Window5','Window0') else 'Return'
        for key in (surround,'Fillet'):
            add(key, u, 0, top+87, (1, 1.03, 1))

    def return_wall(x0, x1, y0, y1, height):
        box(wall, x0, x1, y0, y1, top, height-7)
        box('Dressed', x0-1.6, x1+1.6, y0-1.6, y1+1.6, height-7, height)

    # The end posts join by short raked sections across the change of gradient.
    x0, x1 = door-width/2, door+width/2
    mid = depth-cheek/2
    roof = top+parapet
    if parapet:
        flat = ((left,x0),(x1,right)) if nf else ((left,right),)
        for lo, hi in flat:
            return_wall(lo, hi, depth-cheek, depth, roof)
            guardrail((lo+cheek/2,mid,roof), (hi-cheek/2,mid,roof))
        for u, open_end in ((left,ns), (right-cheek,bed)):
            if not open_end:
                return_wall(u, u+cheek, 1, depth-cheek, roof)
                guardrail((u+cheek/2, 14, roof), (u+cheek/2,mid,roof))

    for i in range(nf):
        z, y = top-rf*(i+1), depth+i*tread
        box(wall, x0, x1, y, y+tread, base, z-7)
        box(nosing, x0-.6, x1+.6, y, y+tread+1.7, z-7, z)
        if parapet:
            for u in (x0-cheek,x1):
                box(wall, u, u+cheek, y, y+tread, base, z+parapet-7)
                box('Dressed', u-1.6, u+cheek+1.6, y, y+tread+1, z+parapet-7, z+parapet)
    if nf and guard:
        for u in (x0-cheek/2, x1+cheek/2):
            start = (u, depth+tread/2, roof-rf)
            guardrail((u,mid,roof), start, True)
            guardrail(start, (u,depth+(nf-.5)*tread,roof-nf*rf))
    for i in range(ns):
        z, x = top-rs*(i+1), left-i*edge
        box(wall, x-edge, x, -1, depth-cheek, base, z-7)
        box(nosing, x-edge-1.7, x, -1, depth-cheek+.6, z-7, z)
        box(wall, x-edge, x, depth-cheek, depth, base, z+parapet-7)
        box('Dressed', x-edge-1, x, depth-cheek-1.6, depth+1.6, z+parapet-7, z+parapet)
    if ns:
        start = (left-edge/2,mid,roof-rs)
        guardrail((left+cheek/2,mid,roof), start, True)
        guardrail(start, (left-(ns-.5)*edge,mid,roof-ns*rs))

    if bed:
        # A retained bed extends the plinth. Plant roots are below the soil plane.
        back, front = right+bed, depth+extra
        border = 24 if bed>156 else 17
        rim = top+(22 if lot==93 else 34+lot%3*9)
        soil = rim-13
        box(wall, right,back, 0,front, base,top-12)
        box('Earth', right+border,back-border, 0,front-border, top-12,soil)
        for a,b in ((right,right+border),(back-border,back)):
            box(wall, a,b, 0,front-border, top-12,rim-8)
            box('Dressed', a-2,b+2, 0,front-border-2, rim-8,rim)
        box(wall, right,back, front-border,front, top-12,rim-8)
        box('Dressed', right-2,back+2, front-border-2,front+2, rim-8,rim)
        if bed>=218 and (lot==93 or lot%3):
            add('Olive', right+bed*.57, front*.57, soil-4, (.71,)*3, 73+lot%3*71)
        else:
            scale = .43 if bed < 156 else .65
            add('Shrub', right+bed*.55, front*.50, soil-5, (scale,)*3, lot%180)
        if bed > 156:
            for u, v, size in ((.29,.34,.82),(.32,.76,.9),(.76,.79,.64)):
                add('Rosemary', right+bed*u, front*v, soil-2, (size,)*3, lot+v*310)
    return out


def batches(rows):
    groups = defaultdict(list)
    for site in rows:
        for name, *pose in pieces(site):
            groups[name,site['bank']].append(pose)
    return groups


def owned(world):
    import unreal as ue
    assert world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name().endswith('PortoGaia')
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    return editor, [a for a in editor.get_all_level_actors() if a.actor_has_tag(TAG)]


def fits(world, site, ignored):
    import unreal as ue
    lib = ue.SystemLibrary
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignored, ue.DrawDebugTrace.NONE, False)

    def at(u, v, z):
        return ue.Vector(*position(site,u,v,z))

    def floor(x, y, z):
        hit = lib.line_trace_single(world, ue.Vector(x,y,z+44), ue.Vector(x,y,z-44), *trace)
        return hit.to_tuple()[5].z if hit else None

    left, right, depth, door, width, nf, ns, bed, extra = site['shape']
    top = site['height']
    for u in (door-65, door+65):
        if not lib.line_trace_single(world, at(u,26,top+105), at(u,-22,top+105), *trace):
            return 'wall'
    for x,y,z in site['contacts']:
        h = floor(x,y,z)
        if h is None or abs(z-h) > 5:
            return 'street'
    # Account for tall street objects and playable actors outside the lot survey.
    xmin, xmax = left-ns*site['edge'], right+bed
    length = depth+max(nf*site['tread'], extra)
    mid = (xmin+xmax)/2
    distance = (length+29)/2
    if lib.box_trace_single(world, at(mid,distance,top+28), at(mid,distance,top+208),
                            ue.Vector((xmax-xmin)/2, (length-29)/2, 12),
                            ue.Rotator(yaw=site['yaw']), *trace):
        return 'existing'
    previous = None
    for x,y,z in site['walk']:
        h = floor(x,y,z)
        if h is None or abs(z-h)>10:
            return 'ground'
        point = ue.Vector(x,y,h+108)
        if previous is not None and lib.capsule_trace_single(
                world, previous, point, 42, 94, *trace):
            return 'walk'
        previous = point


def cull(key):
    return 6500 if key in ('Rosemary','Shrub','Spindles') else 10500 if key == 'Iron' else 18000


def place(world):
    import unreal as ue
    editor, prior = owned(world)
    accepted, rejected = [], {}
    for site in sites():
        reason = fits(world,site,prior)
        if reason:
            rejected[site['lot']] = reason
        else:
            accepted.append(site)
    ue.log(f'{TAG} excluded {rejected}')
    assert any(g['lot']==93 for g in accepted), rejected
    assert len({g['bank'] for g in accepted})==2
    groups = batches(accepted)
    assets = {p:ue.EditorAssetLibrary.load_asset(p)
              for key,bank in groups for p in (mesh(key),SURFACES.get(key)) if p}
    assert all(assets.values()), [k for k,v in assets.items() if not v]
    if prior:
        assert editor.destroy_actors(prior)
    for (key,bank), rows in sorted(groups.items()):
        actor = editor.spawn_actor_from_class(ue.PryorsScenery, ue.Vector(), ue.Rotator())
        actor.set_actor_label(f'{TAG} {key} {bank}')
        tags = ['FozWorld', TAG]
        if key == 'Door0':
            tags.extend(f'CourtLot{g["lot"]}' for g in accepted if g['bank']==bank)
        actor.set_editor_property('tags', tags)
        comp = actor.get_editor_property('pieces')
        comp.set_static_mesh(assets[mesh(key)])
        if key in SURFACES:
            comp.set_material(0, assets[SURFACES[key]])
        comp.set_cast_shadow(True)
        if key in SOLIDS:
            actor.set_actor_enable_collision(True)
            comp.set_collision_profile_name('BlockAll')
            comp.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        else:
            comp.set_collision_profile_name('NoCollision')
        comp.set_cull_distances(int(cull(key)*.85), cull(key))
        transforms = [ue.Transform(location=ue.Vector(x,y,z), rotation=ue.Rotator(yaw=a,pitch=p),
                                   scale=ue.Vector(w,d,h)) for x,y,z,a,p,w,d,h in rows]
        comp.add_instances(transforms, False, False, False)
    editor.select_nothing()
    return verify(world)


def verify(world):
    import unreal as ue
    _, actors = owned(world)
    ids = [int(str(t).removeprefix('CourtLot')) for a in actors
           for t in a.get_editor_property('tags') if str(t).startswith('CourtLot')]
    rows = [r for r in sites() if r['lot'] in ids]
    assert len(rows)==len(ids) and 93 in ids and len({r['bank'] for r in rows})==2
    groups = batches(rows)
    count = 0
    for actor in actors:
        _, key, bank = actor.get_actor_label().split()
        poses = groups.pop((key,bank))
        comp = actor.get_editor_property('pieces')
        assert comp.get_instance_count() == len(poses), key
        assert comp.get_editor_property('static_mesh').get_path_name().split('.')[0] == mesh(key), key
        if key in SURFACES:
            assert comp.get_material(0).get_path_name().split('.')[0] == SURFACES[key], key
        assert comp.get_num_materials() and all(comp.get_materials()), key
        assert bool(comp.is_query_collision_enabled()) == (key in SOLIDS), key
        assert comp.get_editor_property('instance_end_cull_distance') == cull(key), key
        for i, pose in enumerate(poses):
            t = comp.get_instance_transform(i, world_space=True)
            assert math.dist(t.translation.to_tuple(),pose[:3]) < .15, (key,i)
            rot = t.rotation.rotator()
            assert abs(math.remainder(rot.yaw-pose[3],360)) < .04, (key,i)
            assert abs(rot.pitch-pose[4]) < .04, (key,i)
            assert math.dist(t.scale3d.to_tuple(),pose[5:]) < .002, (key,i)
        count += len(poses)
    assert not groups
    for row in rows:
        reason = fits(world,row,actors)
        assert not reason, (row['lot'],reason)
        for x,y,z in row['stops']:
            hit = ue.SystemLibrary.line_trace_single(
                world, ue.Vector(x,y,z+9), ue.Vector(x,y,z-8),
                ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, False)
            assert hit and abs(hit.to_tuple()[5].z-z)<1, (row['lot'],x,y,z)
    result = dict(sites=[g['lot'] for g in rows], instances=count, batches=len(actors),
                  banks=dict(Counter(g['bank'] for g in rows)),
                  styles=dict(Counter(g['style'] for g in rows)),
                  contacts=sum(len(g['stops']) for g in rows))
    ue.log(f'{TAG} verified {result}')
    return result
