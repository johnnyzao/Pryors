"""Jardim do Morro. Asset import is separate from placement. Never saves a level."""
import gzip
import json
import math
import sys
from pathlib import Path
from collections import defaultdict, Counter
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
RIVER = ROOT / 'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode = True
sys.path.insert(0,str(RIVER/'Facades'))
import facades

LIB = ue.EditorAssetLibrary
ENV = '/Game/Pryors/Environments/'
TARGET = '/Game/Pryors/Art/PortoGaia/Porto01/SM_Porto01_'
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
TAG = 'Porto01'
LOTS = (467,468,469,470,471,472,474)
TURF = TARGET.rsplit('/',1)[0]+'/MI_Porto01_Turf'
MATERIALS = dict(Grass=TURF, Walk=ENV+'PortoBridge/M_Bridge_Walk',
                 Granite=ENV+'PortoBridge/M_Bridge_Granite', Bark=ENV+'Pharmacy/MI_Pharmacy_wood')
with gzip.open(RIVER.parent/'Porto01/garden.json.gz','rt') as f:
    DATA = json.load(f)
BATCHES = defaultdict(list)
for kind,x,y,z,scale,yaw in DATA['props']:
    BATCHES[kind].append((x,y,z,yaw,(scale,)*3))
    if kind in ('Bench','StreetLamp'):
        dims = (.62,1.8,.82) if kind=='Bench' else (.22,.22,5)
        BATCHES['Contact'].append((x,y,z+dims[2]/2,yaw,dims))

def turf():
    # The original Pipas surface is dry earth. Keep its parent and all shared assets intact.
    item = LIB.load_asset(TURF) if LIB.does_asset_exist(TURF) else LIB.duplicate_asset(ENV+'Pipas/MI_Pipas_Grass',TURF)
    texture = LIB.load_asset(ENV+'Ground/T_GroundTurf_BaseColor')
    assert item and texture
    edit = ue.MaterialEditingLibrary
    edit.set_material_instance_texture_parameter_value(item,'Surface',texture)
    for param in ('U Scale','V Scale'):
        edit.set_material_instance_scalar_parameter_value(item,param,1.0)
    edit.update_material_instance(item)
    assert edit.get_material_instance_texture_parameter_value(item,'Surface')==texture
    assert LIB.save_loaded_asset(item,False)
    return item

def refresh_turf():
    """Update only the garden surface slots, retaining geometry, collision and level tags."""
    item = turf()
    for part in ('Ground','Fronds'):
        mesh = LIB.load_asset(TARGET+part)
        slot = list(DATA['groups'][part]).index('Grass')
        assert mesh and mesh.get_material(slot).get_name() in ('MI_Pipas_Grass','MI_Porto01_Turf')
        mesh.set_material(slot,item)
        assert mesh.get_material(slot)==item and LIB.save_loaded_asset(mesh,False)
    ue.log('PORTO01 TURF PASS')

def import_models():
    turf()
    for part,slots in DATA['groups'].items():
        mesh = ue.DynamicMesh()
        materials = []
        for slot,(name,points) in enumerate(slots.items()):
            mat = LIB.load_asset(MATERIALS[name])
            assert mat,name
            materials.append(mat)
            for start in range(0,len(points),18000):
                chunk = points[start:start+18000]
                buf = ue.GeometryScriptSimpleMeshBuffers()
                buf.vertices = [ue.Vector(*p[:3]) for p in chunk]
                buf.uv0 = [ue.Vector2D(*p[3:]) for p in chunk]
                buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(chunk),3)]
                mesh.append_buffers_to_mesh(buf,slot)
        mesh.set_per_face_normals()
        path = TARGET+part
        ok = ue.GeometryScriptOutcomePins.SUCCESS
        if LIB.does_asset_exist(path):
            asset = LIB.load_asset(path)
        else:
            opt = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            opt.enable_collision = False
            asset,result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
            assert asset and result==ok,part
        opt = ue.GeometryScriptCopyMeshToAssetOptions()
        opt.replace_materials = True
        opt.new_materials = materials
        opt.new_material_slot_names = list(slots)
        _,result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,ue.GeometryScriptMeshWriteLOD())
        assert result==ok
        if part!='Fronds':
            asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert LIB.save_loaded_asset(asset,False)
        assert all(asset.get_material(i) for i in range(len(slots)))
        ue.log('Porto01 imported '+path)

def expected():
    buildings = json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings']
    for i in LOTS:
        b = buildings[i]
        assert b['kind']=='scenery'
        for name,p in facades.parts(i,b):
            yield ('Street',name),p[:3]
        a,c,e = b['p'][:3]
        x,y = [(p+q)/2 for p,q in zip(a,e)]
        top = b['base']+b['floors']*3.35+.55
        yield ('Porto',('ivory','sand','salmon','oat','pearl')[i%5]),(x,y,(top+b['low']-1)/2)
        n = max(1,int(math.dist(a,c)/3.5))
        for sign in (-1,1):
            dx,dy = [sign*(p-q) for p,q in zip(e,c)]
            yield ('Porto','terracotta'),(x+dx/4,y+dy/4,top+.65)
            for j in range(n):
                t = (j+.5)/n-.5
                for floor in range(b['floors']):
                    yield ('Porto','shade'),(x+t*(c[0]-a[0])+dx*.501,y+t*(c[1]-a[1])+dy*.501,b['base']+floor*3.35+1.85)

def inventory():
    targets = defaultdict(list)
    for key,p in expected():
        targets[key].append(tuple(t*100 for t in p))
    found = defaultdict(list)
    counts = Counter()
    for a in ACTORS.get_all_level_actors():
        if not isinstance(a,ue.PryorsScenery):continue
        fields = a.get_actor_label().split()
        key = tuple(fields[:2])
        if len(fields)!=4 or key not in targets:continue
        c = a.get_editor_property('pieces')
        for i in range(c.get_instance_count()):
            p = c.get_instance_transform(i,world_space=True).translation
            if not (-16000<p.x<-1300 and 26500<p.y<38000):continue
            if any(math.dist((p.x,p.y,p.z),q)<.6 for q in targets[key]):
                found[a].append(i)
                counts[key]+=1
    for family in ('Street','Porto'):
        seen = {k:v for k,v in counts.items() if k[0]==family}
        target = {k:len(v) for k,v in targets.items() if k[0]==family}
        assert not seen or seen==target,(seen,target)
    return found

def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]

def place():
    meshes = {n:LIB.load_asset(TARGET+n) for n in DATA['groups']}
    for n in BATCHES:
        folder = 'Interiors' if n in ('Bench','StreetLamp') else 'Pipas/TreesV2'
        meshes[n] = LIB.load_asset('/Engine/BasicShapes/Cube' if n=='Contact' else ENV+folder+'/SM_'+n)
    assert all(meshes.values())
    previous = owned()
    ready = any(a.get_actor_label()==TAG+'_Ground' and a.actor_has_tag('GaiaCableReady') for a in previous)
    remove = inventory()
    assert previous or any(a.get_actor_label().startswith('Porto ') for a in remove), 'Expected original Gaia shells'
    if previous:assert ACTORS.destroy_actors(previous)
    for a,items in remove.items():
        comp = a.get_editor_property('pieces')
        a.modify()
        comp.modify()
        for i in reversed(items):assert comp.remove_instance(i)
    for name,mesh in meshes.items():
        batch = name in BATCHES
        pos = ue.Vector(0,0,0) if batch else ue.Vector(-8500,31500,3500)
        a = ACTORS.spawn_actor_from_class(ue.PryorsScenery if batch else ue.StaticMeshActor,pos,ue.Rotator())
        a.set_actor_label(TAG+'_'+name)
        tags = [ue.Name(TAG),ue.Name('FozWorld')]
        if ready and name=='Ground':
            tags.append(ue.Name('GaiaCableReady'))
        a.set_editor_property('tags',tags)
        c = a.get_editor_property('pieces') if batch else a.static_mesh_component
        c.set_static_mesh(mesh)
        solid = name in ('Ground','Stone','Contact','Oak')
        c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        if solid:
            a.set_actor_enable_collision(True)
            c.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
            assert c.is_query_collision_enabled()
        if name=='Contact':
            c.set_editor_property('hidden_in_game',True)
            c.set_cast_shadow(False)
        if batch:
            transforms = [ue.Transform(location=ue.Vector(100*x,100*y,100*z),rotation=ue.Rotator(yaw=yaw),scale=ue.Vector(*dims)) for x,y,z,yaw,dims in BATCHES[name]]
            c.add_instances(transforms,False,False,False)
            assert c.get_instance_count()==len(transforms)
    ACTORS.select_nothing()
    assert len(owned())==len(meshes)
    return len(meshes)

def verify(world):
    actors = owned()
    names = set(DATA['groups'])|set(BATCHES)
    assert len(actors)==len(names) and not inventory()
    assert {a.get_actor_label() for a in actors}=={TAG+'_'+n for n in names}
    for a in actors:
        name = a.get_actor_label().split('_',1)[1]
        if name in BATCHES:
            assert a.get_editor_property('pieces').get_instance_count()==len(BATCHES[name])
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    for x,y,z in DATA['checks']:
        hit = ue.SystemLibrary.line_trace_single(world,ue.Vector(x*100,y*100,z*100+80),ue.Vector(x*100,y*100,z*100-50),*args)
        assert hit and abs(hit.to_tuple()[5].z-z*100)<3,(x,y,z,hit)
    ue.log('PORTO01 PASS ground, batches and shell exclusions')

def dry_run():
    world = ue.EditorLoadingAndSavingUtils.load_map('/Game/Pryors/Maps/PortoGaia')
    assert world and place()==place()
    verify(world)

if __name__=='__main__':
    import_models()
    dry_run()
