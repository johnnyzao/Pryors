"""Import the four approved key meshes or verify the saved packages."""
import json
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parent
target = "/Game/Pryors/Art/PortoKeys"
verify = "-CheckPortoKeys" in ue.SystemLibrary.get_command_line()
registry = ue.AssetToolsHelpers.get_asset_tools()
models = json.loads((root / "Geometry.json").read_text())
assert len(models) == 4


def load(source):
    task = ue.AssetImportTask()
    for k, v in dict(filename=str(source), destination_path=target,
                     automated=True, save=False, replace_existing=False).items():
        task.set_editor_property(k, v)
    registry.import_asset_tasks([task])
    return list(task.get_objects())


for ref, spec in models.items():
    folder = target + "/" + ref
    path = folder + "/StaticMeshes/" + ref
    importing = not verify and not ue.EditorAssetLibrary.does_asset_exist(path)
    if importing:
        assets = load(root / ref / (ref+".glb"))
    else:
        assets = [ue.EditorAssetLibrary.load_asset(path)]
    meshes = [a for a in assets if isinstance(a, ue.StaticMesh)]
    assert meshes, (ref, assets)
    for mesh in meshes:
        nanite = mesh.get_editor_property("nanite_settings")
        if importing:
            nanite.set_editor_property("enabled", False)
            mesh.set_editor_property("nanite_settings", nanite)
        assert not mesh.get_editor_property("nanite_settings").enabled
        assert mesh.get_path_name() == path + "." + ref, mesh.get_path_name()
        assert all(mesh.get_material(i) for i in range(mesh.get_num_sections(0)))
    count = sum(m.get_num_triangles(0) for m in meshes)
    bounds = [m.get_bounding_box() for m in meshes]
    dims = [10*(max(getattr(b.max, axis) for b in bounds)-min(getattr(b.min, axis) for b in bounds))
            for axis in "xyz"]
    ue.log(f"PORTO_CHECK {ref} triangles={count} mm={dims}")
    assert abs(max(dims)-max(spec["size_mm"])) < 1 and count > 0, ref
    assert count == spec["triangles"], ref
    if importing:
        for obj in assets:
            assert ue.EditorAssetLibrary.save_loaded_asset(obj, False), obj
ue.log("PORTO_CHECK PASS 4 models")
