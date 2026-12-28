# Collector House

PRYORS · Legendary key · TestZone. Closed by the player on 27 December 2026. Do not change its look or layout unasked.

## Visit

Run `Tools/Pryors.ps1 Live -TestZone -CollectorHouse -LowMem` with a current Development editor module. This places a player in the entrance court without opening the kit menu. The local Development console command `Pryors.Collector` takes a visitor there from an existing standalone TestZone that has the module. The eastern stair over the test perimeter meets the path at (14950, 600) relative to the block origin. The house centre is (18800, 3500). The separate Watchmaker and its case stay in place.

Aim at the key on the granite surface to the right as you approach the entrance. Press E, then use E on the front door. The existing legendary key (142) stays in the pack. The opposite door opens from the inside. A local test key is provided so reviewers can enter an otherwise locked property.

## Design and scale

The request to increase the original 12 × 11 m two-storey study tenfold is measured in floor area. The footprint is 46 × 31 m. The two floor plates total 2,852 m² gross. Within the outer walls they give 2 × 45.6 × 30.6 m less a 6.16 × 10 m stair opening, or 2,729.12 m² before internal partitions. Four large spaces branch off the central room on each level, paired by 4.6 m openings. An upper gallery wraps the stair. External balconies and roof are architectural details. The two interior floors are playable.

The concept in [Concept.png](Concept.png) was made with GPT Image from [Prompt.txt](Prompt.txt). It guided the entrance, proportions, warm stucco, granite piers and hipped roof. Interior layout, collision, room uses and contents were designed for this prototype. The daylight, sober surfaces, small fittings and wear follow [home.jpg](../../../Docs/Identity/Reference/home.jpg). The portable case follows the existing watch, ring and necklace inventory art. Exposed valuables are distributed by room use. The meshes, layout and stock use PRYORS assets.

## Search and collection

- The ground floor has 126 loose items. Look for bottles at the tasting table, gold and cash in the counting room, and a camera on the first console.
- Upstairs there are 102 loose items, including art, a violin, jewellery and coins. The auction table and reading room give the player several large items to choose between.
- Aim and press E to take one loose item. Each has a separate stock ID. E on the open case takes its contents together and leaves the empty case. Thirty additional pieces of furniture use the existing search and loot rules. B opens the pack. The inventory, capacity, item IDs and key rules are shared with the existing game.
- [PryorsValuablesPlan.h](../../../Source/Pryors/Gameplay/Modes/Simulation/PryorsValuablesPlan.h) sets the contact points and stock. [tables.json](tables.json) defines 26 physical supports in centimetres as name, x, y, top, width, depth and finish. Keep the two in sync. The house origin is separate from the block origin. The Blender mesh inverts local X for import and the instance uses 180 degrees of yaw.

## Rebuild and verification

With a registered edit, run `blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/CollectorHouse/build.py` from the root. It builds two static meshes with three levels each, a packed Blender file, an independent GLB and the matching [CollectorRooms.inl](../../../Source/Pryors/Visuals/CollectorRooms.inl) volumes and light positions. Import [import_house.py](import_house.py) through the Unreal test queue. The editor uses the six FBX files, existing materials and simple collision from the same layout. The GLB is for inspection.

No new PBR maps. `M_Collector_render` tints the shared lime render pale ochre and `M_Collector_felt` tints the woven cloth green for tables and runners. The roof uses `MI_Town_Roof_terracotta`. The wall, lamp and stone families reuse [Dock07](../../Shared/Materials/Dock07) via the Watchmaker materials. The remaining finishes use Homes/First plaster, boards and marks, HomeKitchen and SteelProps. Keep the existing atlas rectangles and base-colour, normal and packed mask channels. The editor binds materials by slot name. The game loads `SM_CollectorFacade` and `SM_CollectorHall`. `SM_CollectorExterior` and `SM_CollectorGallery` are the first version, no longer loaded. Screen sizes are 1, 0.51 and 0.18. The two meshes together contain 38,938, 33,418 and 21,338 triangles respectively. Standalone GLB validation found zero Khronos errors or warnings. All ten materials have three connected maps. Reopening the packed scene and importing the standalone model confirmed all 229 planned contact points on each interior mesh.

Run `python -B Tools/RunTest.py -n 1 -- python -B Tests/testzone_valuables.py --development --capture output/CollectorHouse/qa` after the combined build. Use `--watchmaker` for the other case. The Collector run checks both floors, stair samples, entry with and without a key, the case through a barrier and after collection, the two adjacent items, visible meshes, persistent IDs and pack contents. It does not certify online play, a packaged build or final economy balance.
