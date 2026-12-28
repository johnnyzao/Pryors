"""Blender source from the same UVs and topology as the Unreal entrance modules."""
import sys
from pathlib import Path
import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fittings as source
import build_blender as shared

# Display in entrance coordinates. Local mesh vertices stay relative to the hinge or hook.
locations = {"Door": (68, 0, 0), "Letterbox": (124, -11.5, 114), "PurpleKey": (124, -23, 112)}
out = source.room.ROOT / "output/PurpleHouse/Entrance"
out.mkdir(exist_ok=True, parents=True)
for name in source.PARTS:
    for num, level in enumerate(source.build(name)):
        obj = shared.create(level, num, name)
        assert not obj.data.validate(verbose=True), obj.name
        assert min(face.area for face in obj.data.polygons) > 0, obj.name
        obj.hide_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.gltf(filepath=str(out / (obj.name+".glb")), export_format="GLB",
                                  use_selection=True, export_yup=True, export_tangents=True)
        obj.select_set(False)
        obj.location = shared.loc(locations[name])
        obj.hide_set(num > 0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Entrance.blend"))
print("PURPLE HOUSE fittings packed", len(bpy.data.meshes), flush=True)
