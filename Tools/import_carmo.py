"""Import the Porto 13 church and return the asset without touching a level."""
from pathlib import Path
import unreal as u


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def run():
    source = Path(__file__).resolve().parents[1] / 'Assets/Maps/PortoGaia/Carmo/SM_Carmo.fbx'
    dest = '/Game/Pryors/Maps/PortoGaia/Carmo'
    lib = u.EditorAssetLibrary
    pharmacy = '/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_'
    town = '/Game/Pryors/Art/Town/'
    paths = dict(stone=town+'PortoV3/M_PortoGranite', granite=pharmacy+'granite',
                 wood=pharmacy+'wood', iron=pharmacy+'iron', plaster=town+'MI_Town_Wall_ivory',
                 glass='/Game/Pryors/Art/Arrival/MI_glass_dark', roof=town+'MI_Town_Roof_terracotta')
    materials = {key: lib.load_asset(path) for key, path in paths.items()}
    assert all(materials.values()), paths
    # Keep the original indoor material untouched and remove its strong interior fill.
    door_path = dest+'/MI_CarmoOak'
    if lib.does_asset_exist(door_path):
        door = lib.load_asset(door_path)
    else:
        door = lib.duplicate_asset(paths['wood'], door_path)
    assert door
    u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(door, 'Ambient', .008)
    u.MaterialEditingLibrary.update_material_instance(door)
    assert lib.save_loaded_asset(door, False)
    materials['wood'] = door
    u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    opts = props(u.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True,
                 mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                 import_materials=False, import_textures=False, import_animations=False)
    props(opts.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
          build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True,
          force_front_x_axis=False, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task = props(u.AssetImportTask(), filename=str(source), destination_path=dest, options=opts,
                 automated=True, save=False, replace_existing=True, replace_existing_settings=True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert task.imported_object_paths, source
    mesh = lib.load_asset(dest+'/SM_Carmo')
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == len(materials), slots
    for i, slot in enumerate(slots):
        mesh.set_material(i, materials[str(slot.get_editor_property('material_slot_name')).lower()])
    bounds = mesh.get_bounding_box()
    assert abs(bounds.max.y-1000)<1 and abs(bounds.min.x+1530)<1, bounds
    subsystem = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    if subsystem is None:
        # A Python commandlet may load StaticMeshEditor too late to instantiate it.
        # UE 5.9 SetLods operates on the supplied mesh and the asset editor only.
        if not u.get_editor_subsystem(u.AssetEditorSubsystem):
            raise RuntimeError('Run the importer with -ExecutePythonScript to initialise editor services.')
        subsystem = u.get_default_object(u.StaticMeshEditorSubsystem)
    reduction = props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
                      reduction_settings=[props(u.StaticMeshReductionSettings(), percent_triangles=p,
                                                screen_size=s) for p,s in [(1.,1.),(.47,.35),(.14,.14)]])
    assert subsystem.set_lods(mesh, reduction) == 3
    boxes = []
    def barrier(x, y, top, width, depth):
        boxes.append(props(u.KBoxElem(), center=u.Vector(x,y,(top-100)/2),
                           x=width, y=depth, z=top+100))
    barrier(80,7.5,1560,2880,1985)
    for y in (-890,-350,350,890):
        barrier(-1400,y,1450,80,120)
    for i in range(3):
        width = 65 if i==2 else 55
        barrier(-1530+55*i+width/2,0,15*(i+1),width,620-23*i)
    body = mesh.get_editor_property('body_setup')
    props(body,agg_geom=props(body.get_editor_property('agg_geom'),box_elems=boxes,convex_elems=[]))
    assert lib.save_loaded_asset(mesh, False)
    u.log(f'PORTO13 IMPORT PASS bounds={bounds} triangles={[mesh.get_num_triangles(i) for i in range(3)]}')
    return mesh


if __name__ == '__main__':
    run()
