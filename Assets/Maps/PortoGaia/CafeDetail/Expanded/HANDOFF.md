# Café Vilar and the tavern, expanded rooms

**Offline handoff, 29 December 2026.** The player requested much larger, playable rooms for team combat, a lived-in tavern and a stronger Vilar upper facade. The current level, previous installation scripts and original building packages are untouched. The Porto coordinator owns the fresh rehearsal, native checks and level save. The older [frontage-only version](../HANDOFF.md) remains available.

## Placement

Keep the existing host pivots, yaw and unit scales. No map-wide rescaling is needed. The kitchen, open routes, counters, floor, furniture and upper structures follow the dimensions of each new shell. Measurements use the current central [inventory](../../../../../output/porto-renew-29/inventory.json) and geometry from lots 253 and 360. Neither lot is a district replacement in [plan.py](../../Districts/plan.py). The map hash in the [offline report](../../../../../output/porto-cafedetail-team29/expanded/offline.json) matches the [root baseline](../../../../../output/porto-renew-29/baseline/results.json) surveyed from 20:48. The photos were never used to place the buildings.

| Site | Previous room | Expanded room, wall to wall | Connected player-centre area | Street and side opening widths |
| --- | --- | --- | --- | --- |
| Porto27_Tavern | 9.00 × 9.45 m | 18.90 × 14.65 m, 276.89 m² | 139.58 m² | 2.06 and 2.50 m |
| Porto28_CafeVilar | 24.50 × 13.42 m | 36.50 × 15.02 m, 548.23 m² | 326.62 m² | 2.60 and 2.60 m |

* Reserve the original 21 × 20 m lot for Porto27. The previously closed east and rear bays now open into the main room. Full-height masonry protects the side passage. Two arches, a rear return and the two ends of the bar give flanking options. The dividing screens and stone posts break the direct lines between the seated groups. Retain the original wine-glass plate, street doors, shade and balconies. No sign text was added.
* Reserve local X −24.50 to +12.50 m and Y 0 to +15.60 m for Porto28, including the negative-X wing. Keep the existing 3 cm base offset. The bar and open kitchen sit 1.60 m further back. Seating and preparation islands have separate routes to the new west passage. The extended ground floor carries 18 tables and 72 dining chairs at their original scale. Keep the 18 existing front windows and the V3 upper shell in place. The extension adds nine front and twelve side windows, custom stone courses, tiled panels, shutters, iron railings, 13 balconies across the complete front, clay chimney pots and folded curtains. Upper storeys are architectural shells.
* Keep unobstructed approaches to the second thresholds at local (+10.32, 5.80) m in the tavern and (−24.37, 9.30) m in Vilar. The projected walls remain 3.60 m and 2.63 m from other planned lots and 5.29 m and 2.96 m from the nearest StreetLinks walk centre lines. Recheck the relevant district outlines and link exclusions when fitting other changes.

## Editor integration for the next trial

In a fresh editor process, select the single pair `('CafeDetail/Expanded','detail_cafe')` in the central details list. The [installer](detail_cafe.py) reuses the parent installer privately and keeps the original module API. Do not select both versions. The existing editor directory stays on the earlier version until the coordinator chooses the new one. The four newly written mesh packages use `/Game/Pryors/Art/PortoGaia/CafeDetail/Expanded`. There is no map I/O here.

| Asset | LOD0, LOD1, LOD2 triangles | Contact |
| --- | --- | --- |
| SM_Porto27_Tavern | 39,287 / 17,879 / 5,528 | 113 boxes including table and stool bounds plus the original type of convex roof |
| SM_CafeVilar | 94,469 / engine reduction to 48% / 20% | 87 updated barrier actors and 49 additional boxes in the mesh |
| SM_CafeDetail_Tavern | 3,444 / 2,216 / 796 | No collision, 84 m draw limit |
| SM_CafeDetail_CafeVilar | 8,624 / 4,912 / 1,896 | No collision, 84 m draw limit |

LandmarkFinishes needs no alias. Keep `Porto27` with `SM_Porto27_Tavern` and `M_CM_Architecture_MarketGranite`, and `Porto28` with `SM_CafeVilar` and `MI_Pharmacy_granite`. Keep the stock finish pass after placement. The installer targets only these two host actors, their existing 87 hidden barriers, three non-blocking tavern instance batches (14 tables, 59 stools, 54 amber bottles), their pendant lights and the two `PortoCafeDetail` actors. Extra lamps use `PortoCafeRoomLight`. In total the tavern uses 12 and Vilar 16 pendants. Lighting uses movable lights without shadows. Check culling, overlap cost and the 24.50 m draw limit in the combined game. The two original standalone installers assume the old tables, barriers and lights. Run them only for the baseline, before this pass.

```python
import detail_cafe
asset_report = detail_cafe.build(ue)
before = detail_cafe.place(ue)
assert detail_cafe.place(ue) == before
# The coordinator installs finishes and saves and reopens the combined trial.
assert detail_cafe.verify(world) == before
sweeps = detail_cafe.walk(world)
```

[Source controls](CONTROL.md) describe the original surfaces and contact rules. [service.py](service.py) reuses existing Homes kitchen and living geometry and atlases. [tavern.py](tavern.py) uses the CornerMarket workshop, the original foundation footprint, interior stock and fitted joinery. The bar and east service cupboard have ceramic and stone panelling, glass case, plates, taps, existing home artwork, lamps, radio and shelf stock. [vilar.py](vilar.py), [upper.py](upper.py) and [trim.py](trim.py) retain the approved lettering, stone, pharmacy materials, woodwork and glazed frontage. Separate return planes prevent the former overlap at Vilar's granite corners. The original source catalogue and material recipes are linked in the [first handoff](../HANDOFF.md). All surfaces use installed project materials. No new texture, purchased operation, outside model or new visible text was needed.

## Combat and verification

[Routes](routes.json) are in **local centimetres**, positive Y into the building. Ground is +5 cm for the tavern and 0 cm for Vilar relative to each host. Each plan has seven continuous paths, four blocked and two open test segments at the stated heights above the floor, one proposed objective approach and four proposed stock approaches. These are clear standing points. They do not spawn loot or add mission triggers. Use the surfaces in [Tavern.json](Tavern.json) and [CafeVilar.json](CafeVilar.json) for the corresponding props and contacts. Check the floor, reach and any larger stock footprint separately with the gameplay team.

[check_rooms.py](check_rooms.py) checks 42 cm radius paths against local collision, two players side by side over 2.40 m at every threshold, survey terrain, material packages and neighbouring footprints. Connected area excludes the buffered obstacles. It estimates the largest contiguous area available to the player centre. It does not measure navigation mesh area. Collision uses measured local table and stool bounds offline and engine mesh bounds on import.

* All 14 planned paths, 8 blocked and 4 open lines passed. The tightest path margins beyond 42 cm are 13.94 cm and 20 cm. With two players 90 cm apart, the minimum additional margin at the tavern doors is 16 cm at the front and 38 cm at the side. Vilar has 43 cm on both. All ten proposed interaction approaches are in their room's connected region.
* Native risks to verify include the 13.69 cm sampled exterior step at the tavern and the 3 cm step at Vilar, camera retraction beside the arch and kitchen island, visibility over half-height cover, 94° and 85° shoulder views, both escape directions with two clients, lighting overlap, memory, culling and reduced geometry at street range. Verify the actual level's street and upper-building batches, projectiles, textures, material overrides and reloaded collision after the full district installation.
* [Blender source checks](check_source.py) reopened both project sources and all four FBX files, compared dimensions, material sets, UVs and counts and checked the roof. [Editor double](../../../../../output/porto-cafedetail-team29/expanded/editor_contract.py) exercises repeated builds and placement, migration from the earlier trim, copied state, moved and scaled hosts and rejection of missing, duplicate, stale and colliding state. It simulates native functions including import and LOD reduction. Its [log](../../../../../output/porto-cafedetail-team29/expanded/editor.log) is offline evidence only.
* [Comparison and images](../../../../../output/porto-cafedetail-team29/expanded/comparison.md) use the assembled models with real project materials. Identity checks use [Café Vilar and Porto](../../../../../Docs/Identity/README.md), [Street](../../River/Facades/Street.png), [Cellar](../../River/Facades/Cellar.png) and [street study 06](../../../../../Docs/Identity/Reference/PortoStreets06.jpg). Restrained daylight, granite, iron, ceramic and worn timber retain the existing neighbourhood. Native integration and player approval remain open.

Rebuild each source in its own Blender 4.5.15 process. Only rebuild before the next editor session.

```powershell
$folder = 'Assets/Maps/PortoGaia/CafeDetail/Expanded'
foreach ($name in 'trim','vilar','tavern','check_source') {
    blender -b --factory-startup -t 1 --python-exit-code 1 -P "$folder/$name.py"
    if ($LASTEXITCODE) { throw $name }
}
python -B "$folder/check_rooms.py"
python -B output/porto-cafedetail-team29/expanded/editor_contract.py
python -B Tests/porto27.py
python -B Tests/porto28.py
python -B Tests/languages.py
python -B Tests/foreign_names.py
```

