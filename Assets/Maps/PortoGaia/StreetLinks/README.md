# Porto street passages

The source plans use metres in east, south, height order. The editor accepts
centimetres. Keep the River lot indices stable. Special sites, playable
entrances, the two landmark reservations and the districts in
[`plan.py`](../Districts/plan.py) take precedence over scenery.

## Street furniture on the finished map

Use desktop Python with NumPy and Shapely 2.2. Run from this directory.

    python -B plan_details.py --check
    python -B ../../../../Tests/porto_district_paths.py

`details.json.gz` covers the 56 sections of 38 named roads on both banks.
The 450 candidate groups contain 856 visible pieces. Riverfront seats face
the water. Avenues use longer groups with stone seats and planters. Side
streets get shorter pairs. On slopes, lamp posts and bollards fit where the
ground varies too much for a seat. The seven models keep their authored
scale, materials, contacts and detail levels. Both bench types, both lamp
types and the planter cast shadows in this layer. Keep bollards, bins and
hidden seat contacts out of the shadow pass. The original groups retain
their existing settings. Check the shadows again after saving and reopening.

Run `python -B plan_details.py` to refit this layer against the installed
street plan. It reads the saved groups, through routes, Aliados landing,
Morro paths, stadium courts and sales reservations. It keeps existing
thresholds, crossings, stairs, squares and bridge approaches clear. Every
candidate includes an 8.5 m pedestrian path. The district test checks the
combined footprints, public routes, doors, arrival points and sites.

With the earlier scenery in place, call `install_links.place_street_details()`.
It replaces only the `PortoStreetDetails` batches. It checks the ground, sweeps
the path and tests a box around each prop before accepting a complete group.
It also reads world positions for the existing furniture and Pipas V2
planting, including meshes without collision. A group is omitted as
`existing` if any prop would be within 3 m of one of these positions in plan.
The check ignores the detail layer itself and runs again after loading.
Reopen the saved map and compare `install_links.verify_street_details(world)`
with the placement report excluding `omitted`. Use `install_links.verify(world)`
to check that the original groups and their paths remain usable.

## Installed street layer, 31 December 2026

The reopened PortoGaia level (44ceb3fda82d) retained all 1,695 actors from
31a60dc6c2e1. It added 47 street batches, 12 laundry batches and 16 usable
dumpsters. Count 836 visible street pieces, 96 clotheslines and 16 hiding
places. Exclude the 196 hidden seat contacts from the visible total.

The editor accepted 441 groups on 55 sections. Eight candidates were too
close to existing scenery. A planter wall blocked the walk on the remaining
section of Avenida de Dom Afonso Henriques. Preserve that rejection when
refitting against the same geometry.

The 20 centre and 15 river checkpoints passed. The baseline and final
32-house audits both flagged box 1 at site 4 and box 2 at site 25.
Across three views at 1600 × 900 with 720 frames per version, median frame
time changed from 5.762 to 5.780 ms and p95 from 6.805 to 7.067 ms.
Repeat the measurements after changing the level or the runtime module.

## Rebuild the underlying street plan

The existing map refers to the original 996 groups by index. The current
district exclusions yield 998 groups in a fresh bake. The legacy
`check_links.py` comparison against the saved groups therefore fails. Keep
the saved plan for additive work. A base rebuild needs a coordinated refit
of the indexed paths, the saved paving and all layers that reserve them.

Use desktop Python with NumPy and Shapely 2.2. Run from this directory.

    python -B plan_links.py
    python -B through_routes.py
    python -B fronts.py
    python -B check_links.py
    python -B fronts.py --check

The three compressed plans are editor inputs. No geometry packages are needed
in the game. Regenerate in this order after changes to terrain, streets,
frontages, laundry or site exclusions. A change to the path triangles also
requires rebuilding the corresponding saved mesh in the editor.

* `groups.json.gz` places stone returns, planted beds and street furniture.
  Each group has a reserved local route. Plinth returns leave a side opening
  for circulation. The bench uses both contact volumes from its original
  [description](../../../Environments/Street/Bench/final/prop.json).
* `paths.json.gz` connects distinct named streets through the side openings.
  A visibility graph links corners to the footways. The search tracks turns
  and rejects grades above 28 percent. The two material regions of each path
  follow the source terrain triangles at a 13 mm offset. Original ground
  collision remains in place. The routing logic uses the graph search ideas
  in [Red Blob Games](https://www.redblobgames.com/pathfinding/a-star/introduction.html).
* `fronts.json.gz` fits windows, grilles and folded metal downpipes to exposed
  side walls. Every bay respects existing V3 opening bounds, terrain height,
  street props, paths and thresholds. Laundry lots and playable sites are
  excluded. Windows are opaque. These details have a 160 m draw limit and
  add no collision, shadows, doors or interiors.

## Editor

Run after site replacements on the loaded map. The coordinator owns the
level save. `install_links.place_furniture()` and `verify_furniture(world)`
exercise the street pieces alone. `install_links.place()` also builds missing
walk meshes under `/Game/Pryors/Art/PortoGaia/StreetLinks` and places them.
Both placement calls accept extra excluded lot indices and XY polygons.
The installer checks the floor, sweep clearance and existing obstacles before
accepting a group. Ground paths have their own sweep checks.

Use `fronts.place(ue)` for the elevation pass. It requires the surviving
solid shell and the V3 granite base at the source coordinates. Each pass
owns only its own tags, `PortoStreetLinks`, `PortoStreetPaths` or `PortoFronts`.
After reloading, run `install_links.verify(world)` and `fronts.verify(world)`.
Read the accepted counts from their reports. Offline counts describe candidates.
Measure frame times in the combined game build.

## Reused assets

The project owns the [V3 facades](../River/Facades/README.md), the existing
[street furniture](../../../Environments/Street/), the Corujeira bench and
Cathedral lamp in [Porto 35](../../../Environments/Street/Porto35/README.md),
and [Pipas V2](../../../Environments/Pipas/TreesV2/README.md) planting.
The street lights add no dynamic lights. The project soil material fills beds.
Opaque frames and grilles retain the V3 palette. Walls use `M_PortoGranite`.

The bridge materials reuse the [Dock 07 library](../../../Shared/Materials/README.md).
The paving base is [Poly Haven cobblestone floor 04](https://polyhaven.com/a/cobblestone_floor_04)
under CC0 at 2 m. The 0.8 m granite and 1 m painted iron use the project's
procedural and VTD sources. This pass introduces no texture sets.
