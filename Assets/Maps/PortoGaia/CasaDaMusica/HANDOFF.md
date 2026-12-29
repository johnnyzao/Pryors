# Casa da Música · Porto 22

One reduced, non-enterable exterior for scenery lot 241. The central Porto installer owns placement. No logo, sign, imported photograph, music, interactive item or gameplay change. The doorway is closed. The forecourt, outer passages and stair are intended for pedestrians.

## Reference and scope

Visual references only, Dale Cruse, CC BY 4.0, consulted 29 December 2026 on Wikimedia Commons. No pixels are included in the model.

- [Overall](https://commons.wikimedia.org/wiki/File:Casa_da_M%C3%BAsica,_Porto,_Portugal_(54828599094).jpg). Pale formed concrete over folded lower planes, large ribbed end glazing, smaller high window and low door bays.
- [Entrance](https://commons.wikimedia.org/wiki/File:Staircase_Detail_at_Casa_da_M%C3%BAsica,_Porto,_Portugal_(54830746945).jpg). Detached stair flight, light tread surfaces and clear guard panels.
- [Facets](https://commons.wikimedia.org/wiki/File:Angular_Facade_of_Casa_da_M%C3%BAsica,_Porto,_Portugal_(54831648382).jpg). Oblique returns and a continuous pale shell.

The footprint, rear service access, crown, drainage and glazing divisions are original adaptations to the lot. The model is not a survey. Preserve the existing daylight and Belomonte pavement.

## Rebuild and import

From the project root, run `blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/CasaDaMusica/build.py` in Blender 4.5.15. The packed blend contains the three levels. The gzip JSON export stores centimetre positions, face normals, metric UVs and simple collision bounds. Blender is right-handed. The importer reverses each triangle once and the export changes the UV vertical convention. Keep the centre pivot, +Z up and entrance towards -Y. Place at unit scale.

Run `import_casa.py` through the queued unattended Development editor with `-ExecutePythonScript -RenderOffscreen -AllowCommandletRendering`. The material compiler requires a renderer. It writes the mesh and concrete material under `/Game/Pryors/Art/PortoGaia/CasaDaMusica`. Placement belongs to `Tools/porto22.py`. Use `python -B Tools/RunTest.py -n 1 -- Tests/porto22_views.py` for the native comparison after staging. Each process receives a separate profile. The reference and staged street views share the same pose, 1600 × 900 viewport, 384 MiB streaming pool, warm-up and 10 s CSV window. Record concurrent activity before interpreting timings.

After importing, run `Tools/porto22.py` separately with `PORTO22_STAGE=1` in the queued editor process environment. The stage writes only `/Game/Developers/Porto22_PortoGaia`, then reloads it and checks the replacement, wall and access. Keep the PortoGaia suffix for the city runtime. The capture test checks the mesh and actor identifiers in both files and records map fingerprints. If the root already contains the replacement, do not claim a before/after comparison.

## Scale and surfaces

- Lot 20 × 30 m. Paved deck 19.70 × 29.70 m, top 2.5 cm, 25 cm embedded. Shell crown at 12.60 m. The stair runs from -11.94 to -8.22 m along Y. Twelve 31 cm treads rise from the deck to 1.86 m. The landing reaches the closed entrance at -6.40 m.
- Levels 0 / 1 / 2 have 3650 / 2002 / 730 triangles. Screen thresholds 1 / .47 / .19. Six material sections, 36 simple collision boxes. The undercut has stepped collision. The crown and end returns use simplified blocking. Collision is independent of visual LOD.
- [Town concrete](../../../Environments/Shared/Town/README.md) at 3 m. Local procedural maps. In Unreal the material uses metric UVs to soften the formwork joints with distance and adds restrained runoff below horizontal seams. Normal is already DirectX. Blender flips only this normal for the authoring view.
- [Dock 07](../../../Shared/Materials/README.md) project sources, VibeTextureDesigner 0.1.0, revision cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28. Reuse stone at 0.8 m, steel and lamp at 1 m, opaque glass at 1.6 m via the existing PortoD2 material packages. Shared 1024² sRGB colour, linear ORM and linear DX normals. Blender uses the matching OpenGL normal files. The guard panels reuse M_ShopGlass. No new texture set, unique bake, Tripo operation or third-party model.
- The packed blend is an editable source, not a game memory estimate. The control file and inspection views are in output/porto22-art-20261229-154241. The stair side finish and high window clearance were corrected after the first neutral inspection.

## Validation boundary

The local source check covered triangle UV area, footprint, height and stair clearance. The Development importer confirmed all three counts and 36 collision boxes. After saving and reopening the isolated map, the pavement, approach, wall and stair traces passed. See `output/porto22-views-e9ruv9yz/import.log`. The two dedicated packages total 181541 bytes. A staged map is not the shared PortoGaia map.
