"""Import the transparent drive overlay onto the existing concrete, without replacing its surface."""
import unreal as u
from pathlib import Path
folder='/Game/Pryors/Environments/Homes/Yard'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
task=u.AssetImportTask()
for k,v in dict(filename=str(Path(__file__).with_name('T_HomeDrive.png')),destination_path=folder,automated=True,replace_existing=True,save=True).items():
    task.set_editor_property(k,v)
tools.import_asset_tasks([task])
tex=lib.load_asset(folder+'/T_HomeDrive')
assert tex
m=lib.load_asset(folder+'/M_HomeDrive') if lib.does_asset_exist(folder+'/M_HomeDrive') else tools.create_asset('M_HomeDrive',folder,u.Material,u.MaterialFactoryNew())
e=u.MaterialEditingLibrary
e.delete_all_material_expressions(m)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('translucency_lighting_mode',u.TranslucencyLightingMode.TLM_SURFACE)
node=e.create_material_expression(m,u.MaterialExpressionTextureSample,-400,0)
node.set_editor_property('texture',tex)
for channel,p in [('RGB',u.MaterialProperty.MP_BASE_COLOR),('A',u.MaterialProperty.MP_OPACITY)]:
    assert e.connect_material_property(node,channel,p)
m.set_editor_property('used_with_instanced_static_meshes',True)
e.recompile_material(m)
assert lib.save_loaded_asset(m,False)
u.log('DRIVE PASS')
