"""Reopen the delivered FBX files independently of the model generator."""
from pathlib import Path

import bpy
import bmesh

root = Path(__file__).resolve().parent
for level in range(3):
    stem = "SM_MariaPia" + (f"_LOD{level}" if level else "")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.ops.import_scene.fbx(filepath=str(root / (stem + ".fbx")))
    bpy.context.view_layer.update()
    obj = bpy.data.objects[stem]
    assert all(abs(a-b) < .1 for a,b in zip(obj.dimensions,(31000,1540,5040))), obj.dimensions
    assert [m.name for m in obj.data.materials] == ["Iron","Granite","Rail","Sleeper"]
    assert len(bpy.context.scene.objects) == (208 if not level else 1)
    for member in bpy.context.scene.objects:
        bm = bmesh.new()
        bm.from_mesh(member.data)
        assert all(e.is_contiguous for e in bm.edges)
        assert bm.calc_volume(signed=True) > 0
        if member != obj:
            assert member.name.startswith("UCX_SM_MariaPia_")
            assert len(bm.verts) == 8
        else:
            uv = bm.loops.layers.uv.active
            for f in bm.faces:
                a,b,c = [l[uv].uv for l in f.loops][:3]
                assert abs((b-a).cross(c-a)) > 1e-8
        bm.free()
    print("PASS", stem, tuple(obj.dimensions), len(obj.data.loop_triangles))
