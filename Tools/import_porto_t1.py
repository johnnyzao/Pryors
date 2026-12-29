"""Import only the T1 meshes. This commandlet never saves a level."""
import gzip
import json
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Pryors/Environments/Interiors/PortoT1/'
LIB = ue.EditorAssetLibrary
BASE = '/Game/Pryors/Environments/'
MARKET = BASE+'Interiors/CornerMarket/M_CM_Architecture_Market'
MATERIAL = {key: MARKET+value for key,value in dict(
    wall='Render', steel='Fittings', glass='Glass', gate='Iron',
    Opal='Diffuser', rubber='Iron').items()}
MATERIAL.update(stone=BASE+'PortoBridge/M_Bridge_Granite', sidewalk=BASE+'PortoBridge/M_Bridge_Walk',
                lamp=BASE+'PortoBridge/M_Bridge_Iron', Amber=BASE+'Interiors/CornerMarket/M_CM_Bottle_Amber')
for name in ['M_HouseFurniture','M_HouseSoft','M_ShopFurniture','M_SteelProps']:
    MATERIAL[name] = BASE+'Interiors/'+name

MATERIAL.update({key:MARKET+value for key,value in dict(iron='Iron',floor='Floor',trim='Plinth',pane='Glass',light='Diffuser',clay='Clay',olive='GreenCanvas',linen='Canvas',wine='Clay',brass='Fittings').items()})
MATERIAL['wood']='/Game/Pryors/Equipment/Cash/M_CashTable_Wood'
def create(part, groups):
    mesh = ue.DynamicMesh()
    materials = []
    for slot,(name,vertices) in enumerate(groups.items()):
        material = LIB.load_asset(MATERIAL[name])
        assert material, name
        materials.append(material)
        for start in range(0,len(vertices),24000):
            chunk = vertices[start:start+24000]
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(x*100,y*100,z*100) for x,y,z,u,v in chunk]
            buf.uv0 = [ue.Vector2D(u,v) for x,y,z,u,v in chunk]
            buf.triangles = [ue.IntVector(i,i+1,i+2) for i in range(0,len(chunk),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    mesh.set_per_face_normals()
    path = DEST+'SM_T1'+part
    if LIB.does_asset_exist(path):
        asset = LIB.load_asset(path)
    else:
        opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision = False
        asset, result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
        assert asset and result == ue.GeometryScriptOutcomePins.SUCCESS, part
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials = True
    opts.new_materials = materials
    opts.new_material_slot_names = list(groups)
    _,result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,ue.GeometryScriptMeshWriteLOD())
    assert result == ue.GeometryScriptOutcomePins.SUCCESS
    if part=='Structure':
        asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        bounds=asset.get_bounding_box()
        assert 3299<bounds.max.x<3301 and -2001<bounds.min.y<-1999, bounds
    assert asset.get_num_triangles(0)>0 and all(asset.get_material(i) for i in range(len(groups)))
    import time
    for attempt in range(24):
        if LIB.save_loaded_asset(asset,False):
            break
        time.sleep(5)
    else:
        raise RuntimeError('T1 hotel package is still locked')
    ue.log(f'T1 IMPORT {part} triangles={asset.get_num_triangles(0)} slots={len(groups)}')

with gzip.open(ROOT/'Assets/Environments/PortoT1/geometry.json.gz','rt') as stream:
    data = json.load(stream)
for part,groups in data['groups'].items():
    create(part,groups)
ue.log('T1 IMPORT PASS')




