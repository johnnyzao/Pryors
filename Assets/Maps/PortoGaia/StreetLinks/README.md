# Porto street passages

The source plans use metres in east, south, height order. The editor accepts
centimetres. Keep the River lot indices stable. Special sites, playable
entrances, the two landmark reservations and the districts in
[`plan.py`](../Districts/plan.py) take precedence over scenery.

## Rebuild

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
