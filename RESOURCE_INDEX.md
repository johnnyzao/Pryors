# PRYORS · Resources for building the city

Part of the [city skill](.agents/skills/pryors-city/SKILL.md). Choose a row and open only the useful references, besides the required reading. Paths relative to the root. Confirm the local state before reusing. Presence in Content proves that a file exists, not that it is loaded, approved or in use.

## Where to look first

For materials and lighting follow the [Basement method](Docs/Rules/Assets.md#método-da-cave). In the native trial, `brushed_concrete` and `rusty_metal_04` came from Poly Haven. Consult [the preparation of the materials](Tools/import_knoll_polyhaven.py) without running the import. The local grid in `output/cave-native/qa-p5r4kodu/grid.jpg`, when available, shows in order the original, High tide, Foundry, White room, Violet shift and Wet dock. The study stayed in an isolated copy.

| Task | Source and entry point | What to confirm |
|---|---|---|
| Porto street facades | [V3 kit and installation](Assets/Maps/PortoGaia/River/Facades/README.md) | Apply after site replacements. Preserve the 22 reserved lots and exclude removed shells. |
| TestZone pharmacy | [Building, materials and interactive fixtures](Assets/Environments/Pharmacy/README.md) | Closed on 27 December 2026. An 810 m² hall with 88 stocked fixtures. Keep a 90 cm clear route to every fixture and to both sides of the counters. |
| Available materials | [Shared library](Assets/Shared/Materials/README.md) · [Catalogue](Assets/Shared/Materials/catalog.json) | Consult before creating or importing textures. Confirm scale, channels and scene parameters. |
| PBR textures and wear | [Approved VibeTextureDesigner](Docs/Rules/Assets.md#texturas-pbr-com-vibetexturedesigner) | [Blender + VTD](.agents/skills/blender-vtd-pbr/SKILL.md) by default for ordinary scenery. Dock 07 is the reference study. Distinguish tileable materials from wear calculated on the mesh. |
| Trial in the private plantation | [The Basement](Docs/Plantation.md) · [PryorsPlantationFloor.cpp](Source/Pryors/Gameplay/Plantation/PryorsPlantationFloor.cpp) | BuildEntrance and BuildRoom assemble the space. Refresh handles the variants. The destination is the base in the Menu. |
| Furniture and installations | [F3 fittings](Assets/Environments/Farm/README.md#f3) · [catalogue](Assets/Environments/Farm/catalog.json) · [originals](Assets/Environments/Farm/Meshes) | Dimensions in cm, triangles and materials. Compare with [Unreal packages](Content/Pryors/Environments/Farm). Separate SM_Vent from SM_Rotor and SM_Table from SM_Irrigation. |
| Pots and circulation | [Provisional model](Assets/Environments/Farm/Coca/README.md) · [stations](Source/Pryors/Gameplay/Plantation/PryorsPlantationStations.cpp) · [rules](Source/Pryors/Gameplay/Plantation/PryorsPlantationRules.h) | The six phases of Refresh exclude Wild. Check the accesses with four and twelve pots. [PlantationRules](Tests/PlantationRules.cpp) covers logic, without validating geometry. |
| Concrete and iron | [Source of the study](Assets/Environments/Foz/Models/Studies/KnollPolyHaven/README.md) · [materials](Content/Pryors/Environments/Studies/KnollPolyHaven) | The Basement references M_Knoll_Concrete_PH and M_Knoll_Iron_PH. The knoll is a study. The old references to Clay do not approve a direction. |
| Openings and facades | [Window](Assets/Environments/Interiors/Window/README.md) · [Door](Assets/Environments/Interiors/Door/README.md) · [Gate](Assets/Environments/Interiors/Gate/README.md) | Window is a technical block of 135 × 5 × 110 cm. Confirm the direction of the front and the clear opening before defining the grid. |
| Shops and wharf | [ShopShelf](Assets/Environments/Interiors/ShopShelf/README.md) · [ShippingContainer](Assets/Environments/Interiors/ShippingContainer/README.md) · [WoodCrate](Assets/Environments/Interiors/WoodCrate/README.md) | Local candidates. Compare measurements and state with [Interiors](Assets/Environments/Interiors) before importing. |
| Market Hall | [Hall](Assets/Environments/CornerMarket/Hall/HANDOFF.md), [Displays](Assets/Environments/CornerMarket/Displays/README.md) | Closed on 27 December 2026. A 36 × 30 m tiled building with an open ground floor, four reusable shop fixtures and 15 individual groceries. Reuses the village stock atlas. |
| Village market | [CornerMarket](Assets/Environments/CornerMarket/README.md) | Original TestZone study. Tiled shop with a flat above, two runs of dry goods, produce and an amber bottle for the interactive shelves. |
| Legendary key jeweller | [Gallery and workshop](Assets/Environments/LegendaryJeweller/README.md) · [Goods and stands](Assets/Environments/LegendaryJeweller/Goods/HANDOFF.md) | East TestZone annex. Street key 142, 900 m², 22 glazed counters, 118 loose goods and eight safes. The shell and goods have independent imports. |
| Purple key jeweller | [Shop and fitting plan](Assets/Environments/PurpleJeweller/README.md) · [Jewellery and stands](Assets/Environments/PurpleJeweller/Goods) | TestZone study. Keep the sliding leaf, removable goods and empty stands separate. The two cases use the existing JewelryCounter. |
| Collector House | [Estate, surfaces and stock](Assets/Environments/CollectorHouse/README.md) | TestZone east court, legendary key 142. Two 46 × 31 m floors with an open staircase, 26 supports, 228 loose pickups and a separate jewellery case. |
| Playable buildings | `Docs/Heists.md` · `Source/Pryors/Gameplay/Heists/HouseLayout.h` · `Source/Pryors/Gameplay/Heists/HouseBlocks.inl` | Preserve entrances, interaction volumes, lines of sight and routes. |
| Purple key house | [Estate and rebuild](Assets/Environments/HouseY/README.md) · [Door, letterbox and key](Assets/Environments/PurpleHouse/Entrance/CONTROL.md) | TestZone, purple key 143. 40 × 21 m on two floors, two stairs, 32 stocked fixtures. Its scripts reuse the PurpleHouse interior kit. |
| Repetition and distance | [BlockScene](Source/Pryors/Visuals/PryorsBlockScene.cpp) · [Scenery](Source/Pryors/Visuals/PryorsScenery.cpp) | Look for ISM and HISM. The Porto/Gaia and Marina maps load whole, without a streaming grid. |

## External libraries for concrete gaps

Sources consulted from the [Offsyntax article](https://x.com/offsyntax/status/2134386081701228681). Candidates with no import in this research.

| Need | Resource and licence consulted | First test |
|---|---|---|
| Interior surfaces | [Poly Haven](https://polyhaven.com/textures) · [CC0 for assets](https://polyhaven.com/license) | Compare a sample with the Basement concrete at the same scale. Exclude editorial images from the site. |
| Asphalt, paving, masonry | [ambientCG](https://ambientcg.com/) · [CC0](https://docs.ambientcg.com/license/) | Check the real size of the repetition, the orientation of the normal and the texture memory. |
| Reference modules | Kenney [City Kit Commercial](https://kenney.nl/assets/city-kit-commercial) and [City Kit Roads](https://kenney.nl/assets/city-kit-roads), both CC0 | Measure fittings, pavement, curve radius and useful width against the vehicles of the game. |

When incorporating a resource, record in the family README the author, item URL, licence and date, original, changes, Unreal destination and test evidence. Update the corresponding row when the path or state changes. Propose an alternative if the index is out of date or coverage is missing.
