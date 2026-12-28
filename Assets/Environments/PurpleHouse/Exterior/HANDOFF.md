# Two-plot house exterior

The second concept at ../Concept2.png replaces the initial single-plot design. The reference for the lived-in finish and frosted glass is [the first home](../../../../Docs/Identity/Reference/home.jpg). The requested architectural change applies to this house only. The artwork and generated sources are internal to PRYORS.

## Rebuild and placement

Use the parent import_house.py with Unreal -ExecutePythonScript. The importer calls the shared town-building generator with a private target and checks mesh bounds, triangles, three LODs and the presence of all six materials. It writes SM_Exterior, M_ExteriorRender, M_ExteriorStone and M_ExteriorOak in /Game/Pryors/Environments/PurpleHouse. Door, lock, mailbox, first floor finish at ground level, internal partitions, stairs, lamps and loot are separate. The upper balcony is visible from outside behind fixed glass. There is only one entry.

The pivot is the original entry axis at pavement level, not the geometric centre of the wider house. Front normal is -Y. Walls span X -450 to 1380 and Y -470 to 470 cm. The ground floor opens between the wings at X 430 to 450 and Y -300 to -100, with 250 cm headroom. The hall threshold is 4 cm high with a clear 136 by 240 cm opening. The intermediate floor underside is at 308 cm and its walkable surface at 328 cm. The stair aperture spans X 620 to 1230 and Y 235 to 425. Ceiling underside is 632 cm. The two storeys use separate collision boxes with no full-volume blocker. Roof collision follows the stepped town model convention.

Run python -B Assets/Environments/PurpleHouse/Exterior/check.py before importing. Run Blender 4.5 in background with blender_source.py to save the packed, editable scene and a standalone LOD0 GLB. The latter is a review copy. Unreal and Blender both consume the same exterior.py triangle data. The Blender projection approximates the world-space material parameters. It uses OpenGL normals and baked albedo, while Unreal uses the native DirectX maps. No new texture upload is needed.

## Surface sources

| Use | Source | Projection |
|---|---|---|
| Warm weathered exterior | Shared/Town procedural Plaster, broad shade and wear near the roof and splash zone | 185 cm |
| Plastered interior, ceiling and trims | Shared/Town MI_Town_Trim_cloud | 300 cm |
| Granite cladding | Shared/Town Concrete base and normal with broken courses in geometry and restrained variation at grade | 68 cm |
| Clay roof | Shared/Town MI_Town_Roof_terracotta | 200 cm |
| Upper floor | Homes/First T_OldBoards, existing FirstBoards package | 270 cm |
| Shutters, frames, iron, opaque glass and small fittings | Art/Town M_Town_Paint with the colour and roughness encoded in two UV channels | Shared parameters |

The town surfaces are project-owned procedural sources. Reuse the installed home boards and keep their original provenance. Dock07 was checked for plaster, glass, joinery, iron and stone. The native town textures offer the same surface roles without duplicating texture packages. No external model, image or audio was downloaded. No Tripo operation. No new 2D asset is presented to the player.

Use output/PurpleHouse/Exterior for the comparison views and checks. The archived single-plot study under single is superseded. Player approval, runtime light, placement, live collision, the lock and performance require the integrated Unreal test.
