"""Isolated street festival. Central calls place after squares and Porto35."""
import os
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Maps/PortoGaia/StreetFestival'
DEST='/Game/Pryors/Art/PortoGaia/StreetFestival'
LEVEL='/Game/Pryors/Maps/PortoGaia'
TRIAL='/Game/Pryors/Maps/Porto33/PortoGaia'
TAG='Porto33'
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
    name='M_Festival'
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
        tex=asset('T_Festival_'+tag,'.png')
        put(tex,srgb=i==0,compression_settings=compression,flip_green_channel=i==1)
        assert LIB.save_loaded_asset(tex,False)
        sample=put(edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-500,i*380),texture=tex,sampler_type=sampler)
        for pin,prop in channels:assert edit.connect_material_property(sample,pin,prop)
    edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    assert LIB.save_loaded_asset(mat,False)
    import_meshes(mat,asset,('Table','Red','Green','Flags','Grill'))

def import_meshes(mat,asset,keys):
    sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    opt=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
            mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
            import_materials=False,import_textures=False,import_animations=False)
    put(opt.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
        generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    for key in keys:
        NAME='SM_Festival'+key
        mesh=asset(NAME,'.fbx',opt)
        for i in [1,2]:assert sm.import_lod(mesh,i,str(SRC/f'{NAME}_LOD{i}.fbx'))==i
        assert sm.set_lod_screen_sizes(mesh,[1.,.16,.045])
        mesh.set_material(0,mat)
        bounds=mesh.get_bounding_box()
        u.log(f'PORTO33 bounds {key} {bounds.min} {bounds.max} triangles {[mesh.get_num_triangles(i) for i in range(3)]}')
        # Concurrent read-only games can keep a package open on Windows.
        for attempt in range(18 if os.getenv('PORTO33_REFRESH') else 1):
            if LIB.save_loaded_asset(mesh,False):
                break
            import time
            time.sleep(6)
        else:
            raise RuntimeError(f'Cannot save {NAME}')

def contacts(key):
    if key=='Table':
        return [(0,0,30,376,84,100)]+[(0,y,10,375,31,74) for y in (-69,69)]
    if key=='Grill':
        return [(0,0,43,170,75,106)]
    if key=='Flags':
        return [(0,y,240-y*.22,10,10,502) for y in (-280,280)]
    return [(0,0,35,374,217,140),(0,0,278,425,260,78),(0,-107,173,364,5,170)]

def owned():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]

def layout():
    for x in (-45,-39,-33):
        yield 'Red',x,-210,0
        yield 'Green',x,-192,180
        yield 'Grill',x,-207.85,0
        yield 'Table',x,-205.05,0
        yield 'Table',x,-196.95,0
    for x in (-47,-43,-39,-35,-31):
        yield 'Flags',x,-201,0

def ground(world,x,y):
    hit=SYS.line_trace_single(world,u.Vector(x*100,y*100,1600),u.Vector(x*100,y*100,200),*TRACE)
    assert hit,(x,y)
    z=hit.to_tuple()[4].z
    assert 500<z<1250,(x,y,z)
    return z

def place():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name()=='PortoGaia'
    old=owned()
    if old:assert ACT.destroy_actors(old)
    rows=[(k,x,y,yaw,ground(world,x,y)) for k,x,y,yaw in layout()]
    transforms=[]
    for i,(k,x,y,yaw,z) in enumerate(rows):
        mesh=LIB.load_asset(DEST+'/SM_Festival'+k)
        assert mesh and mesh.get_material(0)
        actor=ACT.spawn_actor_from_class(u.StaticMeshActor,u.Vector(x*100,y*100,z+1),u.Rotator(yaw=yaw))
        actor.set_actor_label(f'Porto33_{k}_{i}')
        put(actor,tags=[u.Name(TAG)])
        comp=actor.static_mesh_component
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name('NoCollision')
        put(comp,streaming_distance_multiplier=2.)
        sign=-1 if yaw else 1
        for dx,dy,dz,w,d,h in contacts(k):
            point=u.Vector(x*100+dx*sign,y*100+dy*sign,z+1+dz)
            transforms.append(u.Transform(location=point,scale=u.Vector(w/100,d/100,h/100)))
    # Keep one persistent contact batch, independent of mesh reimports and LOD changes.
    proxy=ACT.spawn_actor_from_class(u.PryorsScenery,u.Vector(0,0,0))
    proxy.set_actor_label('Porto33_Contacts')
    put(proxy,tags=[u.Name(TAG)])
    pieces=proxy.get_editor_property('pieces')
    pieces.set_static_mesh(LIB.load_asset('/Engine/BasicShapes/Cube'))
    put(pieces,hidden_in_game=True)
    pieces.set_cast_shadow(False)
    proxy.set_actor_enable_collision(True)
    pieces.set_collision_profile_name('BlockAll')
    pieces.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
    pieces.add_instances(transforms,False,True,False)
    ACT.select_nothing()
    assert len(owned())==len(rows)+1
    u.log(f'PORTO33 rows {rows}')
    return rows

def verify(world):
    SYS.execute_console_command(world,'AssetCompilingManager.FinishAllCompilation')
    assert len(owned())==len(list(layout()))+1
    for a in owned():
        if a.get_actor_label()=='Porto33_Contacts':
            assert a.get_editor_property('pieces').get_instance_count()==sum(len(contacts(k)) for k,*_ in layout())
            continue
        p,e=a.get_actor_bounds(False)
        assert -4900<p.x-e.x and p.x+e.x<-2900 and -21400<p.y-e.y and p.y+e.y<-18800,(p,e)
        m=a.static_mesh_component.get_editor_property('static_mesh')
        assert m.get_material(0).get_name()=='M_Festival'
        pos=a.get_actor_location()
        if 'Flags' in m.get_name():
            for dy in (-280,280):
                start=pos+u.Vector(-60,dy,135)
                assert SYS.line_trace_single(world,start,start+u.Vector(120,0,0),*TRACE)
            continue
        h=SYS.line_trace_single(world,pos+u.Vector(0,0,390),pos+u.Vector(0,0,14),*TRACE)
        assert h,(a.get_actor_label(),pos)
    for y in (-202.58,-202,-201,-200,-199.42):
        def spot(x):return u.Vector(x*100,y*100,ground(world,x,y)+116)
        hit=SYS.capsule_trace_single(world,spot(-49),spot(-29),42,96,*TRACE)
        assert not hit,(y,hit.to_tuple() if hit else '')
    u.log('PORTO33 PASS 5 clear crossings, 25 solid contacts, 20 visible actors')
    return True

if __name__=='__main__' and os.getenv('PORTO33_REFRESH'):
    SYS.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    SYS.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    def update(name,ext,options):
        task=put(u.AssetImportTask(),filename=str(SRC/(name+ext)),destination_path=DEST,destination_name=name,
                 automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=options)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.get_editor_property('imported_object_paths'),name
        return LIB.load_asset(DEST+'/'+name)
    import_meshes(LIB.load_asset(DEST+'/M_Festival'),update,('Grill','Red','Green'))
    verify(u.EditorLoadingAndSavingUtils.load_map(LEVEL))
elif __name__=='__main__' and os.getenv('PORTO33_STAGE'):
    if not os.getenv('PORTO33_REUSE'):build()
    ed=u.EditorLoadingAndSavingUtils
    world=ed.load_map(LEVEL)
    assert world and ed.save_map(world,TRIAL)
    world=ed.load_map(TRIAL)
    assert world.get_path_name().startswith(TRIAL+'.')
    place()
    place()
    assert ed.save_map(world,TRIAL)
    assert ed.load_map(LEVEL)
    world=ed.load_map(TRIAL)
    u.log('PORTO33 reopened')
    verify(world)
