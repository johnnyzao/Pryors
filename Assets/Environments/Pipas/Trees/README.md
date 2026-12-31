# Pipas trees

Six lightweight Pipas pilot meshes adapted in Blender from the existing approved local vegetation families. The existing masked foliage and solid bark materials and atlas maps are reused. No outside or newly generated textures are used.

| Unreal mesh | Adapted base | Approximate size | LOD0 / full LOD triangles | Collision |
|---|---|---:|---|---|
| SM_Oak | SM_LandRound | 4.81 × 3.79 × 4.84 m | 586 / 586-276-53-23 | 40 × 40 × 170 cm |
| SM_Birch | SM_LandCork | 4.91 × 3.96 × 6.24 m | 558 / 558-276-53-23 | 72 × 72 × 190 cm |
| SM_Cork | SM_LandCork | 5.99 × 4.84 × 5.47 m | 558 / 558-276-53-23 | 72 × 72 × 190 cm |
| SM_Pine | SM_LandPine | 6.88 × 6.10 × 8.01 m | 518 / 518-228-53-15 | 52 × 48 × 380 cm |
| SM_Olive | SM_LotOlive | 4.11 × 3.68 × 4.91 m | 444 / 444-127-45 | 44 × 44 × 185 cm |
| SM_Rosemary | SM_LandHeath | 2.15 × 1.59 × 0.44 m | 298 / 298-96-18 | None |

For every LOD0 tree, the build filters the solid material's foliage-core UV patch while preserving the bark UV patch. It then duplicates 35% of the masked leaf cards, scales and rotates them slightly, and offsets them by a few centimetres to add leaf depth. Rosemary receives the card layer without core filtering. LOD1 and farther use the source crowns. All tree levels use the shared wood builder.

The birch narrows its outer crown, lengthens its trunk and drops the outer canopy vertices by up to 52 cm. It uses a dedicated pale neutral shader for the bark UV region. The same shader switches back to the original atlas colour for the higher UV region used by the source's distant solid foliage, so the crown stays green at distance. Its normal and ORM channels use the shared solid atlas.

Pivots are preserved. Blender imports the source FBX vertex data in centimetre values with an object scale of 0.01. The deformations are applied in that local centimetre space before export. Unreal's imported bounds are in centimetres and match the build report.

Screen sizes follow the source families. Oak, Birch and Cork use 1.00, 0.30, 0.09 and 0.035. Pine uses 1.00, 0.30, 0.09 and 0.04. Olive uses 1.00, 0.30 and 0.09. Rosemary uses 1.00, 0.10 and 0.035. Tree collision boxes cover the trunk only.

The reusable build script writes all FBXs into the fbx folder from the local approved sources. Rebuild with Blender 4.5 from the project root using blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/Pipas/Trees/build.py. Import into /Game/Pryors/Environments/Pipas/Trees from Unreal Development using Tools/RunTest.py and the editor's -ExecutePythonScript=Assets/Environments/Pipas/Trees/import_trees.py.

This is a Pipas pilot adaptation of the approved species study. Appearance and performance in the live world still require the matched Unreal before/after comparison.
