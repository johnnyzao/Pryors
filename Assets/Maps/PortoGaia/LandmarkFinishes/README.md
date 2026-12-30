# Porto landmark materials and architectural details

The [current district layout](../Districts/plan.py), surveyed actor transforms and the actual host geometry determine placement. The approved [street](../River/Facades/Street.png), [cellar](../River/Facades/Cellar.png) and [street study 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg) guide the stone bases, ironwork, plaster and restrained wear. Keep the existing entrances, rooflines and circulation.

## Materials

The [city installer](../../../../Tools/porto_landmarks.py) calls `finishes.build(ue, rebuild=True)` to write the 13 material graphs in `/Game/Pryors/Art/PortoGaia/LandmarkFinishes`. Calling `build(ue)` alone skips installed packages. The installer then calls `finishes.install(ue)` on the placed level and `finishes.verify(ue)` after reloading. The exact host tag, mesh and original slot must agree. Neither function changes the source mesh or saves the level.

The surveyed baseline has 30 matching meshes and 61 material slots. Serra do Pilar uses the same plaster in two slots. The church, station and market used a chequered indoor floor on exterior masonry. Their pale stone now uses staggered courses. The stadium field uses shared turf with mowing, grain and wear around goalmouths and the centre. Preserve unrelated slot assignments including the market paving, the bookshop floorboards, its atlas and stained glass, existing ceramics and the Carmo panel.

| Family | Library set | Repeat |
| --- | --- | --- |
| Granite, Pier, Ashlar, Quoin, Basalt | Dock 07 stone | 80 cm |
| Render, Formwork | Dock 07 wall, Town concrete | 300 cm |
| Glazing, CurtainWall | Dock 07 glass | 160 cm |
| Canopy | Dock 07 ivory | 150 cm |
| Stand, Cast | Dock 07 navy and lamp | 100 cm |
| Pitch | Ground turf | 230 cm |

The architecture uses world centimetres relative to the actor origin so enlarging a building preserves surface scale. The pitch uses the Grand mesh's continuous four-metre UV0 across the three levels. All graphs reuse installed textures. See the [material library](../../../Shared/Materials/README.md) and [outdoor ground](../../../Environments/Street/Ground/README.md) for sources and licences. The normal maps in Unreal already have the required DirectX convention.

## Geometry

Run `blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/LandmarkFinishes/build_trim.py` from the project root using Blender 4.5. The builder checks 64 attachment points against the original six packed sources before authoring the additions. It respects the scale and setback baked into the cathedral. The lofts follow the original Carmo and cathedral method. They reuse Dock 07 stone and lamp iron, with metric UVs in the packed scene. The engine uses the Quoin and Bridge Iron surface graphs.

| Host | Added relief | Triangles near / middle / far |
| --- | --- | --- |
| Clérigos | Projecting stone rain channels, iron downpipes, portal shoes and fanlight | 1,116 / 576 / 164 |
| Sé | Open stone rain channels and straps on the oak stiles | 640 / 320 / 144 |
| São Bento | Socketed rain pipes and framed iron grilles in the lower plinth | 2,628 / 1,148 / 236 |
| City Hall | Wing drains, entrance fanlight and parapet shoes | 1,084 / 528 / 140 |
| Palácio da Bolsa | Corbelled outlets, pier shoes and iron rings on the gates | 960 / 468 / 140 |
| Carmo | Channel mouths, side drains and door straps clear of the tile panel | 2,784 / 1,344 / 368 |

`trim.build(ue)` imports the three levels from `Trim.json.gz`. Call `trim.place(ue)` after the district fit, then `trim.verify(world)` after reopening. Each tagged actor inherits its host transform at installation. The six separate actors have two slots each, no additional collision, no dynamic shadows and a 110 m draw limit. Only the coordinator writes the level.

Install the open hall variants before applying finishes. `SM_SaoBentoHall` and `SM_CasaDaMusicaHall` keep their original tags and use the same material rules. The trim importer also derives `SM_Trim_SaoBentoHall` from the Blender triangles. It leaves out all five central grilles to clear the station entrances while keeping the four wing drains. Its levels contain 1,728, 848 and 176 triangles. The original station still uses the full set. Reinstalling either host changes the detail mesh in place.

## Verification

The offline checks on 29 December 2026 covered texture references, isolated shader compilation with stand-ins for engine functions, original model contacts, metric UVs, winding, triangle counts and repeated mock installation. The largest measured attachment error was 0.51 mm. These checks cover source data. The coordinator's Unreal pass owns the rendered result, saved map checks, walk tests and frame timings.
