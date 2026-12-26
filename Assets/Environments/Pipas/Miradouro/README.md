# Pipas Miradouro

## Decision and scope

The player selected proposal 1, Miradouro, on 26 December 2026. This is the approved version 1 environment for the Pipas lobby. The yard remains on its existing flat playable surface. Beyond it, the landscape slopes down into a valley, with separated groups of houses and vegetation, Porto and Gaia in the distance, and the bridge. The images are cut-out cards placed on the generated terrain.

The source images were generated for the Pipas background study on 26 December 2026. They contain no third-party source material. `build.py` and `atlas.py` produce the three study options and atlas. `export_fbx.py` turns option `a` into the three static meshes consumed by Unreal. `Exports/pipas_miradouro.blend` keeps the editable Blender scene. Rebuild the atlas and layout with Python, then run `blender --background --python export_fbx.py` from this directory.

## Runtime assets

`SM_Pipas_Miradouro_Land` is the terrain. It uses the shared `M_Ground_Pad` material. Its runtime component has collision disabled. The shared runtime_layout.py joins the first ring to the dirt apron and simplifies distant rings. The original playable yard provides collision up to 13 m beyond the boundary, including the 10 m map trigger. The nearby vegetation follows the same slope as the generated terrain. `SM_Pipas_Miradouro_Road` uses the shared `M_Ground_Road` material. `SM_Pipas_Miradouro_Cards` uses the masked, unlit atlas material and has no collision. The combined layout has 1,176 card triangles, 2,332 terrain triangles and 96 road triangles. The atlas is 2048 × 2048 RGBA. The FBX files are generated from `out/a.json` and `relief.json`, with the plan axes converted through `PryorsMatine::Point` and scaled from metres to centimetres.

Import or refresh these assets with the Unreal Editor 5.9 Python commandlet using `-run=pythonscript -script=Tools/import_pipas_miradouro.py -AllowCommandletRendering -RenderOffscreen`. The regular Pipas importer remains separate. `PryorsMatine.cpp` uses the Miradouro assets when all three meshes are present and falls back to the existing panorama if an import is incomplete.

## Verification

The revised land and cards total 262,115 bytes in the editor. The atlas and roads are reused. Pass -PipasReliefOnly to update both meshes without importing the road or map. Pass -PipasLandOnly for a geometry-only land refresh. The Valley meshes use Blender metres and the local yard axes mapped to Unreal. The import checks all three dimensions against the source before accepting the mesh. The previous mesh set remains separate. The cooked footprint and isolated GPU cost have not been measured.


The flat rim varies in width along the perimeter. Overlapping banks break up the slope while preserving road clearance. export_fbx.py writes terrain anchors to Source/Pryors/Visuals/PryorsMiradouroTrees.inl for existing trees at staggered depths. No additional instances or textures are required.
