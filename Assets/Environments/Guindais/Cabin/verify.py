"""Reopen the packed source and each exported module in a clean Blender scene."""
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent
report = json.loads((ROOT / "report.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "GuindaisCabin.blend"))
assert all(image.packed_file for image in bpy.data.images if image.source == 'FILE')
assert len(bpy.context.scene.objects) == len(report["modules"])
for name, expected in report["modules"].items():
    identifier = "SM_Guindais" + name
    source = bpy.data.objects[identifier]
    assert source.location.length < 1e-6
    assert len(source.data.uv_layers) == 2
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / (identifier + ".fbx")), use_image_search=False)
    obj, = bpy.context.scene.objects
    assert obj.type == 'MESH' and obj.location.length < 1e-6
    assert [slot.name for slot in obj.material_slots] == expected["slots"]
    assert len(obj.data.uv_layers) == 2
    obj.data.calc_loop_triangles()
    assert len(obj.data.loop_triangles) == expected["triangles"]
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    for axis, pair in enumerate(expected["bounds_m"]):
        values = [point[axis] for point in points]
        assert abs(min(values) - pair[0]) < .0001 and abs(max(values) - pair[1]) < .0001, (name, axis, min(values), max(values))
    print(identifier, "verified", flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "GuindaisCabin.blend"))
