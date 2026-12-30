"""Install the surveyed rim in the currently loaded Porto level. The caller saves it."""
from pathlib import Path
import gzip
import hashlib
import json
import math
import struct

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
TAG = 'PortoCoastRim'
BASE = '/Game/Pryors/Art/PortoGaia/River/SM_RiverGround0'
REV = '/Game/Pryors/Art/PortoGaia/CoastRim/'
SLOTS = ('Setts', 'Pad', 'Sand', 'Reef')
PLANTS = ('Rosemary', 'Shrub')


def require(condition, detail):
    if not condition:
        raise RuntimeError(f'{TAG}: {detail}')


def read():
    raw = gzip.decompress((HERE/'coast_rim.bin.gz').read_bytes())
    header, data = raw.split(b'\n',1)
    info = json.loads(header)
    require(hashlib.sha256(data).hexdigest() == info['sha256'], 'corrupt terrain')
    require(len(info['batches']) == 4 and len(data) == sum(info['batches'])*36, 'triangle count')
    for name,expected in info['inputs'].items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected, 'rebuild after changing '+name)
    info['path'] = REV+'R'+hashlib.sha256(raw).hexdigest()[:14]+'/SM_RiverGround0'
    return info,data


def path(obj):
    return obj.get_path_name().split('.')[0] if obj else ''


def xyz(v):
    return v.x,v.y,v.z


def check_mesh(ue,asset,info):
    require(path(asset) == info['path'], 'wrong bank asset')
    require(asset.get_num_triangles(0) == sum(info['batches']), 'LOD0 triangle count')
    flag = asset.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
    require(flag == ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, 'bank collision mismatch')
    for i,name in enumerate(SLOTS):
        require(path(asset.get_material(i)) == '/Game/Pryors/Environments/Ground/M_Ground_'+name, name)


def build(ue,info,data):
    name = info['path']
    lib = ue.EditorAssetLibrary
    if lib.does_asset_exist(name):
        asset = lib.load_asset(name)
        check_mesh(ue,asset,info)
        return asset
    materials = [lib.load_asset('/Game/Pryors/Environments/Ground/M_Ground_'+m) for m in SLOTS]
    require(all(materials), 'ground material missing')
    mesh = ue.DynamicMesh()
    offset = 0
    for slot,count in enumerate(info['batches']):
        for first in range(0,count,10000):
            size = min(count-first,10000)*36
            points = list(struct.iter_unpack('<fff',data[offset:offset+size]))
            offset += size
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p) for p in points]
            buf.uv0 = [ue.Vector2D(x/400,y/400) for x,y,z in points]
            buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(points),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    mesh.set_per_face_normals()
    require(mesh.get_triangle_count() == sum(info['batches']), 'mesh append failed')
    settings = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    settings.enable_collision = False
    asset,result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,name,settings)
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    require(asset and result == ok, 'asset creation failed')
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials = True
    opts.new_materials,opts.new_material_slot_names = materials,list(SLOTS)
    _,result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,ue.GeometryScriptMeshWriteLOD())
    require(result == ok, 'mesh copy failed')
    body = asset.get_editor_property('body_setup')
    body.set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    require(lib.save_loaded_asset(asset,False), 'asset save failed')
    check_mesh(ue,asset,info)
    return asset


def owned(ue,world,info,installed):
    require(world and world == ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(), 'unexpected world')
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    by_label = {}
    for a in actors:
        label = a.get_actor_label()
        if label in ('RiverGround0','RiverGround1','RiverGround2','Porto coast Rosemary','Porto coast Shrub'):
            require(label not in by_label and a.get_world() == world and a.actor_has_tag('FozWorld'),label)
            by_label[label] = a
        elif a.actor_has_tag(TAG):
            raise RuntimeError(f'Unexpected owner of {TAG}: {label}')
    require(len(by_label) == 5,'ground or coast actor missing')
    for i in range(3):
        actor = by_label['RiverGround'+str(i)]
        c = actor.static_mesh_component
        require(math.dist(xyz(actor.get_actor_location()),(0,0,0)) < .01,'ground origin')
        require(math.dist(xyz(actor.get_actor_scale3d()),(1,1,1)) < .00001,'ground scale')
        r = actor.get_actor_rotation()
        require(abs(r.pitch)+abs(r.yaw)+abs(r.roll)<.00001,'ground rotation')
        require(c.is_query_collision_enabled() and actor.get_actor_enable_collision(), 'ground collision')
        if i:
            require(path(c.static_mesh) == BASE[:-1]+str(i),'street layer replaced')
            require(not actor.actor_has_tag(TAG),'street ownership')
    ground = by_label['RiverGround0']
    c = ground.static_mesh_component
    ready = ground.actor_has_tag(TAG)
    require(ready or not installed,'untagged ground')
    if ready:
        check_mesh(ue,c.static_mesh,info)
    else:
        require(path(c.static_mesh) == BASE,'another bank revision is already installed')
    require(c.get_num_materials() == 4 and c.get_editor_property('visible'), 'bank display')
    for i,name in enumerate(SLOTS):
        require(c.get_material(i).get_name() == 'M_Ground_'+name, 'overridden slot '+name)
    plants = []
    for i,kind in enumerate(PLANTS):
        a = by_label['Porto coast '+kind]
        require(a.actor_has_tag('PortoCoast') and a.actor_has_tag(TAG) == ready,kind+' ownership')
        parts = a.get_editor_property('pieces')
        require(parts.static_mesh.get_name() == 'SM_'+kind, 'plant mesh')
        rows = info['plants' if ready else 'old_plants'][i::2]
        require(parts.get_instance_count() == len(rows), 'plant count')
        for j,(x,y,z,scale,yaw) in enumerate(rows):
            p = parts.get_instance_transform(j,world_space=True)
            require(math.dist(xyz(p.translation),(100*x,100*y,100*z)) < .15, f'{kind} position {j}')
            require(math.dist(xyz(p.scale3d),(scale,)*3) < .001, f'{kind} scale {j}')
        plants.append(a)
    return ground,plants,ready


def tag(ue,a):
    a.set_editor_property('tags',list(a.tags)+[ue.Name(TAG)])


def place(ue):
    """Reuse the one collidable bank actor. No level saves or changes to street assets."""
    info,data = read()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    ground,plants,ready = owned(ue,world,info,False)
    if not ready:
        mesh = build(ue,info,data)
        ground.modify()
        c = ground.static_mesh_component
        c.modify()
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('BlockAll')
        c.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        ground.set_actor_enable_collision(True)
        tag(ue,ground)
        for i,a in enumerate(plants):
            a.modify()
            parts = a.get_editor_property('pieces')
            parts.modify()
            rows = info['plants'][i::2]
            for j,(x,y,z,scale,yaw) in enumerate(rows):
                tr = ue.Transform(location=ue.Vector(100*x,100*y,100*z),
                    rotation=ue.Rotator(yaw=yaw),scale=ue.Vector(scale,scale,scale))
                require(parts.update_instance_transform(j,tr,True,j+1==len(rows),True),'plant update')
            tag(ue,a)
    return verify(world)


def verify(world):
    """Run after reloading the saved level, and compare with the return value of place."""
    import unreal as ue
    info,_ = read()
    ground,_,_ = owned(ue,world,info,True)
    c = ground.static_mesh_component
    require(c.get_collision_enabled() == ue.CollisionEnabled.QUERY_AND_PHYSICS, 'bank physics')
    for i,(x,y,z) in enumerate(info['probes']):
        for use_complex in (False,True):
            hit = ue.SystemLibrary.line_trace_single(world,ue.Vector(100*x,100*y,100*z+25),
                ue.Vector(100*x,100*y,100*z-25),ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
                use_complex,[],ue.DrawDebugTrace.NONE,False)
            require(hit and abs(hit.to_tuple()[5].z-100*z)<1.,f'floor {i} complex {use_complex} at {x},{y},{z}')
    return dict(tag=TAG,asset=info['path'],triangles=sum(info['batches']),
        instances=len(info['plants']),traces=2*len(info['probes']))
