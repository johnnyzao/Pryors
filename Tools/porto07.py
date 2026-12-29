"""Import only the five Gaia cable line meshes. The runtime owns placement."""
from pathlib import Path
import os
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'Assets/Maps/PortoGaia/Porto07'
DEST = '/Game/Pryors/Environments/Porto07'
LIB = u.EditorAssetLibrary
SYS = u.SystemLibrary

def put(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def build():
    SRC=SOURCE/'Parts'
    tools=u.AssetToolsHelpers.get_asset_tools()
    sm=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    SYS.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX 0')
    def asset(name,ext,options=None):
        target=("SM_" if options else "T_")+name
        task=put(u.AssetImportTask(),filename=str(SRC/(name+ext)),destination_path=DEST,destination_name=target,
                 automated=True,save=False,replace_existing=True,replace_existing_settings=True)
        if options:put(task,options=options)
        tools.import_asset_tasks([task])
        assert task.get_editor_property('imported_object_paths'),name
        return LIB.load_asset(DEST+'/'+target)
    edit=u.MaterialEditingLibrary

    def material(name):
        path=DEST+'/'+name
        if not LIB.does_asset_exist(path):
            return tools.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
        mat=LIB.load_asset(path)
        edit.delete_all_material_expressions(mat)
        return mat
    mat=material('M_CableAtlas')
    c=u.TextureCompressionSettings
    s=u.MaterialSamplerType
    p=u.MaterialProperty
    for i,(tag,compression,sampler,channels) in enumerate([
        ('BaseColor',c.TC_DEFAULT,s.SAMPLERTYPE_COLOR,[('RGB',p.MP_BASE_COLOR)]),
        ('Normal',c.TC_NORMALMAP,s.SAMPLERTYPE_NORMAL,[('RGB',p.MP_NORMAL)]),
        ('ORM',c.TC_MASKS,s.SAMPLERTYPE_MASKS,[('R',p.MP_AMBIENT_OCCLUSION),('G',p.MP_ROUGHNESS),('B',p.MP_METALLIC)])]):
        tex=asset('Atlas_'+tag,'.png')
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

    glass=put(material('M_CabinGlass'),blend_mode=u.BlendMode.BLEND_TRANSLUCENT,two_sided=True,
              translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    tint=put(edit.create_material_expression(glass,u.MaterialExpressionConstant3Vector,-400,0),
             constant=u.LinearColor(.034,.069,.083,1.))
    assert edit.connect_material_property(tint,'',p.MP_BASE_COLOR)
    for y,prop,value in [(160,p.MP_OPACITY,.62),(300,p.MP_ROUGHNESS,.18)]:
        node=put(edit.create_material_expression(glass,u.MaterialExpressionConstant,-400,y),r=value)
        assert edit.connect_material_property(node,'',prop)
    edit.set_material_usage(glass,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    assert LIB.save_loaded_asset(glass,False)
    palette={'Atlas':mat,'Glass':glass}
    for name in ('Cabin','Shaft','Crosshead','Lower','Upper'):
        if name=='Lower':
            SRC=SOURCE/'Stations'
            for slot,path in dict(Concrete='Studies/KnollPolyHaven/M_Knoll_Concrete_PH',
                                  Steel='PortoBridge/M_Bridge_Iron',Glass='Electronics/M_ES_glass',
                                  Aluminium='Electronics/M_ES_steel').items():
                palette[slot]=LIB.load_asset('/Game/Pryors/Environments/'+path)
                assert palette[slot],path
        mesh=asset(name,'.fbx',opt)
        for i in (1,2):
            assert sm.import_lod(mesh,i,str(SRC/f'{name}_LOD{i}.fbx'))==i
        sm.set_lod_screen_sizes(mesh,[1.,.32,.095])
        for i,slot in enumerate(mesh.get_editor_property('static_materials')):
            key=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            mesh.set_material(i,palette[key])
        body=mesh.get_editor_property('body_setup')
        geom=body.get_editor_property('agg_geom')
        if name=='Shaft':
            put(geom,box_elems=[put(u.KBoxElem(),center=u.Vector(0,0,500),x=100,y=100,z=1000)])
            put(body,agg_geom=geom)
        hulls=len(geom.get_editor_property('convex_elems'))
        counts=[mesh.get_num_triangles(i) for i in range(3)]
        bounds=mesh.get_bounding_box()
        u.log(f'PORTO07 {name} {bounds.min} {bounds.max} triangles={counts} hulls={hulls}')
        assert min(counts)>0 and counts[-1]<counts[0]
        if name in ('Lower','Upper'):
            assert hulls>0
        if name=='Cabin':
            assert abs(bounds.min.z+388)<5
        assert LIB.save_loaded_asset(mesh,False)
    u.log('PORTO07 import PASS')


def verify():
    """Check saved assets without placing actors or saving a world."""
    for name in ('Cabin','Shaft','Crosshead','Lower','Upper'):
        mesh=LIB.load_asset(DEST+'/SM_'+name)
        assert mesh and u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_lod_count(mesh)==3,name
        assert all(mesh.get_material(i) for i in range(len(mesh.get_editor_property('static_materials'))))
        geom=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
        if name in ('Lower','Upper'):
            assert len(geom.get_editor_property('convex_elems'))>0
        if name=='Shaft':
            assert len(geom.get_editor_property('box_elems'))==1
        u.log(f'PORTO07 verified {name} {mesh.get_bounding_box()}')
    u.log('PORTO07 verify PASS')


if __name__=='__main__':
    SYS.execute_console_command(None,'Editor.AsyncStaticMeshCompilation 0')
    if os.environ.get('PORTO07_MODE')=='import':
        build()
    verify()
