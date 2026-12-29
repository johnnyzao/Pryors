"""Import only Porto 22. Run with -ExecutePythonScript inside the test queue."""
import gzip
import json
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'Tools'))
import porto_bridge_materials as dock

DEST = '/Game/Pryors/Art/PortoGaia/CasaDaMusica'
D2 = '/Game/Pryors/Environments/Interiors/PortoD2/'
assets,edit = dock.assets,dock.edit
sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sub

def concrete():
    name = 'M_CasaDaMusicaConcrete'
    path = DEST+'/'+name
    if assets.does_asset_exist(path):
        mat = assets.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = dock.tools.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    samples = []
    for i,(suffix,key) in enumerate([('BaseColor','basecolor'),('Normal','dx'),('ORM','orm')]):
        tex = assets.load_asset('/Game/Pryors/Art/Town/T_Town_Concrete_'+suffix)
        assert tex
        n = edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-900,300*i)
        n.set_editor_property('texture',tex)
        n.set_editor_property('sampler_type',dock.CHANNELS[key][1])
        samples.append(n)
    uv = edit.create_material_expression(mat,u.MaterialExpressionTextureCoordinate,-900,-220)
    color = edit.create_material_expression(mat,u.MaterialExpressionCustom,-400,0)
    pins = []
    for label in ('Albedo','MetricUV'):
        pin = u.CustomInput()
        pin.set_editor_property('input_name',label)
        pins.append(pin)
    color.set_editor_property('inputs',pins)
    color.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    color.set_editor_property('code',"""
float2 p=MetricUV*float2(1.0,2.0);
float2 fw=max(fwidth(p),.0001);
float2 d=abs(frac(p+.5)-.5);
float2 joints=(1-smoothstep(float2(.001,.003),float2(.002,.005)+fw,d))*saturate(.013/fw);
float seam=max(joints.x,joints.y);
float streak=smoothstep(.72,.99,frac(sin(floor(p.x*19)*12.9898)*43758.5453));
float stain=streak*(1-smoothstep(0,.35,frac(p.y)))*saturate(.04/fw.x);
return Albedo*float3(1.08,1.065,1.035)*(1-.28*seam-.065*stain);
""")
    assert edit.connect_material_expressions(samples[0],'RGB',color,'Albedo')
    assert edit.connect_material_expressions(uv,'',color,'MetricUV')
    prop = u.MaterialProperty
    for node,pin,target in [(color,'',prop.MP_BASE_COLOR),(samples[1],'RGB',prop.MP_NORMAL),
                          (samples[2],'R',prop.MP_AMBIENT_OCCLUSION),(samples[2],'G',prop.MP_ROUGHNESS),
                          (samples[2],'B',prop.MP_METALLIC)]:
        assert edit.connect_material_property(node,pin,target)
    edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat

def build():
    levels,boxes = json.loads(gzip.decompress((HERE/'CasaDaMusica.json.gz').read_bytes()))
    slots = list(levels[0])
    materials = [concrete() if slot=='Concrete' else assets.load_asset(
        '/Game/Pryors/Environments/Interiors/M_ShopGlass' if slot=='pane' else D2+'M_Bridge_'+slot)
        for slot in slots]
    assert all(materials),materials
    path = DEST+'/SM_CasaDaMusica'
    asset = assets.load_asset(path) if assets.does_asset_exist(path) else None
    counts = []
    for idx,level in enumerate(levels):
        mesh = u.DynamicMesh()
        for slot,data in level.items():
            buf = u.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [u.Vector(*data[i:i+3]) for i in range(0,len(data),8)]
            buf.normals = [u.Vector(*data[i:i+3]) for i in range(3,len(data),8)]
            buf.uv0 = [u.Vector2D(*data[i:i+2]) for i in range(6,len(data),8)]
            buf.triangles = [u.IntVector(j,j+2,j+1) for j in range(0,len(data)//8,3)]
            mesh.append_buffers_to_mesh(buf,slots.index(slot))
        counts.append(mesh.get_triangle_count())
        if not asset:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_collision = False
            asset,result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
            assert asset and result == u.GeometryScriptOutcomePins.SUCCESS
        opts,target = u.GeometryScriptCopyMeshToAssetOptions(),u.GeometryScriptMeshWriteLOD()
        opts.replace_materials,opts.new_materials,opts.new_material_slot_names = True,materials,slots
        target.lod_index = idx
        _,result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,target)
        assert result == u.GeometryScriptOutcomePins.SUCCESS
    assert sub.set_lod_screen_sizes(asset,[1.,.47,.19]) and sub.get_lod_count(asset)==3
    shapes = []
    for x,y,z,X,Y,Z in boxes:
        shape = u.KBoxElem()
        for key,value in dict(center=u.Vector((x+X)/2,(y+Y)/2,(z+Z)/2),x=X-x,y=Y-y,z=Z-z).items():
            shape.set_editor_property(key,value)
        shapes.append(shape)
    body = asset.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    agg.set_editor_property('box_elems',shapes)
    agg.set_editor_property('convex_elems',[])
    body.set_editor_property('agg_geom',agg)
    assert assets.save_loaded_asset(asset,False)
    got = [asset.get_num_triangles(i) for i in range(3)]
    assert got==counts,(got,counts)
    bounds = asset.get_bounding_box()
    assert abs(bounds.max.x-985)<.2 and abs(bounds.min.y+1485)<.2,bounds
    u.log(f'PORTO22 IMPORT PASS lod={got} boxes={len(shapes)} bounds={bounds}')
build()
