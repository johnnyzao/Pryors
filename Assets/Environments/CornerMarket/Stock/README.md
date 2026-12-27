# Corner Market stock

A single static furnishing set for the TestZone shop in [the GPT Image concept](../Concept.png). The live register, loot shelves, accessible fridge and ATM are independent gameplay actors. None of the groceries on this mesh are inventory items. The refrigerated wall bay has open display fronts with mullions, kick grille and unlit diffusers. It adds no transparent surface or local lights. The street window glass belongs to the building.

## Source and material

Built in Blender 4.5.15 LTS using centimetres in the authoring script. Local UE coordinates (x,y,z) map to Blender metres (x,-y,z) × 0.01. The pivot stays at the shop origin. The floor is 4 cm above the pivot. The visible spread, including the outdoor crates, is x −577 to 579, y −424 to 536 and z 4 to 226. The ten collision boxes are listed in manifest.json as centre and full size in UE centimetres. The open space behind and in front of the counter must remain accessible. The wall display starts 121 cm above the floor.

The static mesh has one CornerStock slot and a 1024 × 2048 sheet, padded by six pixels per island. BaseColor is sRGB. Normal is tangent-space OpenGL. Flip green once in the Unreal import settings. ORM is linear occlusion, roughness and metallic. The GLBs and packed scene are standalone.

- The project ShopShelf and ShelfGoods controls informed shelf construction, angular profiles and scale. The originals are unchanged.
- The timber, edge strips, bare metal, cans, bottles and paint reuse project ShopFurniture and SteelProps regions and the project's Dock07 VibeTextureDesigner steel maps. See [the shared material record](../../../Shared/Materials/README.md) for the VTD 0.1.0 recipe and origin.
- The family lacked food packaging, fresh produce, punched back panels, tissue and carton folds and cooler vents. The atlas script supplies 32 bespoke English labels, patterned product sides, carton seams and a signed height gradient for vents, produce and closures. Label lettering uses the project's Barlow Condensed Bold. No third-party model is included. This is a market-specific atlas under review.
- Aisle and display heights follow the agreed shop plan. The exact SKU layout, rear faces and support details are inferred. There is no new sound or interaction.

## Reproduction

From this directory, run the three commands in order.

~~~powershell
python -B atlas.py
blender -b --factory-startup --threads 3 --python-exit-code 1 -P build.py
blender -b --factory-startup --threads 3 --python-exit-code 1 -P build.py -- --rows
python -B check.py
~~~

The Blender export names the main mesh SM_CornerStock.fbx and its two reduced levels SM_CornerStock_LOD1.fbx and SM_CornerStock_LOD2.fbx. The three GLBs use numbered suffixes starting at 0. No Nanite. Collision is provided separately, never as one hull around the whole shop.

## Verification scope

The second pass builds four independent product rows for the unoccupied boards of both interactive shelves. During the first in-game test, the original blank boxes stood out in red, cyan and yellow beside printed packs. These replacements reuse the stock atlas, UV regions and label geometry. They have no collision and disappear through the existing shelf sequence. Each fits within 104 × 44 × 31 cm with its base at zero. The four meshes have 738, 108, 108 and 302 triangles. Each GLB passed Khronos validation without warnings.

The combined model uses a targeted static test for the offset floor and ten boxes. It checks every GLB triangle for nonzero area, winding, UVs and duplicate oriented triangles. It also checks tangent values, limits, material count, clearance around reserved interactive fixtures and reduction between levels. It does not simulate character motion or validate all possible intersections. See CONTROL.md for the component and surface checks. TestZone integration, lighting, interaction reach, native collision, frame time, multiplayer and packaging need separate Unreal verification by the coordinating session.
