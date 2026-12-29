"""Build only D2 packages. The world subsystem owns placement."""
import gzip
import json
import sys
from pathlib import Path
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Tools'))
import porto_bridge_materials as dock

BASE = ROOT / 'Assets/Environments/PortoD2'
TARGET = '/Game/Pryors/Environments/Interiors/PortoD2'
dock.TARGET = TARGET
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
ok = ue.GeometryScriptOutcomePins.SUCCESS


def finish(slot):
    if slot in ('light', 'pane'):
        path = 'Pharmacy/M_Pharmacy_Tube' if slot == 'light' else 'Interiors/M_ShopGlass'
        return assets.load_asset('/Game/Pryors/Environments/' + path)
    if slot == 'Display':
        path = TARGET + '/M_Display'
        if assets.does_asset_exist(path):
            return assets.load_asset(path)
        mat = dock.tools.create_asset('M_Display', TARGET, ue.Material, ue.MaterialFactoryNew())
        uv = edit.create_material_expression(mat, ue.MaterialExpressionTextureCoordinate, -650, 0)
        rgb = edit.create_material_expression(mat, ue.MaterialExpressionCustom, -400, 0)
        pin = ue.CustomInput()
        pin.set_editor_property('input_name', 'IndexUV')
        rgb.set_editor_property('inputs', [pin])
        rgb.set_editor_property('output_type', ue.CustomMaterialOutputType.CMOT_FLOAT3)
        rgb.set_editor_property('code', 'float rg=round(IndexUV.x); return float3(floor(rg/256),fmod(rg,256),IndexUV.y)/255;')
        assert edit.connect_material_expressions(uv, '', rgb, 'IndexUV')
        assert edit.connect_material_property(rgb, '', ue.MaterialProperty.MP_BASE_COLOR)
        edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        edit.recompile_material(mat)
        assert assets.save_loaded_asset(mat, only_if_is_dirty=False)
        return mat
    path = TARGET + '/M_Bridge_' + slot
    if not assets.does_asset_exist(path):
        dock.build(slot, slot, dict(stone=80, wall=300, ivory=150, glass=160).get(slot,100))
    return assets.load_asset(path)


def build(key):
    with gzip.open(BASE / (key+'.json.gz')) as f:
        rows = json.load(f)
    shell = key == 'Shell'
    slots = sorted(rows) if shell else ['Display']
    materials = [finish(s) for s in slots]
    assert all(materials)
    mesh = ue.DynamicMesh()
    for slot, data in rows.items():
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [ue.Vector(*data[i:i+3]) for i in range(0,len(data),8)]
        buf.normals = [ue.Vector(*data[i:i+3]) for i in range(3,len(data),8)]
        if shell:
            buf.uv0 = [ue.Vector2D(*data[i:i+2]) for i in range(6,len(data),8)]
        else:
            buf.uv0 = [ue.Vector2D(int(slot[3:7],16),int(slot[7:],16))]*(len(data)//8)
        buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(data)//8,3)]
        mesh.append_buffers_to_mesh(buf,slots.index(slot) if shell else 0)
    path = TARGET+'/SM_D2_'+key
    if assets.does_asset_exist(path):
        model = assets.load_asset(path)
    else:
        opt = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_collision = shell
        model, state = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
        assert state == ok and model
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials,opts.new_materials,opts.new_material_slot_names = True,materials,slots
    _,state = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,model,opts,ue.GeometryScriptMeshWriteLOD())
    assert state == ok
    if shell:
        model.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    else:
        editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
        settings = editor.get_lod_build_settings(model,0)
        settings.set_editor_property('use_full_precision_u_vs',True)
        editor.set_lod_build_settings(model,0,settings)
    assert assets.save_loaded_asset(model,only_if_is_dirty=False)
    assert model.get_num_triangles(0)>0
    ue.log(f'D2_IMPORT {key} {model.get_num_triangles(0)} {model.get_bounding_box()}')


for part in ('Shell','torch','aid','jack','workshop'):
    build(part)
ue.log('D2_IMPORT PASS')

