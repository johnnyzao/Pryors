# Jeweller gallery

Playable TestZone extension of the [purple-key shop](../README.md). Wall footprint 30 × 28.2 m, 846 m², ten times the 9 × 9.4 m building. The first shop, its packed Blender file, its two meshes and its eight surface materials remain unchanged. The gallery is a single static mesh with three authored detail levels. Use a single static mesh component with normal scale, not instancing, because the shared transparent shop glass requires it.

## Placement

Place `/Game/Pryors/Environments/PurpleJeweller/Gallery/SM_PJ_Gallery` at the plot centre, no rotation. All coordinates below are local Unreal centimetres. X in the Blender source is inverted to match the street view after export. The front faces −Y, towards the street. Level floor Z 4, ceiling Z 435. The three frontages are physically joined with two recessed party piers. The upper residences and the three tiled roofs have no public entrance.

| Part | Centre or span | Fit |
|---|---|---|
| Door | (±68, −1400, 4) | Two independent components of the same actor use Building/SM_PurpleJeweller_Door. Mirror one leaf so both pulls meet at the seam. Each travels 140 cm away from the centre. |
| Fascia | (0, −1420, 365) | Face −Y, safe width 880 and height 76. The game places the name. |
| Street display | X ±350, ±780, ±1210, Y −1340 | 360 × 70, top Z 82. The street side is a single pane. Open back towards the aisle. |
| Side cases | X ±1445, Y −900, −350, 200 | Both 60 × 360 shelves accessible from the aisle at Z 83 and 144, with 57 and 66 cm of clearance. |
| Rear room arches | X −1000, 0, 1000, Y 520 | Clear width 400 through Z 266, rising to Z 361 under an elliptical arch. |
| Fixed worktops | Rear room centres, Y 1340 | 360 × 70, Z 99. The lamp heads are fixed to the wall above Z 200. |
| Lighting | See [plan.py](plan.py) | Main lamps Z 325, rear lamps Z 310, street displays Z 265. Place the actual lights below the diffusers. |

Collision is 83 boxes in [boxes.json](boxes.json), each in the order X0 Y0 Z0 X1 Y1 Z1. This includes a stepped approximation of the roof and the arch shoulders. Fine ornament, ceiling lights and plumbing have no independent collision. Only the envelope, fitted shelves and fixed worktops are authored here. The game supplies all loose stock, trays, cabinets, tools, cash, safes and interactive pieces. The circuit boards are fixed high on the wall. There are no prop drawers, collectible images, text or baked-in stock.

## Sources and controls

The player accepted the original [shop study](../Concept.png). Preserve the sober timber, graphite limestone, white plaster, ceramic tiles, ironwork and real working clearances. The reference images for scale and material response remain [Home](../../../../Docs/Identity/Reference/home.jpg) and [Basement](../../../../Docs/Identity/Reference/basement.jpg). The period iron framing is informed by the [Porto municipal heritage survey of an old jewellery storefront](https://visitporto.travel/en-GB/poi/5cd04b56f979e000012c5df5). No external mesh, image or material was imported.

The six textured surfaces and two constant surfaces use the existing [shop maps and recipes](../Building/HANDOFF.md). Blender appends them from the packed original and embeds them in this file. Unreal references their original packages. The two constant materials are clear glass and the translucent-looking opaline bulb, which is an emissive solid. Existing smooth plaster and low-relief walnut have little normal or ambient-occlusion variation. The granite assembly relies on physical joints for contact shade. The ashlar, timber grain, tile pitch and stone joints retain their real scale across the three frontages.

The first verification showed the wall panelling intersecting the arch jambs, the backing of the open shelves and the lintel return. The revised mesh interrupts the dado at each case and arch. The roof uses just the exposed soffits. The three levels use 51,326, 28,704 and 7,334 triangles respectively. The dedicated control script reloads the three GLBs, checks all 83 boxes, traces rays towards the fitted shelf planes and tests free access through each arch and sixteen sliding-leaf positions. It does not simulate the independent gameplay pieces. Native captures of the fully stocked shop and checks of transfers, ownership and refill belong to the integrated run.

## Reproduction

From the repository root with Blender 4.5 and the supplied Building archive. Set the engine variable to the Unreal 5.9 editor executable. The import writes only the Gallery package.

```powershell
$f = "Assets/Environments/PurpleJeweller/Gallery"
$w = "output/PurpleJewellerXL/Gallery"
python -B "$f/plan.py"
blender -b --factory-startup --threads 3 --python-exit-code 1 -P "$f/build.py"
python -B Tools/RunTest.py -n 1 -- $engine "$PWD/Pryors.uproject" "-ExecutePythonScript=$PWD/$f/import_unreal.py" -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics "-abslog=$PWD/$w/GalleryImport.log"
```
