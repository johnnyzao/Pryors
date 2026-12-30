# PortoQuayDetail · Gaia cellars and Douro walls

Approved for integration on 29 December 2026. The Porto coordinator owns the editor trial, shared map, native acceptance and publication. This folder contains no saved level. The work introduces no gameplay objects, lights, signs, interactions or new text.

## Player review

On 29 December 2026 the player approved all three Gaia cellar exteriors and both Douro quay walls and explicitly authorised integration in the game. BLACKFIN, lot 39, was approved in the [street view](../../../../output/porto-renew-29/team-04/01.png) and [gate detail](../../../../output/porto-renew-29/team-04/02.png). WREN, lot 458, ASHFORD, lot 459, and the Gaia and Ribeira walls were approved together in the four views below. The shared Identity owner should record the complete decision in World with the integration commit.

The follow-up Blender views show [WREN](../../../../output/porto-quaydetail-team29/Wren.png) and [ASHFORD](../../../../output/porto-quaydetail-team29/Ashford.png) from 1.68 m above the surveyed street, with the original Porto08 shells and the full detail meshes. The [Gaia](../../../../output/porto-quaydetail-team29/Gaia.png) and [Ribeira](../../../../output/porto-quaydetail-team29/Ribeira.png) views use the original bank slopes and a static approximation of the water, masonry joints and damp stone in Cycles. They isolate the architecture for review and omit unrelated actors. The live water, light and wet material response still require editor inspection.

## Integration

[Tools/porto_landmarks.py](../../../../Tools/porto_landmarks.py) already lists this module. Import [detail_quay.py](detail_quay.py) under its own name. Use the same order as the other site installers.

1. In the rendering editor, call `build(ue)`. This creates or refreshes only nine static meshes under `/Game/Pryors/Art/PortoGaia/QuayDetail/SM_Quay_*`. It binds four existing materials. No texture or material imports. The geometry archive is local and needs no external Python packages at editor time.
2. On the loaded PortoGaia world, after Porto08 and district placement, call `place(ue)`. Each closed cellar follows the full current host transform, including nonuniform scale. Each wall reach uses its own pivot relative to RiverGround0. Repeating placement reuses the nine actors tagged `PortoQuayDetail`. The two collision controls are disabled on these details, shadows are off, and the original hosts retain their collision. No host is changed.
3. Compare the returned dictionary to `verify(world)` now and after the central save and reload. Verification checks the expected source assets, tags, unique identities, host transforms, materials, distances, disabled collision, shadows and every LOD count. It rejects missing or duplicate hosts and details. The expected report has nine actors. The module never loads or saves a map.

The three cellar names refer to lots 39, 458 and 459, already dedicated to Porto08. All three are solid scenery shells with no accessible interiors. The existing signs, slopes, entrances, bars, pulls and downpipes were left in place. The front additions include keyed arches, jamb feet, hinge pivots, lock plates and timber kick boards on eight closed gates. Eleven rain heads follow the actual pipe centres. Timber verges, valley shoes, folded flashings and supported side gutters follow the original roof pitches. The closing shoe covers the crossover at the valleys after shortening both verge boards in the second pass.

Each bank has three measured reaches covering 196 m along X. Intervals in metres are **−280 to −196**, **−152 to −96** and **−96 to −40**. They leave the two active delivery points at X −174.1176 inside a 44 m opening. All new faces are below the 4 m walking plane. The stone courses and raised coping follow the existing sloped terrain triangles. The small grilles are blind drainage details. Fourteen outlets and eighteen iron-bound rubbing timbers fit locally planar parts of the walls. Gaia West carries only stonework and outlets to protect the Porto06 water lanes. No piers, boats, bridges, markets, shops, ground assets or routes were altered.

## Sources and finish

- [QuayDetail.blend](QuayDetail.blend) contains 27 editable objects with nine packed source images. LOD0 is visible by default. [bake_quay.py](bake_quay.py) generates the three authored levels and reopens the file to check the exported stream. The source operates in metres with north towards negative game Y. Blender mirrors Y. [geometry.json.gz](geometry.json.gz) holds clockwise Unreal triangles in centimetres, with normals and metric UV0. [quay.json](quay.json) records the source hashes, host survey, per-reach fittings, material slots and counts.
- This is original project geometry. No purchases, Tripo operations, copied photographs or third-party models. The [existing Porto08 sources](../Cellars/HANDOFF.md) and [river layout](../River/README.md) control the fit. The [Douro riverfront](https://www.myguideporto.com/pt/things-to-do/porto-e-gaia-excursao-a-pe-pelas-duas-margens-do-douro) and [Cais da Estiva](https://commons.wikimedia.org/wiki/Category:Cais_da_Estiva) informed the relationship between the stone wall and the water. The placement measurements come exclusively from the project.
- Follow [Identity, World and 3D objects](../../../../Docs/Identity/README.md) and Porto V3 [Cellar](../River/Facades/Cellar.png) and [Street](../River/Facades/Street.png). Retain clay roofs, stone bases, barred vents, sober iron and working timber. No lighting changes. The current native [baseline](../../../../output/porto-renew-29/baseline/) documents the streets elsewhere in the root. None of its seven poses shows the targeted quay directly.
- The [Dock 07 library](../../../Shared/Materials/README.md) supplies project-owned VTD granite at 0.8 m and painted iron at 1 m. M_PortoGranite varies masonry courses. M_Bridge_Granite varies runoff, splash colour and roughness at the foot of the wall. M_Bridge_Iron supplies matte painted metal. MI_Pharmacy_wood reuses the [directional project wood](../../../Environments/Pharmacy/surfaces/README.md) at 1.2 × 0.6 m with grain along the timber. Colour is sRGB, normal and ORM linear, with OpenGL normals in Blender and the existing DirectX setup in Unreal. Blender checks the contacts with shared tiles. World-space weathering and daylight response require native inspection. No new texture memory is requested by this import.

## Reproduction and evidence

Run from the root with Blender 4.5.15 and desktop Python with NumPy. Keep the 20:35 root survey at `output/porto-renew-29/inventory.json` for this revision. After any terrain rebuild or change of host geometry, repeat the survey and contact checks before using the bake.

```powershell
blender --background --factory-startup --threads 3 --python-exit-code 1 --python Assets/Maps/PortoGaia/QuayDetail/bake_quay.py
python -B Assets/Maps/PortoGaia/QuayDetail/check_quay.py
```

[Offline checks](../../../../output/porto-quaydetail-team29/checks.json) used the root map with SHA-256 `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`, the inventory, current Districts plan, StreetLinks groups, routes and fronts, terrain and street mesh buffers, and Porto08 lot data. The delivery lane and counter positions were cross-checked against the runtime quay transforms. The three hosts are excluded from common frontage work.

| Measurement | Offline result |
|---|---|
| Triangles at LOD0 / LOD1 / LOD2 | 14,822 / 6,950 / 4,502 |
| Mesh sections at LOD0 | 32 across nine meshes |
| Detail draw limits | 135 m at the buildings and 345 m on the walls |
| Minimum distance inside the surveyed lot polygons | 3.38 cm |
| Minimum margin to the 42 cm radius Porto08 frontage sweep at 1.45 m | 59.4 cm |
| Existing gate bottoms below the local paving | 17.75 to 25.24 cm across eight gates |
| Minimum separation of the new triangle boxes from the five boat bounds | 56.43 cm |
| Maximum reach from the surveyed quay edge including the existing bank slope | 2.503 m |
| Matching vertices at each middle/east joint across all levels | Eight per bank |

All 27 levels passed checks for finite values, UV area, clockwise faces, normals, duplicate triangles, projected area or lot containment, and clearance. [Adapter dry run](../../../../output/porto-quaydetail-team29/adapter-check.log) used a recording test double for two builds, two placements, reordered actors, host movement and scale, collision and duplicate failures. This does not exercise the engine. Local fit evidence includes [original gate](../../../../output/porto-quaydetail-team29/base_gate.png), [gate details](../../../../output/porto-quaydetail-team29/gate.png), [corrected valley](../../../../output/porto-quaydetail-team29/valley.png), [outlet](../../../../output/porto-quaydetail-team29/outlet.png) and [timber contacts](../../../../output/porto-quaydetail-team29/posts_face.png).

## Native trial and remaining checks

The [perimeter combat review](../../../../output/porto-renew-29/team-04/combat.md) covers both flanks of all three closed exteriors and both quay approaches. The tightest tested flank leaves 1.20 m beyond a 42 cm player radius. Check the 63 m BLACKFIN frontage, the 71 m line beside Largo Miguel Bombarda and the 107 m open quay reaches with a moving second player and both camera shoulders. Hard cover comes from the building corners. The additions carry no collision. Keep the two exits at each counter clear.

The [first central Unreal trial](../../../../output/porto-landmarks-trial-60d43cy1/editor.log) imported all nine packages and verified all nine actors before saving `/Game/Developers/PortoLandmarks/PortoGaia`. The [evidence snapshot](../../../../output/porto-quaydetail-team29/native-trial.json) records the package hashes, the single serialized reference and actor label for each piece, the Development visits to this exact trial and six suggested camera poses in centimetres and degrees. The runs loaded the meshes without a warning specific to this set. They do not establish close-up appearance or traversal. The first combined run stopped on access checks at Bookshop and CasaDaMusica after reload, before a second quay verification. The main level still held the original survey hash at this checkpoint.

The [first Development audit](../../../../output/porto-visit-trial-e7rq534h/audit/game.log) ran on the same saved trial. Both banks passed the lane, exchange and depot checks, six passes in total. The overall audit reported two unreachable containers at unrelated house sites 4 and 25.

The [second central run](../../../../output/porto-landmarks-trial-dgoci09p/editor.log) rebuilt the nine packages at 21:56. All 27 triangle counts still matched the approved source and each package referenced its requested materials. Placement stopped at Boavista before the quay step. Its relief package had been saved at 21:55:48, then the source changed at 21:56:57. The imported counts were 27,598 / 11,196 / 1,634 and the new relief source contained 31,634 / 12,388 / 1,914 at review time. Repeat the central trial with stable inputs before promotion. No quay geometry changed. The previous trial package hashes describe that earlier import.

The current central installer uses `/Game/Developers/PortoDistricts/PortoGaia` for the next trial. Its `apply` step requires a complete, verified trial and matching map digests. To compare a completed central report with the approved triangle counts, actor count and saved map, run `python -B output/porto-quaydetail-team29/read_trial.py <path-to-report.json>` from the root. This is a read-only check.

Central should run the existing `porto08.verify(world)` and `porto06.verify(world)` on the trial and inspect the gate at (−208.37, 219.74), both eastern lodges, the Gaia wall from the river at X −123 and the north wall opposite. Check near and far, in both travel directions, including the seam at X −96, the wet line, both shoulders and the original swimming and selling lanes. Inspect the material log for fallback and compilation warnings. Confirm the reopened report, sightlines, LOD transitions, frame costs and two-client traversal in Development before delivery.
