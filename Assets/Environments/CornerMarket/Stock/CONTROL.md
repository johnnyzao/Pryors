# Corner Market · static furnishings

Study for the TestZone. The player requested a single in-engine review of the assembled shop. Real sizes in centimetres. The test target is an aisle, not a held object. Compare at 1.5–5 metres and inspect the edge of a product at 0.6 metres. Keep the two interactive shelves, fridge, checkout and safe independent from this assembly.

## Construction plan and library search

- Reference controls are the approved ShopShelf and ShelfGoods concepts and Docs/Identity/Reference/home.jpg for interior scale and wear. This is a new piece. No older CornerStock mesh exists.
- Adapt ShopShelf's 110 × 48 × 182 proportions, thin front steel bands, 3 cm deck, recessed backs, 8 cm plinth and wood. Use its five shelf heights as the basis for the wall units. The island is cut down and loaded on both faces. Keep the playable ShelfGoods pickup meshes separate. Their carton and turned bottle profiles are useful at display scale. Use lighter revolved fronts for repeated goods.
- The existing WoodCrate at 115 × 90 × 90 is a closed transport chest. Outdoor fruit needs ventilated, open, stacked crates roughly half that width. The household Fridge does not cover a full-width open drink chiller. The SimReady index shows domestic fridges, crates and produce. No external geometry or textures needed.
- The existing ShopFurniture, SteelProps and Dock07 surfaces cover timber, powder coat, black trim, glass bottles and brushed steel. They lack generic printed groceries, cold-room louvres and produce skins. Adapt their regions into the same local atlas with edge padding. Reuse the VTD-finished Dock07 fittings at shelf scale. Printed sleeve artwork and surface relief belong to this set only.

| Component | In the mesh | In the common sheet | Check |
| --- | --- | --- | --- |
| Wall shelves | Side posts, kick, back, 5 decks, top and stock silhouettes | Seams, slotted supports, labels, grain | Floor, ends, camera sightline |
| Low islands | Two accessible faces, staggered shelves and end caps | Pressed steel, print and shelf tickets | Passage between checkout and aisle, both sides |
| Cold cabinet | Recess, fascia, sill, vents, racks and drink rows | Sheet grain, louvres, printed cans, caps | No floating stock or missing lid |
| Groceries | Box, crimped bag, tin and bottle sections | Folding, print, substrate, ink gloss | Label winding and seams |
| Outdoor stand | Staggered slats, rims and produce crowns | Grain, vents, bruising, paper markings | Contact on the pavement and through window |

## Imperfections of the approved controls

| ID | Location and apparent extent | Layer and method |
| --- | --- | --- |
| S1 | ShopShelf front right post, lower 10–12 cm. Limited local edge wear | Reuse the stock powder coat and exposed edge strip |
| S2 | Shelf front bands, continuous narrow handling polish, no deep rust | Dock07 prefinished steel and shop rail regions |
| S3 | Decks stay clean with directional timber grain. Quiet sides and intact backing | Existing colour and linear ORM, physical grain along the shelf |
| P1 | ShelfGoods sleeves are intact with narrow metal at the ends. No prominent tears | Individual print, folded edge masks and cut lid in height |

## Map of ../Concept.png, 1536 × 1024

| Area (pixels) | Observed shape, wear and scale | Treatment |
| --- | --- | --- |
| M1 · x314–563 y467–560 | Slatted wooden crates, dry and yellowed at ends. Orange, red, green apples, large green heads. Lower ventilated green box in the middle. Right and left trays taller than centre. | Grain lengthwise, lighter slats with small gaps, sloped display, irregular produce and dark perforated bin. No rust. |
| M2 · x322–620 and x941–1291 y423–484 | Low front displays. Small gaps, mixed packaging left, pale sleeves, cartons and water on right. Glass belongs to the architecture. | Narrow cases, loaded on street face, staggered stock. No new pane or structural light. |
| M3 · x501–989 y723–982 | Two plain cream and steel gondolas, packed ends, tops uneven. Mild lower kick wear. Intact shelves with short handling polish at front. | Tinned groceries, oil, water, cereal bags, legs, pale backing and zinc price strips. Main rails stay free of stains. |
| M4 · x916–1207 y696–890 | Chiller with dark header, four tall mullions, slim top strips, repeated floor grille, bottles sorted by colour. | Dark powder coat, open cabinet framing, light strip and relief vents. Clean along the top and the recess. |
| M5 · x196–443 y690–956 | Light wall shelves with slender slotted posts. Jars in groups and large quiet gaps. | Recessed back and short rows. Mid-grey brackets and tickets, visible floor. |
| M6 · x1312–1413 y693–841 | Shallow checkout rack with a sparse shelf of wrapped packages, basket and pen cup. | Wall rack alone, preserving clear hands, checkout, till and playable cash. |

No identifiable cuts, stamps or distinct scratches are resolved in the shop image at normal scale. Hidden backs, upper sides, product backs and packaging layouts are inferred.

## Verification in Blender 4.5.15

Evidence belongs in output/corner-market-01/stock. These are isolated asset checks. Grey space is where the shop shell and interactive pieces go in Unreal.

| Group | Revision and evidence |
| --- | --- |
| M1 | fruit01.png → fruit.png. Replaced the pointed produce with continuously shaded rings, varied the leaves, stems and orientation and moved the wood supports out of the bin. |
| M2 | window.png and fruit.png. Two shelf heights and product rows above the window base. The display is shallow and there are no duplicate panes. |
| M3, S2, P1 | aisle01.png → aisle.png. Rear cans and bottles now follow the front profiles at near level. The previous narrow end seams on the packages were too shallow. Reworked the signed normal and occlusion at seals, shelf joints and lips. |
| M4 | cooler01.png → cooler.png. The bottled goods were grouped down the middle. Applied column offsets to the stock and verified four distinct display bays. |
| M5, S1, S3 | entry01.png → entry.png and back.png. Quiet wall gaps, no heavy rust, compressed handling wear on the ends and the zinc rails left intact. |
| M6 | rack.png. Shallow wall rack with an open centre section on each shelf. Nothing added to the checkout itself. |

| Level | Triangles | Median texels/m | Relief | AO spread | Gloss spread | Colour spread |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 45,362 | 493.57 | 5.18° | 0.22 | 0.30 | 0.58 |
| 1 | 15,756 | 487.12 | 5.05° | 0.21 | 0.35 | 0.56 |
| 2 | 8,652 | 493.57 | 5.47° | 0.23 | 0.26 | 0.58 |

All three GLBs pass check.py, verify.py, validate-materials.py and detail.py. The Khronos validator reports zero errors and warnings on each. Blender gave a sampler-sharing notice for the packed ORM. Its three channels use the same UVs and filter. The original cap polygons were triangulated before export to keep tangents. The packed scene reopened for Cycles inspection. Native gameplay, collisions against the player, map lighting, multiplayer and frame cost are outside these checks.
