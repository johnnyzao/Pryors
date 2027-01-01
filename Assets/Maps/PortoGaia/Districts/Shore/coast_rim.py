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
JOINED = '/Game/Pryors/Art/PortoEdge/joined08/SM_RiverGround0'
QUAYS = '/Game/Pryors/Art/PortoGaia/River/Quays/SM_RiverGround'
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


def outer(info):
    header,raw=gzip.decompress((HERE/'outer.gz').read_bytes()).split(b'\n',1)
    ext=json.loads(header)
    require(ext['source']==info['path'] and hashlib.sha256(raw).hexdigest()==ext['sha256'],'outer survey mismatch')
    dest=REV+'Outer'+ext['sha256'][:14]
    size=sum(ext['batches'])*36
    require(len(raw)-size==sum(ext['batches'][4:])*24,'dune mask length')
    return dict(info,**dict(ext,plants=info['plants']+ext['plants'],mask=raw[size:],
                path=dest+'/SM_RiverGround0')),raw[:size]


def materials(info):
    return ['/Game/Pryors/Environments/Ground/M_Ground_'+m for m in SLOTS]+[
        info['path'].rsplit('/',1)[0]+'/M_Dune']*min(3,len(info['batches'])-4)+[info['path'].rsplit('/',1)[0]+'/M_WeatheredStone']*int(len(info['batches'])==8)


def path(obj):
    return obj.get_path_name().split('.')[0] if obj else ''


def xyz(v):
    return v.x,v.y,v.z


def check_mesh(ue,asset,info):
    if len(info['batches'])==4 and path(asset).startswith(REV+'Outer'):
        info,_=outer(info)
    require(path(asset) == info['path'], 'wrong bank asset')
    require(asset.get_num_triangles(0) == sum(info['batches']), 'LOD0 triangle count')
    flag = asset.get_editor_property('body_setup').get_editor_property('collision_trace_flag')
    require(flag == ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, 'bank collision mismatch')
    for i,name in enumerate(materials(info)):
        require(path(asset.get_material(i)) == name,name)


def dune_normals(data, first):
    """Average adjacent face normals by position across all three dune slots."""
    vectors={}
    for tri in struct.iter_unpack('<9f',memoryview(data)[first:]):
        a,b,c=tri[:3],tri[3:6],tri[6:]
        x,y,z=(c[i]-a[i] for i in range(3))
        u,v,w=(b[i]-a[i] for i in range(3))
        normal=(y*w-z*v,z*u-x*w,x*v-y*u)
        for point in (a,b,c):
            total=vectors.setdefault(point,[0.,0.,0.])
            for i in range(3):
                total[i]+=normal[i]
    return {point:tuple(c/max(math.hypot(*n),1.e-12) for c in n) for point,n in vectors.items()}



def build(ue,info,data):
    name = info['path']
    lib = ue.EditorAssetLibrary
    if lib.does_asset_exist(name):
        asset = lib.load_asset(name)
        check_mesh(ue,asset,info)
        return asset
    materials_loaded = [lib.load_asset(m) for m in materials(info)]
    masks=iter(struct.iter_unpack('<ff',info.get('mask',b'')))
    require(all(materials_loaded), 'ground material missing')
    mesh = ue.DynamicMesh()
    offset = 0
    for slot,count in enumerate(info['batches']):
        if slot==4:
            mesh.set_per_face_normals()
            smooth=dune_normals(data,offset)
        for first in range(0,count,10000):
            size = min(count-first,10000)*36
            points = list(struct.iter_unpack('<fff',data[offset:offset+size]))
            offset += size
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p) for p in points]
            if slot>=4:
                buf.normals=[ue.Vector(*smooth[point]) for point in points]
            buf.uv0 = [ue.Vector2D(x/400,y/400) if slot<4 else ue.Vector2D(*next(masks)) for x,y,z in points]
            buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(points),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    if len(info["batches"])==4:
        mesh.set_per_face_normals()
    require(mesh.get_triangle_count() == sum(info['batches']), 'mesh append failed')
    settings = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    settings.enable_collision = False
    asset,result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,name,settings)
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    require(asset and result == ok, 'asset creation failed')
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials = True
    opts.new_materials,opts.new_material_slot_names = materials_loaded,list(SLOTS)+(["DuneStone","DuneGrass","DuneSand"] if "mask" in info else [])+(["WeatheredStone"] if len(materials_loaded)==8 else [])
    _,result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,ue.GeometryScriptMeshWriteLOD())
    require(result == ok, 'mesh copy failed')
    body = asset.get_editor_property('body_setup')
    body.set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    require(lib.save_loaded_asset(asset,False), 'asset save failed')
    check_mesh(ue,asset,info)
    return asset


def bank_info(ground,info):
    joined=path(ground.static_mesh_component.static_mesh)==JOINED
    require(not joined or ground.actor_has_tag('PortoOuterBeaches'),'missing joined bank tag')
    if ground.actor_has_tag('PortoOuterBeaches'):
        info,_=outer(info)
        if joined:
            info['path']=JOINED
    return info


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
    joined=path(by_label['RiverGround0'].static_mesh_component.static_mesh)==JOINED
    for i in range(3):
        actor = by_label['RiverGround'+str(i)]
        c = actor.static_mesh_component
        require(math.dist(xyz(actor.get_actor_location()),(0,0,0)) < .01,'ground origin')
        require(math.dist(xyz(actor.get_actor_scale3d()),(1,1,1)) < .00001,'ground scale')
        r = actor.get_actor_rotation()
        require(abs(r.pitch)+abs(r.yaw)+abs(r.roll)<.00001,'ground rotation')
        require(c.is_query_collision_enabled() and actor.get_actor_enable_collision(), 'ground collision')
        if i:
            street=path(c.static_mesh)
            require(street==QUAYS+str(i) or (not joined and street==BASE[:-1]+str(i)),'street layer replaced')
            require(not actor.actor_has_tag(TAG),'street ownership')
    ground = by_label['RiverGround0']
    c = ground.static_mesh_component
    ready = ground.actor_has_tag(TAG)
    require(ready or not installed,'untagged ground')
    info=bank_info(ground,info)
    if ready:
        check_mesh(ue,c.static_mesh,info)
    else:
        require(path(c.static_mesh) == BASE,'another bank revision is already installed')
    require(c.get_num_materials() == len(info['batches']) and c.get_editor_property('visible'), 'bank display')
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
    if not ground.actor_has_tag('PortoOuterBeaches'):
        extension,terrain=outer(info)
        import sys
        sys.path.insert(0,str(ROOT/'Tools'))
        from porto_sand import dunes
        dunes(extension['path'].rsplit('/',1)[0])
        mesh=build(ue,extension,terrain)
        ground.modify()
        ground.static_mesh_component.modify()
        ground.static_mesh_component.set_static_mesh(mesh)
        ground.set_editor_property('tags',list(ground.tags)+[ue.Name('PortoOuterBeaches')])
        for i,a in enumerate(plants):
            a.modify()
            parts=a.get_editor_property('pieces')
            parts.modify()
            for x,y,z,scale,yaw in extension['plants'][len(info['plants'])+i::2]:
                tr=ue.Transform(location=ue.Vector(100*x,100*y,100*z),
                    rotation=ue.Rotator(yaw=yaw),scale=ue.Vector(scale,scale,scale))
                parts.add_instance(tr,world_space=True)
    return verify(world)


def verify(world):
    """Run after reloading the saved level, and compare with the return value of place."""
    import unreal as ue
    info,_ = read()
    ground,_,_ = owned(ue,world,info,True)
    info=bank_info(ground,info)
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
