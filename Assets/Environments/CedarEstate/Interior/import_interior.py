"""Run with -ExecutePythonScript in a separate editor. Only SM_Interior is saved."""
import importlib.util
import sys
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
# A unique import name also supports other house families in the same editor process.
spec = importlib.util.spec_from_file_location('cedar_estate_room', HERE / 'interior.py')
room = importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)


def geometry(level, slots, speck):
    """Town triangle buffers with UV0 retained for the native HouseFurniture and HouseSoft sheets."""
    mesh = ue.DynamicMesh()
    count = 0
    for index, name in enumerate(slots):
        points, normals, uv0, uv1 = [], [], [], []
        for key in level:
            if room.slot(key) != name:
                continue
            for point, normal, first, second in room.corners(level, key):
                points.append(ue.Vector(*point))
                normals.append(ue.Vector(*normal))
                uv0.append(ue.Vector2D(*first))
                uv1.append(ue.Vector2D(*second))
        if not points:
            # Preserve slot order inside the floor when a distant level drops a finish.
            points = [ue.Vector(0, 0, speck), ue.Vector(.5, 0, speck), ue.Vector(0, .5, speck)]
            normals = [ue.Vector(0, 0, 1)] * 3
            uv0 = uv1 = [ue.Vector2D(0, 0)] * 3
        buffers = ue.GeometryScriptSimpleMeshBuffers()
        buffers.vertices, buffers.normals, buffers.uv0, buffers.uv1 = points, normals, uv0, uv1
        buffers.triangles = [ue.IntVector(i, i + 2, i + 1) for i in range(0, len(points), 3)]
        mesh.append_buffers_to_mesh(buffers, index)
        count += len(points) // 3
    assert mesh.get_triangle_count() == count
    return mesh, count


def main():
    # Keep the town importer's target, palette and geometry unmodified for other imports in this editor.
    path = room.ROOT / "Tools/import_town_buildings.py"
    spec = importlib.util.spec_from_file_location("cedar_room_importer", path)
    town = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(town)
    town.TARGET = "/Game/Pryors/Environments/CedarEstate"
    town.slot, town.geometry = room.slot, geometry
    materials = {slot: town.assets.load_asset(asset) for slot, asset in room.MATERIALS.items()}
    assert all(materials.values()), [key for key, value in materials.items() if not value]
    town.building("Interior", materials, room, "SM_", [1., .5, .2], .5, .96)
    ue.log("CEDAR_INTERIOR PASS")


if __name__ == "__main__":
    main()
