"""Import the dedicated C2 bank, room and furnishings without writing a level."""
import gzip
import json
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
BASE = '/Game/Pryors/Environments/'
DEST = BASE+'PortoC2/'
LIB = ue.EditorAssetLibrary
MARKET = BASE+'Interiors/CornerMarket/M_CM_Architecture_Market'
MATERIAL = {key: MARKET+value for key,value in dict(
    wall='Render', ivory='Floor', Window='Glass', Clay='Clay', ochre='Canvas',
    Opal='Diffuser', lamp='Iron').items()}
MATERIAL.update(stone=BASE+'PortoBridge/M_Bridge_Granite', sidewalk=BASE+'PortoBridge/M_Bridge_Walk',
    HomeLiving=BASE+'Homes/MI_HomeLiving', HomeKitchen=BASE+'Homes/MI_HomeKitchen',
    Case=BASE+'Interiors/M_ShopFurniture', Furniture=BASE+'Matine/M_MatineProps',
    Stock=BASE+'Interiors/CornerMarket/M_CM_Stock_CornerStock')

def finish(name, values):
    key='M_C2_'+name
    path=DEST+key
    if not LIB.does_asset_exist(path):
        mat=ue.AssetToolsHelpers.get_asset_tools().create_asset(key,DEST,ue.Material,ue.MaterialFactoryNew())
        edit=ue.MaterialEditingLibrary
        rgb,roughness,metal=values
        for index,(target,v) in enumerate([(ue.MaterialProperty.MP_BASE_COLOR,rgb),
                (ue.MaterialProperty.MP_ROUGHNESS,roughness),(ue.MaterialProperty.MP_METALLIC,metal)]):
            kind=ue.MaterialExpressionConstant3Vector if index==0 else ue.MaterialExpressionConstant
            node=edit.create_material_expression(mat,kind,-360,index*130)
            node.set_editor_property('constant' if index==0 else 'r',ue.LinearColor(*v,1) if index==0 else v)
            assert edit.connect_material_property(node,'',target)
        edit.recompile_material(mat)
        assert LIB.save_loaded_asset(mat,False)
    MATERIAL[name]=path

def create(part, groups):
    mesh=ue.DynamicMesh()
    materials=[]
    for slot,(name,vertices) in enumerate(groups.items()):
        material=LIB.load_asset(MATERIAL[name])
        assert material,name
        materials.append(material)
        for start in range(0,len(vertices),24000):
            chunk=vertices[start:start+24000]
            buf=ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[ue.Vector(x*100,y*100,z*100) for x,y,z,u,v in chunk]
            buf.uv0=[ue.Vector2D(u,v) for x,y,z,u,v in chunk]
            buf.triangles=[ue.IntVector(i,i+1,i+2) for i in range(0,len(chunk),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    mesh.set_per_face_normals()
    path=DEST+'SM_C2'+part
    if LIB.does_asset_exist(path):
        asset=LIB.load_asset(path)
    else:
        opts=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision=False
        asset,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
        assert asset and result==ue.GeometryScriptOutcomePins.SUCCESS,part
    opts=ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials=True
    opts.new_materials=materials
    opts.new_material_slot_names=list(groups)
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,ue.GeometryScriptMeshWriteLOD())
    assert result==ue.GeometryScriptOutcomePins.SUCCESS
    if part=='Structure':
        body=asset.get_editor_property('body_setup')
        body.set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        body.set_editor_property('double_sided_geometry',True)
        bounds=asset.get_bounding_box()
        assert 2099<bounds.max.x<2101 and 1339<bounds.max.y<1341,bounds
    assert asset.get_num_triangles(0)>0 and all(asset.get_material(i) for i in range(len(groups)))
    assert LIB.save_loaded_asset(asset,False)
    ue.log(f'C2 IMPORT {part} triangles={asset.get_num_triangles(0)} slots={len(groups)}')

with gzip.open(ROOT/'Assets/Environments/PortoC2/geometry.json.gz','rt') as stream:
    data=json.load(stream)
for name,values in data['palette'].items():
    if name not in MATERIAL:finish(name,values)
for part,groups in data['groups'].items():
    create(part,groups)
ue.log('C2 IMPORT PASS')

# Exercise placement in memory in the same queue slot. Never save a level here.
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'Tools'))
import porto_c2
porto_c2.trial()
