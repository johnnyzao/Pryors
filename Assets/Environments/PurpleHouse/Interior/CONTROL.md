# Purple key house · TestZone interior

Use the approved [home](../../../../Docs/Identity/Reference/home.jpg) as the identity control. This modernist family home spans two plots, viewed from 1–12 m. Local X runs along the front, +Y into the house, Z up. The door faces −Y. All distances in centimetres. The independent shell and thirteen loot actors stay out of this mesh.

| Detail | Reference and placement | Method |
|---|---|---|
| Used timber | Staggered joints and tight dark gaps all along the route in the lower half of home.jpg | Cut the existing HouseFurniture board region into staggered plank runs. Light changes come from its ORM |
| Quiet walls | Uneven off-white plaster in the upper half, scuffs near the bed and window corners | Existing town plaster over the new partition. Retain the approved surface detail, no new stains applied |
| Bedroom | Single bed with dark blue cover, chest and safe separated by cardboard and personal belongings | Preserve HouseSoft textiles, the chest's own edge chips and moving parts. Keep the safe out of the street sightline |
| Loose objects | Papers and discarded containers at the edge of the rug, a meal on the table | Shapes from the town rooms, no print or logos. Keep collision off loose articles |
| Kitchen | Pale patterned tiles, narrow work area and vessels | Existing splashback plus cooktop, utensil rail, sink and upper cupboards |
| Windows and lights | Soft curtains, three low pendants and bedside reading light | Follow the shell's four window openings. Place actual lights through the town plan for daylight use |

Sources are local project assets. The planning reference establishes use, circulation and approximate wear, not exact room coordinates. Furniture dimensions, sheet UVs and levels come from the local Blender exports. SimReady and Dock 07 were checked. No outside assets or new PBR maps needed. See the town and individual prop folders for original sources.

## Assembly and inspection

The top right of the GPT Image concept in `output/PurpleHouse/Concept.png` informed the kitchen. The raw wood, quadrant marks on the faded blue splashback, cookware, checked towels, small coffee pot and abandoned plate are placed individually. The kitchen runs up the side wall to preserve the central route. Jar placement, the sitting area and the desk behind the partition are inferred. The shared furniture retains its original wear. The study has more wall deterioration and darker wood than these reused sheets.

The second concept in `output/PurpleHouse/Concept2.png` sets the wider frontage, window sizes and balcony. The new family room, steel balustrade, study, bedrooms and reading gallery are inferred behind those windows. The kitchen and first seven pivots remain fixed. A 200 cm opening connects the two sides. Climb at Y=330 from X=620 to X=1230, then turn at X=1295 into the gallery. The slab cut measures 610 × 190. A flight of eighteen 18 cm rises reaches Z=328. The usable stair width between the rails is 172 cm. A window and a closed balcony pane are decorative.

Run `python -B Assets/Environments/PurpleHouse/Interior/interior.py` from the root to verify the corner buffers. Run `blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/PurpleHouse/Interior/build_blender.py -- --inspect` to recreate the packed source and twelve inspection views in `output/PurpleHouse/Interior/`. The simplified outer walls, neutral upper slab and models standing in for loot actors are only in the Blender inspection. The game places the thirteen interactive pieces separately at the pivots in `CACHE`.

The Blender and Unreal builds read the same geometry. In the integration run, execute `import_interior.py` with `-ExecutePythonScript`. It targets only `/Game/Pryors/Environments/PurpleHouse/SM_Interior` and uses existing town and household materials with the original furniture UVs. No lamp bake is used in this daylight scene.

| Source check | Result |
|---|---|
| Near, middle and far | 31,582 / 15,711 / 8,220 triangles before engine welding |
| Collision | 159 boxes excluding shell, outer door and loot. The upper slab comes from the facade |
| Static reach | A 43 cm radius swept on a 10 cm grid from the inner threshold and from the upper landing. All thirteen approaches passed within 60–81 cm of their pivots. Each tread passed the rise and depth check |
| Visual checks | Compare Kitchen, Counter, Bedroom, Storage, Lounge and Doorway with the same cameras in Initial. Fixed the dark jamb edge, replaced the broken silhouette in the wall picture and moved the tea towel between the two cupboard pulls |

Lighting, doors, shelf contents, interaction with E, camera clearance, performance and actual material response need the combined Unreal run. The technical inspection omits shelf loot and the real door and window assembly.
