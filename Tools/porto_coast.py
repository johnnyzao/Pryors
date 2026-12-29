"""Shape the outer bank between Ribeira East and Porto North. Units are metres."""
from bisect import bisect_right
import json
from math import atan2, cos, exp, hypot, sin
from random import Random


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def station(x, y):
    return 700*atan2(-y, x)


def path(s):
    # Rua de Mouzinho da Silveira and Rua dos Clérigos.
    return min(abs(s-470), abs(s-657))


def shape(vertices, indices, layers, cover, rim):
    samples = sorted((station(x, y), z, hypot(x, y)) for x, z, y in rim
                     if x > 0 and y < -180)
    keys = [p[0] for p in samples]
    fixed = {j for i, layer in enumerate(layers) if layer for j in indices[i*3:i*3+3]}
    changed = set()
    for j, (x, y, z) in enumerate(vertices):
        if x < 0 or y > -215 or j in fixed:
            continue
        s = station(x, y)
        if not 255 < s < 1058:
            continue
        k = bisect_right(keys, s)
        a, b = samples[k-1:k+1]
        t = (s-a[0])/(b[0]-a[0])
        crest = a[1]+t*(b[1]-a[1])
        if hypot(x,y) <= a[2]+t*(b[2]-a[2]) or z >= crest-.05:
            continue
        # Preserve the submerged perimeter, bridge abutments and the urban plateau.
        blend = smooth((s-255)/60)*smooth((1058-s)/55)*smooth((crest-z)/4)
        bay = exp(-((s-403)/55)**2) + exp(-((s-754)/144)**2)
        cut = 2.8 + 5.2*bay + 1.45*sin(s*.041) + .65*sin(s*.093)
        cut *= min(1., crest/25)
        access = 1-smooth((path(s)-4)/9)
        toe = min(crest*.44, 13+cut*.4+1.4*sin(s*.055))
        # Two broad ramps cut through the dune crests without moving road vertices.
        toe *= 1-.38*access
        tide = (z-cut)*.155
        dune = (1-access)*(.8+.55*sin(.12*s)+.32*cos(.24*s))
        low = tide + dune*exp(-((z-toe+1)/2.7)**2)*smooth(tide)
        high = (toe-cut)*.155+(z-toe)*(crest-(toe-cut)*.155)/(crest-toe)
        height = low+(high-low)*smooth((z-toe+1.5)/3)
        vertices[j] = (x, y, z+(height-z)*blend*smooth((z+2.9)/2.4))
        changed.add(j)

    slots = bytearray(cover)
    shrubs, rocks = [], []
    rng = Random(281226)
    for i, layer in enumerate(layers):
        if layer:
            continue
        ids = indices[3*i:3*i+3]
        if not changed.intersection(ids):
            continue
        x,y,z = (sum(c)/3 for c in zip(*(vertices[j] for j in ids)))
        s = station(x,y)
        if not 265 < s < 1048:
            continue
        reef = min(abs(s-c)/w for c,w in ((308,34),(533,63),(594,27),(948,38),(1022,23)))
        if z < 3.2+.65*sin(s*.13) or path(s) < 5:
            slots[i] = 2
        else:
            slots[i] = 1
        if reef < 1 and -1.6 < z < 2.8 and path(s)>14 and rng.random()<.30*(1-reef):
            rocks.append((x,y,z, rng.uniform(.6,1.5)*(1.3-.6*reef), rng.uniform(-.35,.35)))
        if slots[i]==1 and path(s)>12 and 3.8<z<32 and sin(x*.14)+cos(y*.19)>.65 and rng.random()<.085:
            shrubs.append((x,y,z-.18,rng.uniform(.65,1.3),rng.randrange(360)))
        # Blend sand and vegetation across triangle boundaries after deterministic placement.
        slots[i] = 2
    assert len(rocks)>10 and len(shrubs)>10
    return slots, rocks, shrubs


def ledges(rocks, templates):
    for i,(x,y,z,r,angle) in enumerate(rocks):
        angle += .65
        for u,v,h in templates[i%len(templates)]:
            yield (x+r*(u*cos(angle)-v*sin(angle)), y+r*(u*sin(angle)+v*cos(angle)), z+r*h)


def plant(api, shrubs):
    for i,name in enumerate(('Rosemary','Shrub')):
        mesh = api['load']('/Game/Pryors/Environments/Pipas/TreesV2/SM_'+name)
        items = [api['transform'](x,y,z,r,r,r,yaw) for x,y,z,r,yaw in shrubs[i::2]]
        api['group']('Porto coast '+name, mesh, mesh.get_material(0), items,
                     reach_m=320, extra=['PortoCoast'])


def build(api, spawn_actor):
    """Rebuild only the bank mesh. Roads and pavements remain independent."""
    folder = api['ROOT']/'Assets/Maps/PortoGaia/River'
    def read(name):
        return json.loads((folder/name).read_text(encoding='utf8'))
    data = read('terrain.json')
    layers = (folder/'surfaces.bin').read_bytes()
    cover = (folder/'cover.bin').read_bytes()
    pos = data['positions']
    vertices = list(zip(pos[::3],pos[2::3],pos[1::3]))
    indices = data['indices']
    slots, rocks, shrubs = shape(vertices, indices, layers, cover, read('layout.json')['coast'][0])
    from porto_ground_cuts import apply
    vertices, indices, layers, slots = apply(vertices, indices, layers, slots)
    mesh = api['ue'].DynamicMesh()
    batches = [[],[],[]]
    for i,layer in enumerate(layers):
        if layer:
            continue
        slot = slots[i]
        buf = batches[slot]
        buf.extend(vertices[j] for j in indices[i*3:i*3+3])
        if len(buf)>=30000:
            api['merge'](mesh,buf,slot)
            buf.clear()
    for slot,buf in enumerate(batches):
        api['merge'](mesh,buf,slot)
    stone = list(ledges(rocks, read('ledges.json')))
    for first in range(0,len(stone),30000):
        api['merge'](mesh,stone[first:first+30000],3)
    assert mesh.get_triangle_count()==layers.count(0)+len(stone)//3
    api['save']('RiverGround0',mesh,None,True,('Setts','Pad','Sand','Reef'),spawn_actor)
    if spawn_actor:
        plant(api,shrubs)
    return shrubs


def update(api):
    """Add only our planting to the latest saved city, preserving concurrent edits."""
    import porto_sand
    for name, samples, shader in (('M_Ground_Sand', porto_sand.SAMPLES, porto_sand.SHADER),
                                  ('M_Ground_Reef', porto_sand.ROCK, porto_sand.REEF)):
        if not api['assets'].does_asset_exist(porto_sand.GROUND+'/'+name):
            porto_sand.build(name,samples,shader)
    shrubs = build(api,False)
    level = api['ROOT']/'Content/Pryors/Maps/PortoGaia.umap'
    stamp = level.stat().st_mtime_ns
    levels, actors = api['levels'], api['actors']
    if not levels.load_level(api['MAP']):
        raise RuntimeError('Cannot open Porto')
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag('PortoCoast')]
    if old and not actors.destroy_actors(old):
        raise RuntimeError('Cannot replace coastal planting')
    plant(api,shrubs)
    if level.stat().st_mtime_ns != stamp or not levels.save_current_level():
        raise RuntimeError('Porto changed during planting or is locked. Retry with the latest map.')
    api['ue'].log(f'PORTO_COAST saved {len(shrubs)} shrubs')
