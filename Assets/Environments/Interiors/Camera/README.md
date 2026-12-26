# Security camera

Final model imported into Unreal on 25 December 2026 from [Poly Haven · Security Camera 02](https://polyhaven.com/a/security_camera_02) by Garrison Gager and Yann Kervran (**CC0-1.0**, fetched via `uvx game-assets` — see [ASSET_CREDITS.md](final/ASSET_CREDITS.md) and [game-assets.json](final/game-assets.json)). Prepared in Blender 4.5.15 LTS without Tripo credits. W × D × H `13.36 × 36.97 × 19.68 cm`, pivot centred on the floor (`Z = 0`), front `−X` in Blender and `+X` in Unreal.

| Mesh in `/Game/Pryors/Environments/Interiors` | Use | Triangles near / mid / far |
|---|---|---|
| `SM_Camera` | Fixed security camera, one component | 1 200 / 499 / 250 |

One material, `M_Camera`, with 1024 × 1024 textures (`T_Camera_BaseColor` sRGB, `T_Camera_Normal` OpenGL source with green inverted once on import, `T_Camera_ORM` linear) and `MATUSAGE_INSTANCED_STATIC_MESHES` enabled. One box collision (`36.97 × 13.36 × 19.68 cm`). No Nanite.

## Reproduce
From the Pryors root: export FBX LODs with `blender -b Assets/Environments/Interiors/Camera/final/Camera.blend --python-exit-code 1 -P .agents/skills/pryors-decor/scripts/export_prop.py`, then import with `.agents/skills/pryors-decor/scripts/import_prop.py` via `Tools/RunTest.py` (`PROP_IMPORT PASS Camera`).

## Status and pending checks
- Imported and validated by `import_prop.py` (triangles, 3 LODs, bounding box, single material, box collision).
- Wired into `Source/Pryors/Visuals/PryorsNeighbourhood.cpp` (`Lens`): renders `SM_Camera` instanced (no shadows, 90 m cull, `M_Camera` when active, dark `Ink` when shot down, red status LED preserved, plain box fallback if the asset is missing) on every house security camera (gate, outer doors, container, power box).
- Not tested yet: visual check in-game under real lighting after the Bulk build, frame cost, packaged build, second player.

## Technical block (replaced)

Measurements W × D × H in cm · 16 × 37 × 17. Origin centred on the floor, front −X in Blender and +X in Unreal. Neutral materials. Without final approval or integration.

Blender 4.5.15 LTS · GLB reimported, 2 boxes, 24 triangles, maximum error 0.000000 cm. SHA-256 897e6fe0e26672896f865a9517216db3b460fee7cafa0ce70608b6ed362c2b6d.

Each box is also a proposed collision volume. Movements in boxes.json, in the UE reference frame. In-game tests, opening clearances, dynamic collisions and readability at a distance pending.

|Box|Group|Material|
|---|---|---|
|Body_00|fixed|body|
|Panel_01|fixed|dark|
