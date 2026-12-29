"""Porto17 installer. install() changes the current world in memory only. No level saves."""

from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Maps/PortoGaia/Tram213'
DEST='/Game/Pryors/Art/PortoGaia/Tram213'
LEVEL='/Game/Pryors/Maps/PortoGaia'

TAG='Porto17'
NAME='SM_Tram213'
MESH=DEST+'/'+NAME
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
    name='M_Tram213'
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
        tex=asset('T_Tram213_'+tag,'.png')
        put(tex,srgb=i==0,compression_settings=compression,flip_green_channel=i==1)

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
    assert sm, 'Static mesh editor subsystem required'
    if hasattr(sm,'import_lod'):
        for i in (1,2):
            assert sm.import_lod(mesh,i,str(SRC/f'{NAME}_LOD{i}.fbx'))==i
        assert sm.set_lod_screen_sizes(mesh,[1.,.37,.13])
    else:
        raise RuntimeError('Use -ExecutePythonScript for authored tram LODs')
    glass=LIB.load_asset('/Game/Pryors/Environments/Interiors/M_ShopGlass')
    assert glass
    slots=mesh.get_editor_property('static_materials')
    assert len(slots)==2
    for i,slot in enumerate(slots):
        key=str(slot.get_editor_property('material_slot_name')).lower()
        mesh.set_material(i,{'shopglass':glass,'tram213':mat}[key])
    bounds=mesh.get_bounding_box()
    assert abs(bounds.max.x-870)<1 and abs(bounds.max.z-583)<1,bounds
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    # The rail heads are flush scenery. Only the closed car and wire poles block.
    pole_y=139 if bounds.max.y>145 else -139
    boxes=[put(u.KBoxElem(),center=u.Vector(x,y,z),x=w,y=d,z=h)
           for x,y,z,w,d,h in [
               (0,0,180,974,240,258),(0,0,324,750,129,30),
               (0,0,26,360,195,52),(-846,pole_y,290,15,15,584),(846,pole_y,290,15,15,584)]]
    put(agg,box_elems=boxes,convex_elems=[])
    put(body,agg_geom=agg,collision_trace_flag=u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    assert LIB.save_loaded_asset(mesh,False)
    u.log(f'PORTO17 imported {[mesh.get_num_triangles(i) for i in range(3)]}')
    return mesh

import_model=build

def owned():
    return [a for a in ACT.get_all_level_actors() if a.actor_has_tag(TAG)]

def pt(x,y,z):
    return u.Vector(31000+x,-56750+y,4500+z)

def install():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name()=='PortoGaia'
    mesh=LIB.load_asset(MESH) if LIB.does_asset_exist(MESH) else build()
    old=owned()
    assert all(isinstance(a,u.StaticMeshActor) and a.static_mesh_component.static_mesh==mesh for a in old)
    for x in (-870,-490,0,490,870):
        for y in (-145,0,145):
            hit=SYS.line_trace_single(world,pt(x,y,100),pt(x,y,-70),TRACE[0],False,old,*TRACE[3:])
            assert hit and abs(hit.to_tuple()[4].z-4500)<3,(x,y)
    actor=ACT.spawn_actor_from_object(mesh,pt(0,0,1.5))
    assert actor
    actor.set_actor_label('Porto17_Tram213')
    put(actor,tags=[u.Name(TAG)])
    actor.set_actor_enable_collision(True)
    comp=actor.static_mesh_component
    comp.set_collision_profile_name('BlockAll')
    comp.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
    if old:assert ACT.destroy_actors(old)
    ACT.select_nothing()
    assert len(owned())==1
    return actor

place=install

def verify(world):
    actor,=owned()
    comp=actor.static_mesh_component
    mesh=comp.static_mesh
    assert mesh==LIB.load_asset(MESH) and comp.is_query_collision_enabled()
    assert all(mesh.get_material(i) for i in range(2))
    assert mesh.get_num_triangles(0)>mesh.get_num_triangles(1)>mesh.get_num_triangles(2)>0
    assert len(mesh.get_editor_property('body_setup').get_editor_property('agg_geom').get_editor_property('box_elems'))==5
    for x,y in [(680,0),(-680,0),(0,270),(0,-270)]:
        hit=SYS.line_trace_single(world,pt(x,y,125),pt(0,0,125),*TRACE)
        assert hit and abs((hit.to_tuple()[4].x-31000 if x else hit.to_tuple()[4].y+56750)
                           - (487 if x else 120)*(1 if x+y>0 else -1))<3,(x,y)
    for x in (-846,846):
        assert SYS.line_trace_single(world,pt(x,-210,110),pt(x,210,110),*TRACE)
    for side in (-1,1):
        for a,b in [((-1040,side*270),(1040,side*270)),((side*1020,-300),(side*1020,300))]:
            assert not SYS.capsule_trace_single(world,pt(*a,110),pt(*b,110),42,96,*TRACE),(a,b)
    u.log('PORTO17 unique car, four contacts, two poles and perimeter clear PASS')

