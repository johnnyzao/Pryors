"""Run inside the disposable Unreal project created by run.py."""
import json, os
from pathlib import Path
import unreal as u

lab = Path(os.environ["FINISH_ROOT"])
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == lab.resolve()
phase = os.environ["FINISH_PHASE"]
ids = json.loads((lab/"approved.json").read_text())
assets, edit, tools = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.AssetToolsHelpers.get_asset_tools()
family = "/Game/Pryors/Equipment/Weapons"
parent_path = family+"/M_PryorsFinish"
C, P = u.TextureCompressionSettings, u.MaterialProperty
create = phase == "import"
if create:
    parent = assets.duplicate_asset(family+"/M_TideFinish",parent_path)
    masks = edit.get_material_property_input_node(parent,P.MP_ROUGHNESS)
    assert str(masks.get_editor_property("parameter_name")) == "RM"
    assert edit.connect_material_property(masks,"R",P.MP_AMBIENT_OCCLUSION)
    assert assets.save_loaded_asset(parent,False)
else:
    parent = assets.load_asset(parent_path)
    assert edit.get_material_property_input_node(parent,P.MP_AMBIENT_OCCLUSION) == edit.get_material_property_input_node(parent,P.MP_ROUGHNESS)

def texture(key,folder,channel):
    name = f"T_{key}_Pryors_{channel}"
    src = lab/"Assets/Equipment/Weapons"/key/"Skins/Pryors"/f"T_{key}_{channel}.png"
    color = channel == "BaseColor"
    props = dict(srgb=color,compression_settings=C.TC_DEFAULT if color else C.TC_MASKS,
                 flip_green_channel=False,never_stream=False)
    if create:
        task = u.AssetImportTask()
        for k,v in dict(filename=src.as_posix(),destination_path=folder,destination_name=name,
                        automated=True,save=False,replace_existing=False).items():
            task.set_editor_property(k,v)
        tools.import_asset_tasks([task])
    tex = assets.load_asset(folder+"/"+name)
    assert isinstance(tex,u.Texture2D), name
    if create:
        for k,v in props.items():
            tex.set_editor_property(k,v)
        assert assets.save_loaded_asset(tex,False)
    for k,v in props.items():
        assert tex.get_editor_property(k)==v,(name,k)
    return tex

report = {}
for key in ids:
    folder = family+"/"+key+"/Skins/Pryors"
    normal = assets.load_asset(f"{family}/{key}/T_{key}_Normal")
    assert normal and normal.get_editor_property("compression_settings")==C.TC_NORMALMAP
    assert normal.get_editor_property("flip_green_channel"),key
    values = {"Normal":normal,"BaseColor":texture(key,folder,"BaseColor"),"RM":texture(key,folder,"ORM")}
    name = f"MI_{key}_Pryors"
    if create:
        mi = tools.create_asset(name,folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        edit.set_material_instance_parent(mi,parent)
        for k,v in values.items():
            edit.set_material_instance_texture_parameter_value(mi,k,v)
        assert assets.save_loaded_asset(mi,False)
    else:
        mi = assets.load_asset(folder+"/"+name)
    assert isinstance(mi,u.MaterialInstanceConstant) and mi.get_editor_property("parent")==parent
    for k,v in values.items():
        assert edit.get_material_instance_texture_parameter_value(mi,k)==v,(name,k)
    report[key] = {k:v.get_path_name() for k,v in values.items()}
    u.log("FINISH "+key)
if not create:
    (lab/"verified.json").write_text(json.dumps(report,indent=2))
u.log(f"PASS {phase} {len(report)}")
