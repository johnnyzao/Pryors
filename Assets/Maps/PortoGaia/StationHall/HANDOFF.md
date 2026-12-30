# São Bento · extended station hall

The extended hall is the current editor source in `Assets/Maps/PortoGaia/StationHall`. The coordinator confirmed the first, shorter hall in Unreal. Its 12 original source files are preserved under `output/porto-stationhall-team29/first-trial/StationHall/` with SHA-256 values one directory above. The new hall passed offline checks. The larger package, map placement, stock, lights, multiplayer checks and level save belong to the next central Unreal trial.

## Fit for the director

**Reserve 56 × 45 m at X = [−28, 28], Y = [−34, 11] in fitted station metres.** Keep exactly the current actor, pivot, yaw, scale and front. Site 5 on lot 476 still has (1.59, 1.30, 1.29), local site adjustment (+11, −0.6) m, world origin (−162.1754, −612.7034, 45) m, yaw −9.852554°. The fitted envelope is 55.2684 × 44.213 × 20.3562 m. The existing volume grew 20.566 m towards the rear. Only the reservation centre moves 11.5 m backwards. Keep the west passage to the larger bookshop and the old lot 477 exclusion. Do not recenter the actor on the new bounds.

The current `Districts/plan.py` already reserves this footprint for site 5 with `w = 56 / sx`, `h = 45 / sy` and `dy -= 11.5`. Do not repeat the adjustment or change `SITES[5]`. The nearest other active outline is 5.32 m from the new eaves at the bookshop. The closest asphalt triangle is 9.72 m away.

The three front thresholds and the two earlier exits align with the existing `station_walk.py` and `access.py`. The two additional openings are centred at local (±17, −17.09), or fitted (±27.03, −22.217). The outer threshold edges reach fitted X = ±27.4434. No stairs, tram or extra actor is needed. The two current cobbled lanes support both new exits at Z = 45 m. Their continuation from (−29.48, −1.651) and (32.35, −1.651) to Y = −22.217, then across to the respective portals, passed the ground and wall checks. If extending the paving bands, start where they currently end at −11.9 m. Keep 3 m outside each threshold clear and confirm the adjacent team's bookshop door and fixtures. Retain the current west and east lane centres. In the next district pass, extend both lanes from Y = −11.90 to −20.717 m. Join each to its threshold across Y = [−23.717, −20.717] m. Repeat the two routes from Y = −11 along each lane to Y = −22.217, then horizontally to X = ±26.076 m on the hall floor. These are fitted coordinates for `station_walk.py`. All six `access.WALKS[5]` tests stay unchanged.

## Integration

Use the entire current StationHall set together. The installer intentionally retains `SM_SaoBentoHall` and the existing station-only UE destination. The asset name is also used by the shorter trial. Reimport the mesh in the central trial via `detail_station.build(ue)` even when the asset exists. The new package must have 383 simple boxes and 68,976 LOD0 triangles. Run `Districts/placement.py` exactly once on an unfitted map and preserve the fitted transform on an existing trial. Then call `detail_station.place(ue)` followed by the shared material, trim and district passes. Compare `detail_station.verify(world)` against the placement report before saving and after reopening. Keep the existing LandmarkFinishes alias and four-drain trim. Reload the installer module and both JSON inputs to avoid retaining old data. The installer never saves the level.

- [interior.json](interior.json) has 10 traversals, three **alternative** table positions and the mission inside the two-faced clock booth. Its numbers are unscaled actor-local metres. Mission [0, −9.56, 0.04]. The three floor anchors are [−15.58, 3.55, 0.04], [0, −23.54, 0.04, 90°] and [15.58, −12.02, 0.04]. Read through the central transform once. Table candidates remain 0.92 × 1.48 m in world space. Keep the 1.08 m approach on the side closest to the interior. Run `Districts/interiors.py` again, including all three stock target checks, after replacing the mesh.
- [lights.json](lights.json) supplies 20 local light origins below the new fixtures. Regenerate the district lights after placement. Each origin has 18.06 cm of vertical space before the diffuser. Native light falloff, shadow cost and culling remain to be tested. The Blender comparison uses temporary daylight and point lights at these mounts.
- The hall keeps the earlier station's 15 material slots, 42 packed images and original production sources. The original upper street faces and clock details, hardware, tile scale, door height and counter height remain fixed. Seven new full-size window bays per side, six arches per wing, four tiled division screens, rear service windows, side galleries and the expanded coffered ceiling create new spaces. No new texture source, purchases, labels or loose props. The new mesh has 68,976 / 50,852 / 18,864 triangles and 383 matching simple boxes.

## Offline evidence

| Metric | First hall | Extended |
| --- | ---: | ---: |
| Walkable deck before obstacles | 1,144.35 m² | 2,258.81 m² |
| Clear of standing obstacles | 970.47 m² | 1,996.32 m² |
| Connected area for a 42 cm radius player centre | 834.80 m² | 1,761.46 m² |
| Public entries | 5 | 7 |
| Tested interior routes | 5 | 10 |
| Minimum height above routes | 3.498 m | 3.498 m |

The comparison includes all three table footprints simultaneously. Two players fit abreast on four independent 34.021 m interior runs and at all seven doorways. Eight continuous parallel traces and fourteen threshold traces give at least 26 cm between players and 50 cm additional margin against visible geometry across the three LODs. This is a geometric test. It does not simulate networking or two live players.

The 77 movement segments and six additional district approaches passed with radius 42 cm and half-height 96 cm. Their combined length is 672.516 m with repeated paths included. The smallest spare radius was 29.55 cm on simple collision and 23.6 cm against the visible triangles. All 6,748 terrain checks and 511 side lane readings returned 45 m. The three table margins beyond the route capsule are 36, 31.6 and 36 cm. The new collision review caught a forward wing corner that stretched up towards the lantern. The corrected export passed the full test suite. An earlier wing route crossed a candidate table. It now turns inwards before reaching the table.

The 24 open fighting positions and all three pickup stances cleared 360 horizontal headings per shoulder with both nominal lens offsets and the 14 cm camera probe. At the objective all 360 aimed headings and 270 normal headings per side clear. Expect shortening when the screen is behind the camera. Retreating 1.105 m restores the whole turn. From behind the booth, left and right branches lead to different doors. The open rear floor permits an unobstructed turning radius of 6.50 m for the capsule centre.

The original 57.72 m direct line through the original side openings is interrupted. At each of 1.20, 1.43, 1.60 and 1.64 m above the floor, zero of 8,281 test rays per opposing door pair crossed the hall unobstructed and zero of 182 at each pair reached the mission point. The three front route starts also have blocked 1.60 m lines. This leaves oblique fire, long lines along the nave, and attacks through the open back of the clock booth possible. The glass and the actual weapon and shoulder collision rules require live checks.

Reopened the packed source and all three FBX files. Verified bounds, UVs, slots, 5,683 retained street-facing upper faces, correct lintels, lantern clearance and clear entry rays. The editor stand-in returned equal reports across two placements, surface overrides and a simulated reload with four cover probes and four floor contacts. Language and foreign-name checks passed. The coordinator still needs to test the full combined level, both shoulders, projectile traces, the actual spawned table, objective use, the adjacent entrances, illumination and client performance before integration.

## Reproduction and images

From the project root, run these steps sequentially. The first command regenerates the source mesh. Start with the second command when verifying the current candidate.

    blender -b --factory-startup --threads 1 --python-exit-code 1 -P Assets/Maps/PortoGaia/StationHall/build.py
    blender -b --factory-startup --threads 1 --python-exit-code 1 -P Assets/Maps/PortoGaia/StationHall/reopen.py
    python -B Assets/Maps/PortoGaia/StationHall/combat.py
    python -B Assets/Maps/PortoGaia/StationHall/squads.py

Offline JSON reports are written under `output/porto-stationhall-team29/expanded/`. The verified first-trial backup is separate. Promotion checks and the SHA-256 comparison of the 13 copied production and test files are under `output/porto-stationhall-team29/promoted/`. The original comparison renders remain under `output/porto-renew-29/team-11/`. The two front views use the same camera at a 1.65 m eye height, 94° field of view and the same lighting setup. The Blender views omit the district and gameplay actors.

## Source and material record

The original closed [station](../../../Environments/SaoBento/HANDOFF.md) remains intact. The [Visit Porto station interior](https://visitporto.travel/storage/01HRF8VBHJBP0J340NRZE991Y0.pdf#page=7) informed the tall fanlights, framed tiles and moulded ceiling. The [station heritage record](https://www.ippatrimonio.pt/pt-pt/estacoes/estacao-de-porto-sao-bento) informed the continuous ceramic treatment. The design uses the existing game's geometric ceramics without photo pixels or reproductions of historical paintings. The project owns the geometry. The PRYORS references are [V3 Street](../River/Facades/Street.png), [V3 Cellar](../River/Facades/Cellar.png) and [street study 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg). Keep subdued stone, material relief and the original human proportions.

* The six original materials come from [SaoBento](../../../Environments/SaoBento/materials.json), with the [shared Dock 07 library](../../../Shared/Materials/README.md), project VTD 0.1.0 surfaces and CC0 Poly Haven plaster. The central overrides supply the exterior stone and glass treatment.
* [Pharmacy PBR](../../../Environments/Pharmacy/surfaces/README.md) provides 15 cm ornamental tiles with the doubled ornament on upper fields, 40 cm floor tiles, 80 cm granite, varnished wood with 1.2 × 0.6 m grain, scuffed boards, plaster and clear glazing. The cobalt detail uses only the floral border of the existing [Porto14 ceramic](../../../Environments/Porto14/HANDOFF.md) at a 9.6 m horizontal repeat. The opal diffusers reuse the [market](../../../Environments/CornerMarket/Architecture/README.md) material. All existing maps and engine conversions are retained. No new texture set, third-party model, Tripo or purchase.
* [hall.json](hall.json) records the importer material paths, simple collision boxes, source digest, LOD counts and bounds. It uses local metres before the fitted transform.
