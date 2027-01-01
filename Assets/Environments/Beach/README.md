# Porto beach props

See [Full4](Full4/README.md) for the nine revised models and two dry-sand details. Use the full asset paths in Full4-layout.json. The original source catalogue below describes the Full3 control.

## Full3 control

The player authorised modelling from two sheets on 31 December 2026. Finished appearance and main map placement await separate review. All meshes are static decoration, with metres in Blender, centimetres in the engine, the pivot at the footprint centre on the ground, one material per mesh and three authored levels. Sources are organised by piece. The live packages are under /Game/Pryors/Environments/Beach. The only placements are isolated Developers studies. PortoOuter/after3 is the baseline.

## Surfaces

One 2048 square trim atlas for the set. The shared furniture and steel sheets, Cave work surfaces and neighbourhood finishes do not combine salt-bleached planks, black hull planks, worn red paint, net, canvas and rubber at boat scale. surface.py reuses the project Rabelo colour, normal and packed masks, including its Dock07 iron, as the basis for these strips. New wear follows the plank edges, with embedded pegs, weave, folds, corrugation, abrasion and faded paint. The source normal is OpenGL, imported with one green flip. ORM is ambient occlusion, roughness and metallic. Horizontal wrap is intentional. The alpha holds diamond mesh in the last strip.

| Row | Surface | Row | Surface |
|---|---|---|---|
| 0 | Tarred hull | 8 | Rubber |
| 1 | Red strake | 9 | Zinc sheet |
| 2 | Exposed oak | 10 | Rust |
| 3 | Salted timber | 11 | Faded pennant |
| 4 | Whitewash | 12 | Leaves |
| 5 | Iron | 13 | Worn towel |
| 6 | Hemp | 14 | Muted pail |
| 7 | Canvas | 15 | Net |

## Reproduction and tests

Use the project machine gate for surface.py and Blender. From the project root run the following for a named piece, replacing FishingBoat as needed. The packed Blender source, validation GLBs and engine FBXs are written to the piece directory. Do not overwrite any approved version. The tests use the project decoration kit. Collision dimensions and rotations are in prop.json, with individual members for the open frames. The wreck has a deliberate break aft of centre.

    python output/armas-finas/gate.py -- blender -b --factory-startup -t 2 --python-exit-code 1 -P Assets/Environments/Beach/build.py -- FishingBoat
    python output/armas-finas/gate.py -- python -B .agents/skills/pryors-decor/scripts/check_prop.py Assets/Environments/Beach/FishingBoat

The study folder output/praias-objetos contains the comparison images, native evidence, run logs, placement data and reserved locations. Only use the project test queue with isolated user folders for native checks. Individual inspection levels force the three LODs for comparison. The combined level uses automatic selection and keeps blocking silhouettes. No overlap of production map ownership is required.

## Checked sources

| Piece | Near | Mid | Far | Ceiling | Collision boxes | Trim rows | Study |
|---|---:|---:|---:|---:|---:|---|---|
| FishingBoat | 1644 | 540 | 324 | 1800 | 52 | 0, 1, 2, 3 | FishingBoatA |
| Wreck | 1800 | 728 | 332 | 2000 | 158 | 0, 2, 3 | WreckA |
| FishingHut | 1428 | 696 | 328 | 1500 | 8 | 0, 2, 3, 4, 5, 9, 10 | FishingHutA |
| BeachBar | 1588 | 776 | 388 | 1650 | 4 | 2, 3, 4, 5, 9, 10 | BeachBarB |
| Dinghy | 1184 | 570 | 188 | 1500 | 24 | 3, 5, 6, 8 | DinghyA |
| Boardwalk | 342 | 170 | 110 | 350 | 9 | 2, 3, 6 | BoardwalkA |
| BoardwalkEnd | 294 | 128 | 86 | 350 | 7 | 2, 3, 6 | BoardwalkEndA |
| OpenLounger | 340 | 112 | 78 | 360 | 15 | 2, 5, 7 | OpenLoungerA |
| FoldedLounger | 192 | 72 | 58 | 200 | 5 | 2, 5, 7 | FoldedLoungerB |
| Parasol | 380 | 180 | 32 | 400 | 5 | 2, 3, 5, 7 | ParasolA |
| Windbreak | 344 | 160 | 72 | 400 | 7 | 3, 6, 7 | WindbreakA |
| FishingGear | 689 | 279 | 170 | 700 | 2 | 2, 3, 4, 6, 10, 15 | FishingGearShow1 |
| LobsterPot | 247 | 69 | 38 | 250 | 2 | 2, 3, 5, 6, 10, 15 | LobsterPotShow1 |
| Driftwood | 342 | 155 | 83 | 350 | 5 | 2, 3 | DriftwoodShow1 |
| Branches | 346 | 165 | 101 | 350 | 11 | 2, 3 | BranchesShow1 |
| WatchChair | 608 | 324 | 204 | 650 | 17 | 2, 3, 4, 5 | WatchChairShow1 |
| Warning | 114 | 62 | 28 | 120 | 5 | 0, 1, 3, 4, 5, 10 | WarningShow1 |
| Direction | 100 | 54 | 34 | 100 | 4 | 0, 2, 3, 10 | DirectionShow1 |
| Shower | 410 | 204 | 94 | 420 | 5 | 2, 3, 5, 9 | ShowerShow1 |
| WasteDrum | 196 | 108 | 56 | 200 | 1 | 5, 8, 10 | WasteDrumShow1 |
| Flag | 182 | 72 | 42 | 200 | 1 | 5, 6, 7, 9, 10, 11 | FlagShow1 |
| Succulent | 180 | 90 | 36 | 180 | 0 | 1, 12, 13 | SucculentShow1 |
| Belongings | 544 | 280 | 157 | 550 | 7 | 3, 4, 5, 6, 7, 8, 10, 13, 14 | BelongingsShow1 |

Triangle totals with one instance of each checked prop are 13494 / 5994 / 3039.

## Trial status

The 23 meshes were imported and photographed in the Developers gallery. All 69 GLBs passed check_prop. One opaque material M_Shore serves the general props. M_ShoreNet is a two-sided masked material using the same atlas for FishingGear and LobsterPot. The succulent has no blocking collision. All signs are pictograms. The prop comparison sheets pair the daylight views with the concept and include native-size crops, reverse and end views, a play-distance frame and forced LODs. See checked.json in output/praias-objetos.

The combined trial under /Game/Developers/BeachStudy/Full3/PortoGaia uses a fresh duplicate of the main level with Outer239125f60c4859, the same bank revision as the after3 comparison. It contains the six beach approaches, with handoff coordinates published in meeting.json. The separate city-edge transformation is outside this map. The bar and hut are closed. The boat on supports is a rolled instance of the same mesh with two pieces of driftwood.

The validation uses both simple and complex Visibility traces on placed cover. The opening aft of centre in each wreck should let probes through. These tests do not simulate damage. See combined.md and combined-cost.csv in the study folder. Contact probes use chair leg centres, bench supports, tarp post centres, table base ends, low vertices of each new rigid model or the footprint of other props. Soft shadows sometimes appear detached even at confirmed contacts. The shared atlas has low local AO variation and the waste drum has little roughness variation in the material detail check. The shower base collision extends roughly 5 mm beyond each end. These remain subject to visual review.

