"""Install Aliados on the loaded map. Only stage() saves, exclusively to the private map."""
import gzip, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path
import unreal as ue

ROOT=Path(__file__).resolve().parents[1]
RIVER=ROOT/'Assets/Maps/PortoGaia/River'
sys.dont_write_bytecode=True
sys.path.insert(0,str(RIVER/'Facades'))
import facades

LIB=ue.EditorAssetLibrary
ENV='/Game/Pryors/Environments/'
TARGET='/Game/Pryors/Art/PortoGaia/Porto09/SM_Porto09_'
SRC='/Game/Pryors/Maps/PortoGaia'
DEST='/Game/Pryors/Maps/Porto09/PortoGaia'
ACTORS=ue.get_editor_subsystem(ue.EditorActorSubsystem)
TAG='Porto09'
LOT=json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings'][422]
A,B,C=LOT['p'][:3]
X,Y=[(p+q)/2 for p,q in zip(A,C)]
YAW=math.atan2(A[1]-B[1],A[0]-B[0])
MATERIALS=dict(Block='/Game/Pryors/Art/Town/PortoV3/M_PortoGranite',
               Patina=ENV+'Interiors/PortoA1/M_A1_Patina',
               Roof=facades.TOWN+'Roof_shade',Trim=ENV+'PortoBridge/M_Bridge_Granite',
               Glass='/Game/Pryors/Art/Arrival/MI_glass_dark',Iron=ENV+'PortoBridge/M_Bridge_Iron',
               Oak=ENV+'Pharmacy/MI_Pharmacy_wood',Dial=facades.TOWN+'Trim_cloud',
               Brass='/Game/Pryors/Equipment/MI_Equip_brass',Setts=ENV+'PortoBridge/M_Bridge_Walk')
def props(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def build(part,slots,boxes):
    mesh=ue.DynamicMesh()
    materials=[]
    for slot,(name,points) in enumerate(slots.items()):
        mat=LIB.load_asset(MATERIALS[name])
        assert mat,name
        materials.append(mat)
        for start in range(0,len(points),18000):
            chunk=points[start:start+18000]
            buf=ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[ue.Vector(*p[:3]) for p in chunk]
            buf.uv0=[ue.Vector2D(*p[3:]) for p in chunk]
            buf.triangles=[ue.IntVector(j,j+1,j+2) for j in range(0,len(chunk),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    mesh.set_per_face_normals()
    path=TARGET+part
    ok=ue.GeometryScriptOutcomePins.SUCCESS
    if LIB.does_asset_exist(path):
        asset=LIB.load_asset(path)
    else:
        opt=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_collision=False
        asset,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
        assert asset and result==ok,part
    opt=ue.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=materials
    opt.new_material_slot_names=list(slots)
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,ue.GeometryScriptMeshWriteLOD())
    assert result==ok
    if part in ('Hall','Joinery'):
        sizes=[(1.,1.),(.52,.38),(.21,.14)]
        settings=props(ue.StaticMeshReductionOptions(),auto_compute_lod_screen_size=False,
                       reduction_settings=[props(ue.StaticMeshReductionSettings(),percent_triangles=p,
                                                 screen_size=s) for p,s in sizes])
        assert ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).set_lods(asset,settings)==3
    body=asset.get_editor_property('body_setup')
    if boxes:
        shapes=[props(ue.KBoxElem(),center=ue.Vector(100*x,100*y,100*z),x=100*w,y=100*d,z=100*h,rotation=ue.Rotator(yaw=math.degrees(r))) for x,y,z,w,d,h,r in boxes]
        props(body,agg_geom=props(body.get_editor_property('agg_geom'),box_elems=shapes,convex_elems=[]))

    assert LIB.save_loaded_asset(asset,False)
    assert all(asset.get_material(i) for i in range(len(slots)))
    levels=[asset.get_num_triangles(i) for i in range(ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(asset))]
    ue.log(f'PORTO09 {part} tris={levels} slots={len(slots)} boxes={len(boxes)}')

def import_models():
    with gzip.open(RIVER.parent/'Porto09/geometry.json.gz','rt') as f:
        data=json.load(f)
    for part,slots in data['groups'].items():
        build(part,slots,data['boxes'].get(part,[]))

def point(x,y,z):
    return ue.Vector(100*(X+x*math.cos(YAW)-y*math.sin(YAW)),
                     100*(Y+x*math.sin(YAW)+y*math.cos(YAW)),100*(45+z))

def inventory():
    expected=defaultdict(list)
    for name,p in facades.parts(422,LOT):
        expected['Street',name].append(tuple(t*100 for t in p[:3]))
    expected['Porto','salmon'].append((100*X,100*Y,5147.5))
    for sign in (-1,1):
        dx,dy=[sign*(p-q) for p,q in zip(C,B)]
        expected['Porto','terracotta'].append((100*X+25*dx,100*Y+25*dy,5960))
        for j in range(9):
            t=(j+.5)/9-.5
            for k in range(4):
                expected['Porto','shade'].append((100*(X+t*(B[0]-A[0])+.501*dx),
                    100*(Y+t*(B[1]-A[1])+.501*dy),4685+335*k))
    found=defaultdict(list)
    counts=Counter()
    for a in ACTORS.get_all_level_actors():
        if not isinstance(a,ue.PryorsScenery):continue
        fields=a.get_actor_label().split()
        key=tuple(fields[:2])
        if len(fields)!=4 or key not in expected:continue
        c=a.get_editor_property('pieces')
        for i in range(c.get_instance_count()):
            p=c.get_instance_transform(i,world_space=True).translation
            if abs(p.x-X*100)>2100 or abs(p.y-Y*100)>1600:continue
            if any(math.dist((p.x,p.y,p.z),q)<.6 for q in expected[key]):
                found[a].append(i)
                counts[key]+=1
    for family in ('Street','Porto'):
        seen={k:v for k,v in counts.items() if k[0]==family}
        target={k:len(v) for k,v in expected.items() if k[0]==family}
        assert not seen or seen==target,(seen,target)
    ue.log('PORTO09 removed inventory '+str(counts))
    return found

def owned():
    return [a for a in ACTORS.get_all_level_actors() if a.actor_has_tag(TAG)]

def place():
    meshes={n:LIB.load_asset(TARGET+n) for n in ('Hall','Joinery','Apron','Aliados')}
    assert all(meshes.values())
    previous=owned()
    batches=inventory()
    assert any(a.get_actor_label().startswith('Porto salmon ') for a in batches) or len(previous)==4
    if previous:assert ACTORS.destroy_actors(previous)
    for a,items in batches.items():
        comp=a.get_editor_property('pieces')
        a.modify()
        comp.modify()
        for i in reversed(items):assert comp.remove_instance(i)
    for name,mesh in meshes.items():
        axis=name=='Aliados'
        pos=ue.Vector(-2200,-70100,4500) if axis else point(0,0,0)
        rot=ue.Rotator(yaw=0 if axis else math.degrees(YAW))
        a=ACTORS.spawn_actor_from_class(ue.StaticMeshActor,pos,rot)
        a.set_actor_label(TAG+'_'+name)
        a.set_editor_property('tags',[ue.Name(TAG),ue.Name('FozWorld')])
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('NoCollision' if name=='Joinery' else 'BlockAll')
        if name=='Joinery':
            c.set_cast_shadow(False)
            c.set_editor_property('ld_max_draw_distance',8500)
    ACTORS.select_nothing()
    assert len(owned())==4
    return 4

def verify(world):
    assert len(owned())==4 and not inventory()
    args=(ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    trace=ue.SystemLibrary.line_trace_single
    for i in range(7):
        y=9.6-i*.35
        hit=trace(world,point(0,y,2),point(0,y,-.4),*args)
        assert hit and abs(hit.to_tuple()[5].z-(4510+i*10))<2,(i,hit)
    for off in (-2,0,2):
        a,b=[ue.Vector(x+off*100,y,4610) for x,y in ((-2200,-70000),(-1600,-66100))]
        hit=ue.SystemLibrary.capsule_trace_single(world,a,b,42,96,*args)
        assert not hit,(off,hit.to_tuple())
    assert trace(world,point(0,9,2),point(0,5,2),*args)
    assert not ue.SystemLibrary.capsule_trace_single(world,point(0,11,1.1),point(7,11,1.1),42,96,*args)
    ue.log('PORTO09 PASS steps 7, crosswalk, three longitudinal routes and entrance barrier')

def stage():
    import_models()
    editor=ue.EditorLoadingAndSavingUtils
    world=editor.load_map(SRC)
    assert editor.save_map(world,DEST)
    world=editor.load_map(DEST)
    assert world and world.get_path_name().startswith(DEST+'.')
    assert place()==place()
    assert editor.save_map(world,DEST)
    ue.log('PORTO09 saved staged map')
    verify(editor.load_map(DEST))

if __name__=='__main__':
    stage()


