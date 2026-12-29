"""Porto31 installer. install() changes the current world in memory only. Standalone stages a test map."""
import os
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Maps/PortoGaia/TicketKiosk'
DEST='/Game/Pryors/Art/PortoGaia/TicketKiosk'
LEVEL='/Game/Pryors/Maps/PortoGaia'
TRIAL=LEVEL+'31Contact'
TAG='Porto31'
NAME='SM_TicketKiosk'
LIB=u.EditorAssetLibrary
ACT=u.get_editor_subsystem(u.EditorActorSubsystem)
SYS=u.SystemLibrary
TRACE=(u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,False)

def put(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def build():
    tools=u.AssetToolsHelpers.get_asset_tools()
    sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    SYS.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    def asset(name,ext,options=None):
        task=put(u.AssetImportTask(),filename=str(SRC/(name+ext)),destination_path=DEST,destination_name=name,
                 automated=True,save=False,replace_existing=True,replace_existing_settings=True)
        if options:put(task,options=options)
        tools.import_asset_tasks([task])
        assert task.get_editor_property('imported_object_paths'),name
        return LIB.load_asset(DEST+'/'+name)
    edit=u.MaterialEditingLibrary
    name='M_TicketKiosk'
    path=DEST+'/'+name
    if LIB.does_asset_exist(path):
        mat=LIB.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:mat=tools.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    c=u.TextureCompressionSettings
    s=u.MaterialSamplerType
    p=u.MaterialProperty
    for i,(tag,compression,sampler,channels) in enumerate([
        ('Color',c.TC_DEFAULT,s.SAMPLERTYPE_COLOR,[('RGB',p.MP_BASE_COLOR)]),
        ('Normal',c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL,[('RGB',p.MP_NORMAL)]),
        ('ORM',c.TC_MASKS,s.SAMPLERTYPE_MASKS,[('R',p.MP_AMBIENT_OCCLUSION),('G',p.MP_ROUGHNESS),('B',p.MP_METALLIC)])]):
        tex=asset('T_Kiosk_'+tag,'.png')
        put(tex,srgb=i==0,compression_settings=compression,flip_green_channel=i==1)
        if not i:put(tex,never_stream=True,max_texture_size=1024)
        assert LIB.save_loaded_asset(tex,False)
        sample=put(edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-500,i*380),texture=tex,sampler_type=sampler)
        for pin,prop in channels:assert edit.connect_material_property(sample,pin,prop)
    edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    assert LIB.save_loaded_asset(mat,False)
    opt=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
            mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
            import_materials=False,import_textures=False,import_animations=False)
    put(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
        generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh=asset(NAME,'.fbx',opt)
    for i in [1,2]:assert sm.import_lod(mesh,i,str(SRC/f'{NAME}_LOD{i}.fbx'))==i
    assert sm.set_lod_screen_sizes(mesh,[1.,.31,.10])
    mesh.set_material(0,mat)
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    boxes=[]
    for z,r,h in [(135,113,282),(284,146,16),(336,104,88),(395,73,30),(443,32,64)]:
        for yaw in (0,45,90,135):
            boxes.append(put(u.KBoxElem(),center=u.Vector(0,0,z),rotation=u.Rotator(yaw=yaw),x=2*r,y=.825*r,z=h))
    put(agg,box_elems=boxes,convex_elems=[])
    put(body,agg_geom=agg)
    bounds=mesh.get_bounding_box()
    u.log(f'PORTO31 bounds {bounds.min} {bounds.max} triangles {[mesh.get_num_triangles(i) for i in range(3)]}')
    assert 147<bounds.max.x<160 and 550<bounds.max.z<554
    assert LIB.save_loaded_asset(mesh,False)

def owned():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]

def pt(x,y,z):
    return u.Vector(28650+x,-53600+y,4480+z)

def install(proxy=True):
    assert proxy,'The standalone mesh did not block after reload. Use the independent contacts.'
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() in ('PortoGaia','PortoGaia31Test','PortoGaia31Contact')
    mesh=LIB.load_asset(DEST+'/'+NAME)
    assert mesh and mesh.get_material(0)
    old=owned()
    if old:assert ACT.destroy_actors(old)
    samples=[]
    for x in (-110,0,110):
        for y in (-110,0,110):
            hit=SYS.line_trace_single(world,pt(x,y,100),pt(x,y,-100),*TRACE)
            assert hit,(x,y)
            samples.append(hit.to_tuple()[4].z)
    u.log(f'PORTO31 ground {samples}')
    assert max(samples)-min(samples)<8 and abs(samples[4]-4480)<12
    actor=ACT.spawn_actor_from_class(u.StaticMeshActor,u.Vector(28650,-53600,samples[4]+1.5))
    actor.set_actor_label('Porto31_TicketKiosk')
    put(actor,tags=[u.Name(TAG)])
    comp=actor.static_mesh_component
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('NoCollision')
    put(comp,streaming_distance_multiplier=3.)
    # Use the same independent octagonal contact volumes on all visible mesh levels.
    batch=ACT.spawn_actor_from_class(u.PryorsScenery,actor.get_actor_location())
    batch.set_actor_label('Porto31_Contact')
    put(batch,tags=[u.Name(TAG)])
    pieces=batch.get_editor_property('pieces')
    pieces.set_static_mesh(LIB.load_asset('/Engine/BasicShapes/Cube'))
    put(pieces,hidden_in_game=True)
    pieces.set_cast_shadow(False)
    batch.set_actor_enable_collision(True)
    pieces.set_collision_profile_name('BlockAll')
    pieces.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
    transforms=[u.Transform(location=u.Vector(0,0,z),rotation=u.Rotator(yaw=yaw),scale=u.Vector(r*.02,r*.00825,h*.01))
                for z,r,h in [(135,113,282),(284,146,16),(336,104,88),(395,73,30),(443,32,64)]
                for yaw in (0,45,90,135)]
    pieces.add_instances(transforms,False,False,False)
    ACT.select_nothing()
    assert len(owned())==2
    return actor

def verify(world):
    SYS.execute_console_command(world,'AssetCompilingManager.FinishAllCompilation')
    group=owned()
    assert len(group)==2
    shell=next(a for a in group if a.get_actor_label()==TAG+'_TicketKiosk')
    comp=shell.static_mesh_component
    u.log(f'PORTO31 shell bounds {shell.get_actor_bounds(False)} solid={comp.is_query_collision_enabled()} enabled={shell.get_actor_enable_collision()}')
    batch=next(a for a in group if a.get_actor_label()==TAG+'_Contact')
    pieces=batch.get_editor_property('pieces')
    assert not comp.is_query_collision_enabled()
    assert pieces.is_query_collision_enabled() and pieces.get_instance_count()==20
    assert pieces.get_editor_property('hidden_in_game')
    u.log(f'PORTO31 contact bounds {batch.get_actor_bounds(False)}')
    floor=SYS.line_trace_single(world,pt(220,0,100),pt(220,0,-100),*TRACE)
    lamp=SYS.capsule_trace_single(world,pt(320,-1200,110),pt(100,-1200,110),42,96,*TRACE)
    simple=SYS.line_trace_single(world,pt(230,0,110),pt(0,0,110),*TRACE)
    complex_hit=SYS.line_trace_single(world,pt(230,0,110),pt(0,0,110),TRACE[0],True,*TRACE[2:])
    u.log(f'PORTO31 controls floor={bool(floor)} lamp={bool(lamp)} simple={bool(simple)} complex={bool(complex_hit)}')
    assert floor,'Ground collision unavailable in test world'
    for x in (194,234,274,314):
        hit=SYS.capsule_trace_single(world,pt(x,-350,111),pt(x,350,111),42,96,*TRACE)
        assert not hit,(x,hit.to_tuple() if hit else '')
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
        hit=SYS.capsule_trace_single(world,pt(dx*230,dy*230,110),pt(0,0,110),42,96,*TRACE)
        assert hit,(dx,dy)
        p=hit.to_tuple()[4]
        u.log(f'PORTO31 contact {p}')
        assert abs(abs(p.x-28650)+abs(p.y+53600)-42-113)<1
    u.log('PORTO31 204 cm pedestrian route and four blocking contacts PASS')

def cameras():
    for name,p,t in [('Near',(385,85,165),(111,0,163)),('Full',(630,-75,170),(0,0,261)),('Far',(1730,425,170),(0,0,246))]:
        actor=ACT.spawn_actor_from_class(u.CameraActor,pt(*p),u.MathLibrary.find_look_at_rotation(pt(*p),pt(*t)))
        actor.rename(TAG+name)
        actor.set_actor_label(TAG+name)
        put(actor.get_component_by_class(u.CameraComponent),field_of_view=94.,constrain_aspect_ratio=False)
    ACT.select_nothing()

if __name__=='__main__' and os.getenv('PORTO31_VERIFY'):
    verify(u.EditorLoadingAndSavingUtils.load_map(TRIAL))
elif __name__=='__main__':
    if not os.getenv('PORTO31_SKIP_IMPORT'):build()
    ed=u.EditorLoadingAndSavingUtils
    world=ed.load_map(LEVEL)
    assert world and ed.save_map(world,TRIAL)
    world=ed.load_map(TRIAL)
    install(proxy=True)
    install(proxy=True)
    cameras()
    assert world.get_name()==TRIAL.rsplit('/',1)[1] and ed.save_map(world,TRIAL)
    assert ed.load_map(LEVEL)
    world=ed.load_map(TRIAL)
    names=[a.get_name() for a in ACT.get_all_level_actors() if a.get_name().startswith(TAG)]
    u.log(f'PORTO31 cameras {names}')
    verify(world)
    u.log('PORTO31 TRIAL PASS')
