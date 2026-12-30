# Porto 23 · Grand stadium

**Ready for the coordinator's Unreal import. Offline validation only.** The replacement targets `Assets/Maps/PortoGaia/Stadium/Grand`. The specialist changed only this source family. The coordinator owns the Unreal asset, map placement, StreetLinks, Apron, materials, lights, mission logic, loot and the tests in the combined level. No map save, commit or engine launch here.

## Fit and access

Use one actor at unit scale. Apply the same actor transform once to the mesh and both data files. Local dimensions are in metres, with Z up and the pivot at plaza centre. The joint with Apron is the 128-chord ellipse (33 cos t, 39 sin t) at Z 0 in all three LODs, with a skirt down to −5. The curtain wall has radii 26 and 30. The highest tube is 26.96 m above the plaza. Keep the centre, rotation and exclusions in [Districts](../../Districts/plan.py). The development layout checked here was (488, −541, 45.05) m with yaw −33°. StreetLinks reserves another 4.5 m of paving and 2.5 m of passing space.

| Raised number | Local centre on the glass line | Public access |
| --- | --- | --- |
| 01 | (−26, 0) | Open west entrance |
| 02 | (0, 30) | Open lateral exit |
| 03 | (26, 0) | Closed |
| 04 | (0, −30) | Closed |

The old west wall test must now pass through gate 01. Gates 01 and 02 have approximately 2.42 m of clear width, with a 2.79 m lintel clearance. The quarter gallery has a flat floor at Z 0, two lanes around seven load-bearing piers, low masonry returns and a sheltered mission threshold. Its ceiling is at 4.12 m, with suspended lamp trays above 3.5 m and 3.36 m above the mission threshold. The two fixed ticket windows stand on landings at 0.45 m with three 0.15 m rises. The stands, decks, screens, roof and playing surface are scenery with approximate collision. The middle bays now lead to a separate room beneath the deck. The end shutters stay closed.

- [interior.json](interior.json) holds six gate-to-gate polylines, the three alternative table centres and the protected mission point. The two original routes visit the accessible long faces of the tables. The fourth value on each table is local yaw in degrees, with the longer edge along local Y before rotation. All contact positions use the floor height. Spawn only one table. The objective sits at (−12.6289, 15.4574, 0).
- [lights.json](lights.json) holds 43 local XYZ positions in free space. There are two ticket lights, eighteen gallery lights, eight concession hall lights, six loading hall lights, one objective light and eight door and number lights. Fixtures are modelled without live emission. The coordinator supplies the engine lighting. The sixteen six-lens pitch racks are architectural details only.
- The gate numbers use the project's Barlow Condensed Bold outlines as solid relief on navy plates. They remain at LOD1. Blender and Unreal face the plates with opposite horizontal axes in a direct XYZ export, so the exporter reflects the numerals about each gate centre and corrects winding and normals. Inspect all four on import. No sponsor, badge or lettering.

## Under-stand hall and combat circulation

The gallery covers 429.87 m² gross. Three openings now lead to another 243.27 m² beneath the fixed deck. The new hall has an unobstructed central circle 8.30 m across. The shuttered concession counter shields the mission from the room and has a passage at each end. Staggered low returns with full-height ventilation shafts separate the side pockets from the cross aisles. Players can loop around either return. Both sides of the objective are screened, with an open route behind it.

A separate transfer hall measures 19.12 by 12.20 m and adds 233.32 m². Its two 3.64 m clear openings flank a central shutter. Opposing concrete piers and low impact walls split the space into a central crossing and a rear bypass. A group can retreat through either side while the front is contested. The three spaces total 906.46 m² measured to the walls, before subtracting structure and counters. No actor scaling is needed. The height of the playing surface, the exterior and all table and mission anchors remain fixed.

Route indices 0 and 1 retain the exact gallery checks and all three table visits. Their shared 5.08 m section beside B is optional in play. Routes 2 and 3 use the two side portals, crossing behind the kiosk or beside the rear shutters to bypass B. Route 4 crosses the rear of the mission position. Route 5 passes through both new service doors and behind the concession hall, avoiding the frontage, mission and main counter. The original mission and table transforms, the upper deck and exterior geometry were checked against the prior exchange. See `output/porto-grand-team29/teamhall/compare.log` and the measured plan there.

The box tests cover parallel player centres 1 m apart through all five interior openings, across both halls and in front of the objective. Their least centre clearance is 0.540 m. At height 1.60 m the objective is hidden from the open centre and both exterior doors, while the central crossing has 11.90 m of uninterrupted sight. The rear hall has a clear 15.50 m transverse view. Counter ledges block a 0.92 m ray but allow a 1.60 m ray. The shafts block both standing approaches tested at 1.60 m. These are geometric measurements. Test camera retraction, aiming and combat with two players in Unreal.

Reimport the mesh and refresh the light actors. Run the existing hall23-0 and hall23-1 routes and the new hall23-2, hall23-3, hall23-4 and hall23-5 checks on the combined level. No additional import slot or gameplay code is required.

## Architecture and surfaces

The [Risco project and photographs by Luis Ferreira Alves](https://www.risco.org/pt/projectos/estadio-do-dragao) informed the open ends, two lateral tiers with a dark suite strip, triangular arch webs above the touchlines and four tapered supports. [Martifer](https://www.martifer.pt/pt/projects/estadio-dragao) documents the steelwork and polycarbonate panels. The scaled design uses a pale opaque canopy with raised seams, trussed fascia, radial ribs and ties. No outside mesh, photograph or texture was incorporated. No new texture set, purchase or generation service.

The central opening follows the 38 × 24.61 m scale field, with rounded corners on the lower bowl and end views over the lower rows. The touchlines, penalty and goal areas, centre circle, arcs, corners and goal frames are geometry. A 108 mm marking width keeps the lines readable overhead. The eight import slots are unchanged. Town concrete repeats at 3 m, [Dock 07](../../../../Shared/Materials/README.md) stone at 0.8 m, steel, lamp and navy at 1 m, ivory at 1.5 m and glass at 1.6 m. The final slot still binds MI_Pipas_Grass. Continuous four-metre UVs feed the coordinator's [pitch material](../../LandmarkFinishes/Pitch.ush). Blender uses the project's GroundTurf colour and normal at 2.3 m with a subdued chequered mowing pattern. Exact in-game colour, mowing and wear depend on the component overrides. The geometry uses no added material slots.

For [Identity](../../../../../Docs/Identity/README.md), compare the stone, framed glazing, restrained colours and daylight to [Porto Streets 06](../../../../../Docs/Identity/Reference/PortoStreets06.jpg) and [V3 Street](../../River/Facades/Street.png). These are finish references only. The root inventory and `output/porto-renew-29/baseline/stadium.png` taken at 20:50 on 29 December 2026 show the earlier SM_Stadium actor at (470, −532, 45.04). The root map SHA-256 sampled during intake was `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`. Use the live district plan for the new fit.

The current Porto 23 entry in Identity specifically retains the broader footprint, paired white arches, two seating levels, clear gate numbers, lit entrances and playable concourse. The offline inspection covers these features in Blender. The central team's light actors are still required in the map.

## Reproduction and checks

Run these commands from this directory. The first regenerates the source, exchange and both data files. The second reads the generated data without Blender or Unreal.

```powershell
blender -b --factory-startup -t 1 --python-exit-code 1 -P build.py
python -B verify.py
```

- Blender 4.5.15 LTS reopened the packed [Grand.blend](Grand.blend) with three metric meshes, 23 packed images and eight material slots. LOD0, LOD1 and LOD2 have 114,159, 31,255 and 11,812 triangles. [Grand.json.gz](Grand.json.gz) carries centimetre triangle corners, normals, UVs and 903 simple boxes with optional yaw. File sizes are 25,638,549 bytes for the packed source and 4,713,793 bytes for the exchange.
- NumPy checked finite coordinates, winding, normals, UV area, the full skirt interface, the glazed envelope, the unobstructed field opening and material order on every level. Both 4,096-point loops have uninterrupted support. Minimum distances from the centreline to a blocker were 1.6792 m on (31.6, 37.6) and 1.2481 m on (27.55, 31.55). The four axial approaches to X ±27 and Y ±31 clear at least 0.9046 m.
- The exported exchange SHA-256 is `6ba0ba1a8e10a6cae43bd67d3f9574db42c811c7bff23eea9f5c695e020beff8`. The two nearest levels have outward-facing digits at least 1.40 m high on all four plates. The table check includes the installer's 1.20 m obstruction height and a standing probe 1.08 m from the centre.
- The offline sweep encloses the 42 cm radius and 96 cm half-height player capsule in a 2.30 m high cylinder, samples every 5 cm or less and allows half a sample of extra horizontal clearance. With all three 0.92 × 1.48 m table envelopes included simultaneously, the first path clears 0.6797 m and the other five clear 0.5981 m from their centrelines. The objective approach clears 0.9138 m. Both stair profiles passed at 0, 0.15, 0.30 and 0.45 m. The lamp points clear the collision boxes by at least 0.275 m.
- Local check files and the original control are retained under `output/porto-grand-team29/` for the coordinator. The diagnostic lighting there is for inspection only. The final aerial view confirmed the field markings after increasing their width. Gate 01 and gate 04 were checked at LOD0, with gate 02 and gate 03 at LOD1. The language check passed with 2,753 texts and zero problems.

Call `import_grand.build()` in the queued installer to update `/Game/Pryors/Art/PortoGaia/Stadium/SM_StadiumGrand`. The importer checks three LODs, triangle counts, bounds and box count. In Unreal Development, verify the reopened mesh and its slot overrides, number orientation and daylight visibility, the separate promenade seam, gate sweeps, shoulder camera, stair movement, actual loot and light placement, network behaviour and frame cost. These checks and final visual approval remain with the coordinator.
