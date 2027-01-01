"""Build the approved Porto terrain with the shared city builder."""
import json
import struct
from math import atan2, degrees, dist, hypot
from collections import defaultdict


def streets(api, spawn_actor, joints=None):
    """Reuse the two existing collidable actors and leave the bank untouched."""
    path = api['ROOT']/'Assets/Maps/PortoGaia/River/streets.bin'
    bridge = '/Game/Pryors/Environments/PortoBridge/M_Bridge_'
    materials = ('Road', 'Setts', bridge+'Granite', bridge+'White', bridge+'Iron', bridge+'Road')
    batches = []
    with path.open('rb') as stream:
        for material in materials:
            count, = struct.unpack('<I', stream.read(4))
            block = stream.read(count*36)
            if not count or len(block) != count*36:
                raise ValueError('Incomplete street geometry')
            batches.append(block)
        if stream.read(1):
            raise ValueError('Unexpected street geometry')
    if joints is None:
        from porto_joints import access, landings
        plan = json.loads(path.with_name('layout.json').read_text('utf8'))
        joints = [*access(plan), *landings(plan)]
    for joint in joints:
        batches = joint.trim(batches)
    for layer, slots in ((1,(1,2)), (2,(0,3,4,5))):
        mesh = api['ue'].DynamicMesh()
        for index, slot in enumerate(slots):
            block = batches[slot]
            for offset in range(0,len(block),360000):
                api['merge'](mesh,list(struct.iter_unpack('<fff',block[offset:offset+360000])),index)
        assert mesh.get_triangle_count() == sum(len(batches[i])//36 for i in slots)
        original = api['ART']
        try:
            if not original.startswith('/Game/Developers/'):
                api['ART'] = original+'Quays/'
            api['save']('RiverGround'+str(layer),mesh,None,True,tuple(materials[i] for i in slots),spawn_actor)
        finally:
            api['ART'] = original


def ground(api, spawn_actor):
    ue=api['ue']
    folder=api['ROOT']/'Assets/Maps/PortoGaia/River'
    def read(name):
        return json.loads((folder/name).read_text(encoding='utf8'))
    data=read('terrain.json')
    layers=(folder/'surfaces.bin').read_bytes()
    cover=(folder/'cover.bin').read_bytes()
    pos=data['positions']
    vertices=list(zip(pos[::3],pos[2::3],pos[1::3]))
    indices=data['indices']
    assert len(layers)*3==len(indices) and len(cover)==len(layers)
    assert set(layers)=={0,1,2} and set(cover)=={0,1}
    # Keep an installed beach when refreshing the city's paving independently.
    coastal = spawn_actor
    if not coastal and 'assets' in api:
        existing = api['assets'].load_asset(api['ART']+'SM_RiverGround0')
        coastal = existing and len(existing.get_editor_property('static_materials')) >= 4
    if coastal:
        from porto_coast import build
        build(api,spawn_actor)
    else:
        from porto_ground_cuts import apply
        vertices,indices,layers,cover=apply(vertices,indices,layers,cover)
    streets(api, spawn_actor)
    if not coastal:
        layer, finishes = 0, ('Setts','Pad')
        mesh=ue.DynamicMesh()
        batches=[[] for _ in finishes]
        for i,k in enumerate(layers):
            if k!=layer:continue
            slot=cover[i]
            buf=batches[slot]
            a,b,c=(vertices[j] for j in indices[i*3:i*3+3])
            # The source exchanges Y and Z, reversing the triangle winding.
            buf.extend((a,b,c))
            if len(buf)>=30000:
                api['merge'](mesh,buf,slot)
                buf.clear()
        for slot,buf in enumerate(batches):
            api['merge'](mesh,buf,slot)
        assert mesh.get_triangle_count()==layers.count(layer)
        api['save']('RiverGround'+str(layer),mesh,None,True,finishes,spawn_actor)


def assemble(api):
    ground(api, True)
    ue=api['ue']
    folder=api['ROOT']/'Assets/Maps/PortoGaia/River'
    def read(name):
        return json.loads((folder/name).read_text(encoding='utf8'))
    plan=read('layout.json')
    groups=defaultdict(list)
    def box(color,x,y,z,w,d,h,yaw=0,pitch=0,solid=True):
        groups[color,solid,int(x//180),int(y//180)].append(api['transform'](x,y,z,w,d,h,yaw,pitch))
    box('wave',0,0,-.55,5000,5000,1,solid=False)
    reserved=set(read('game.json')['reserved'])
    for i,b in enumerate(plan['buildings']):
        if i in reserved:continue
        a,c,e,f=b['p'][:4]
        x,y=(a[0]+e[0])/2,(a[1]+e[1])/2
        w,d=dist(a,c),dist(c,e)
        yaw=degrees(atan2(c[1]-a[1],c[0]-a[0]))
        bottom=b['low']-1
        top=b['base']+b['floors']*3.35+.55
        box(('ivory','sand','salmon','oat','pearl')[i%5],x,y,(top+bottom)/2,w,d,top-bottom,yaw)
        for sign in (-1,1):
            box('terracotta',x+sign*(e[0]-c[0])/4,y+sign*(e[1]-c[1])/4,top+.65,hypot(d/2,1.3)+.3,w+.35,.24,yaw+90,-sign*degrees(atan2(1.3,d/2)))
            for j in range(max(1,int(w/3.5))):
                t=(j+.5)/max(1,int(w/3.5))-.5
                for floor in range(b['floors']):
                    box('shade',x+t*(c[0]-a[0])+sign*(e[0]-c[0])*.501,y+t*(c[1]-a[1])+sign*(e[1]-c[1])*.501,b['base']+floor*3.35+1.85,1.2,.12,1.85,yaw,solid=False)
    from types import SimpleNamespace
    import porto_joints
    porto_joints.assemble(SimpleNamespace(**api),porto_joints.access(plan))
    from porto_bridge import assemble_bridge
    assemble_bridge(api, plan)
    import porto_asphalt
    porto_asphalt.restore(api)
    cube=api['load']('/Engine/BasicShapes/Cube')
    for (color,solid,x,y),items in groups.items():
        api['group'](f'Porto {color} {x} {y}',cube,api['load'](api['CLAY']+'M_'+color),items,solid_block=solid,reach_m=180 if color=='shade' and not solid else 0)
    for entry in read('arrivals.json'):
        x,y,z,yaw=entry['slots'][1]
        api['spawn'](ue.PlayerStart,'Arrival '+str(entry['id']),x,y,z+1.05,yaw=yaw,extra=['PortoRiver'])
    from porto_installations import place_sites
    place_sites(read('installations.json'))
