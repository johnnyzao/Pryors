"""Porto06 installer. install() changes the current world in memory only. Standalone stages a test map."""
import os
import json
import math
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Maps/PortoGaia/Rabelo'
DEST='/Game/Pryors/Art/PortoGaia/Rabelo'
LEVEL='/Game/Pryors/Maps/PortoGaia'
TRIAL='/Game/Pryors/Maps/Porto06/PortoGaia'
TAG='Porto06'
NAME='SM_Rabelo'
LIB=u.EditorAssetLibrary
ACT=u.get_editor_subsystem(u.EditorActorSubsystem)
SYS=u.SystemLibrary
TRACE=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)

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
    name='M_Rabelo'
    path=DEST+'/'+name
    if LIB.does_asset_exist(path):
        mat=LIB.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:mat=tools.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    c=u.TextureCompressionSettings
    s=u.MaterialSamplerType
    p=u.MaterialProperty
    for i,(tag,compression,sampler,channels) in enumerate([
        ('BC',c.TC_DEFAULT,s.SAMPLERTYPE_COLOR,[('RGB',p.MP_BASE_COLOR)]),
        ('N',c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL,[('RGB',p.MP_NORMAL)]),
        ('ORM',c.TC_MASKS,s.SAMPLERTYPE_MASKS,[('R',p.MP_AMBIENT_OCCLUSION),('G',p.MP_ROUGHNESS),('B',p.MP_METALLIC)])]):
        tex=asset('T_Rabelo_'+tag,'.png')
        put(tex,srgb=i==0,compression_settings=compression,flip_green_channel=False)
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
    assert sm.set_lod_screen_sizes(mesh,[1.,.55,.18])
    mesh.set_material(0,mat)
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    # Taper the blocking hull towards both ends. Leave space under the steering oar.
    bounds=mesh.get_bounding_box()
    offset=axis_offset(mesh)
    c,s=round(math.cos(math.radians(offset))),round(math.sin(math.radians(offset)))
    boxes=[put(u.KBoxElem(),center=u.Vector(x*c,-x*s,z),rotation=u.Rotator(yaw=-offset),x=length,y=width,z=height)
           for x,z,length,width,height in [(0,13,830,350,144),
           (-504,23,180,254,164),(504,23,180,254,164),
           (-668,37,148,135,174),(668,37,148,135,174),
           (-498,269,199,196,13),(172,512,23,23,875),
           (-98,106,666,264,42)]]
    put(agg,box_elems=boxes,convex_elems=[])
    put(body,agg_geom=agg)
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    u.log(f'PORTO06 bounds {bounds.min} {bounds.max} triangles {counts}')
    assert 1900<max(bounds.max.x-bounds.min.x,bounds.max.y-bounds.min.y)<2000
    assert 930<bounds.max.z<970 and -60<bounds.min.z<-40
    assert counts[0]>counts[1]>counts[2]>0
    assert LIB.save_loaded_asset(mesh,False)


BANK=sorted((x,y) for x,y in json.loads((SRC.parent/'River/layout.json').read_text(encoding='utf8'))['banks'][1]
            if -280<=x<=-160 and y<200)
BERTHS=[(-265,6.5,0),(-219,6.5,1.3),(-174,6.5,-1),(-243,15,-1.2),(-196,15,.8)]


def bank(x):
    for (a,b),(c,d) in zip(BANK,BANK[1:]):
        if a<=x<=c:
            return b+(x-a)*(d-b)/(c-a)
    raise ValueError(x)


def axis_offset(mesh):
    # FBX importers can change the forward axis. The long steering oar points aft.
    b=mesh.get_bounding_box()
    return max([(-b.min.x,0),(b.max.x,180),(-b.min.y,-90),(b.max.y,90)])[1]


def berths(mesh):
    for x,gap,drift in BERTHS:
        yaw=math.atan2(bank(x+8)-bank(x-8),16)+math.radians(drift)
        yield u.Vector(x*100,(bank(x)-gap)*100,-5),u.Rotator(yaw=math.degrees(yaw)+axis_offset(mesh))


def owned():
    return [actor for actor in ACT.get_all_level_actors() if actor.actor_has_tag(TAG)]


def install():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name()=='PortoGaia'
    mesh=LIB.load_asset(DEST+'/'+NAME)
    assert mesh and mesh.get_material(0)
    for old in owned():
        assert ACT.destroy_actor(old)
    for i,(location,rotation) in enumerate(berths(mesh)):
        actor=ACT.spawn_actor_from_class(u.StaticMeshActor,location,rotation)
        actor.set_actor_label(f'Porto06_Rabelo_{i+1}')
        put(actor,tags=[u.Name(TAG)])
        actor.static_mesh_component.set_static_mesh(mesh)
        actor.static_mesh_component.set_collision_profile_name('BlockAll')
    ACT.select_nothing()
    return len(owned())


place=install


def verify(world=None):
    world=world or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    boats=owned()
    assert len(boats)==len(BERTHS)
    mesh=LIB.load_asset(DEST+'/'+NAME)
    assert mesh.get_material(0).get_name()=='M_Rabelo'
    for pos,rot in berths(mesh):
        actor,=[a for a in boats if (a.get_actor_location()-pos).length()<1]
        assert actor.static_mesh_component.static_mesh==mesh
        assert actor.static_mesh_component.is_query_collision_enabled()
        assert abs(math.remainder(actor.get_actor_rotation().yaw-rot.yaw,360))<.1
        bounds=mesh.get_bounding_box()
        for x in (bounds.min.x,bounds.max.x):
            for y in (bounds.min.y,bounds.max.y):
                angle=math.radians(rot.yaw)
                c,s=math.cos(angle),math.sin(angle)
                p=pos+u.Vector(c*x-s*y,s*x+c*y,0)
                gap=bank(p.x/100)-p.y/100
                assert 3<=gap<=19,(p,gap)
        for side in (-1,1):
            start=pos+u.Vector(0,side*320,40)
            hit=SYS.line_trace_single(world,start,pos+u.Vector(0,0,40),*TRACE)
            assert hit and 165<abs(hit.to_tuple()[5].y-pos.y)<190,(pos,side)
    # Inspect the sloping bank separately from the three required clear routes.
    for gap in (1.7,3.4,10.7,21):
        for (x,y),(xx,yy) in zip(BANK,BANK[1:]):
            a=u.Vector(x*100,(y-gap)*100,98)
            b=u.Vector(xx*100,(yy-gap)*100,98)
            hit=SYS.capsule_trace_single(world,a,b,42,94,*TRACE)
            if gap==1.7 and hit:
                obstacle=hit.to_tuple()[9]
                assert obstacle not in boats
                u.log(f'PORTO06 bank contact {obstacle.get_actor_label()} at {hit.to_tuple()[5]}')
                continue
            assert not hit,(gap,a,hit.to_tuple())
    u.log('PORTO06 PASS five hulls, ten contacts, three clear water lanes')


if __name__=='__main__':
    ed=u.EditorLoadingAndSavingUtils
    if os.getenv('PORTO06_VERIFY'):
        verify(ed.load_map(TRIAL))
        u.log('PORTO06 TRIAL PASS')
    elif not os.getenv('PORTO06_SKIP_IMPORT'):
        build()
    if not os.getenv('PORTO06_VERIFY'):
        world=ed.load_map(LEVEL)
        assert world and ed.save_map(world,TRIAL)
        world=ed.load_map(TRIAL)
        assert world.get_path_name().startswith(TRIAL+'.')
        assert install()==install()==len(BERTHS)
        assert ed.save_map(world,TRIAL)
        verify(ed.load_map(TRIAL))
        u.log('PORTO06 TRIAL PASS')
