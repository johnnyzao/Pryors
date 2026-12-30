# Porto reference sessions

## Landmark districts, 29 December 2026

The city integration session owns the shared map, the map plate and the final
Development checks. Start from the 17:36 revision below. The root and the three
local copies had the same level digest during the source survey. Old studies
provide art references only. The live lot inventory, current runtime sites and
the new [district plan](../Assets/Maps/PortoGaia/Districts/plan.py) determine
placement. Never rebuild a parcel from an old screenshot.

The player requested stronger landmarks, connected streets, playable interiors,
loot, objectives and lighting. The first long stadium was rejected. The revised
footprint measures 66 by 78 metres, with numbered entrances requested. The
station, concert hall and stadium owners are responsible for additional
interior passages. The district installer combines those deliverables with
StreetLinks, frontage and plaza batches, the new entrance surfaces, the stadium
apron, architectural detailing, the existing markets and bookshop, and the
Paper II chart. Gameplay owns server stock and objectives. Street, architectural
and gameplay specialists produce separate sources. Only the integration
session writes PortoGaia and validates the level together.

The initial Development rehearsal ran in a separate map. Check the combined
report, the reference level fingerprint and the queue before treating any
district work as integrated. The main entry points are
[the editor pass](../Tools/porto_landmarks.py), [the queued installer](../Tests/porto_landmarks.py)
and [playable routes](../Tests/porto_district_visit.py).

### Second district pass

The original rehearsal does not show the current positions of the concert hall,
bookshop and Carmo. Use the actual plan and inventory when inspecting the new
build. The revised concert hall is on the Gaia bank for separation. The stadium
retains its numbered gates and has two more circulation spaces under the stands.
The bookshop now has two floors of routes. The covered market has an upper gallery.
The coastal terrain, court planting, lower rooflines and continuous hillside
facades are part of the second pass. Use the approved stone detail of lot 401
for comparison when inspecting the street and entrance in the game.

The inventory has 13 local finds and six keys or cards. Residential searches
supply access to reserved loot. Public passages and mission routes stay open.
Each stadium trophy occupies its own slot. A shared server roll supplies both
years or neither. Four sales windows and two cargo points cover the two banks.
The cargo points use special cargo from inventory pending a hand-carried system.
Confirm the server checks in a two-player Development visit.

The [survey and relief generator](../Assets/Maps/PortoGaia/Districts/Depth/README.md)
fit 471 street elevations and 81 court elevations on 369 scenery lots.
The extra sides retain original balconies, use the same material slots and
fit the same 54 visible instance groups. The approved stone, ironwork
and painted finish of lot 401 remain the visual references. The extra geometry
uses the original openings, leaves occupied shells alone and limits shadow
proxies to 60 metres. The surrounding plaster pass covers 481 shells and
962 roof slopes. These counts describe separate stages and overlap.

The [seven additional courts](../Assets/Maps/PortoGaia/Districts/bake_morro.py)
extend the previous 84 paths to 116 in this layer. The next 13 planted beds
add 13 circuits and 26 approaches. Two paths around the stone base of the
Arrábida pier give players a choice of flank, bringing the total to 156
routes. The gaps between
the earlier court and the new lanes now have a continuous landing. The terrain
survey measured 3.19 m clearance from planting to the nearest street pavement
and 4.03 m to a pre-existing route centreline. The number of lots with a
wall, street prop or planting within 15 m rose from 415 to 432 of 454. These
are plan measurements. Confirm sightlines and approach clearance on foot. The
steepest of the new garden approaches has a short section at a 25.4 percent
grade. These are interior street connections, separate from the coastal slope
adjustment.

### Main map, 30 December 2026 at 02:17 UTC

The current local `Content/Pryors/Maps/PortoGaia.umap` has SHA-256
`29f422361458dd88b7280c22186a4b44bc580ef8c48a26d7f8a88d75a271c31e`.
The Development editor checked a copy, reopened it, saved the main map and
reopened it again. The 31 checks, actor inventory, routes, access, finishes
and pier matched the copy. The main report and backup are in
`output/porto-landmarks-windows-apply-76j7badw`. The photo index is
`output/porto-renew-29/Native.md`. Match its fingerprint before using a view.

The only change from the 01:33 level is 91 lower V3 window instances on four
closed facades, 30 on lot 0, 14 on lot 7, 26 on lot 10 and 21 on lot 11.
The [source and bake](../Assets/Maps/PortoGaia/StreetLinks/fronts.py) preserve
all 371 previous lots. This layer now has 4,294 pieces on 375 lots in the
same 36 groups. The windows are visible only and have no collision. The
offline district plan passed checks for 895 V3 approaches, 64 landmark
routes and 23 stair runs.

Unreal Development captured 78 street-level views of this version and
confirmed 168 loot points across 41 sites. All six sales, three two-player
loot scenarios and five mission routes passed. The paired results are in
`output/porto-renew-29/main-pair-klcw1qg0/pair.json` and the mission report
is in `output/porto-missions-team29/native-hlxuvpfu/result.json`. The six
continuous walks cover the preceding level, before the window additions.

### Main map, 30 December 2026 at 01:33 UTC

The Development editor reopened the rehearsal in
`output/porto-landmarks-trial-p6ooo_jr`, saved the verified assembly as
`Content/Pryors/Maps/PortoGaia.umap` and reopened the main map. Its SHA-256 is
`90edf75d1035bac94e39862f6d038f29789ab7145170f513281aeaba7d3812c9`.
All 31 module checks, the actor inventory, routes, access, pier and finishes
matched the rehearsal. The previous map, previous Paper II chart and the
installation report are in `output/porto-landmarks-apply-eveh5_xi`.
Use the installation fingerprint when selecting photographs or play results.

The finish now follows the terrain at 313 sloping frontages, including the
boatyard and three laundry fronts. It removes the high stone band while
retaining sill height, door positions, roof anchors and the original solid wall.
The installer kept 33 of 34 courtyard proposals. It omitted PortoCourt24 to
preserve passage. Both Guindais details survived reload. Six interior sites
provide 22 stock markers. The four inventory buyers and two freight buyers
passed 48 access sweeps in the editor. These counts describe the saved level.
Network transactions and on-foot visits have separate tests.

The six continuous third-person walks passed all 174 checkpoints on this
revision. The concert hall, stadium service hall, bookshop, residential link,
Boavista crossing and Arrábida ascent account for 318.3 m of centreline.
See `output/porto-visit-main-y600xy8z/results.json`. This was a walk through
selected routes, not a simultaneous team battle. Instanced equipment and shop
glass still trigger existing material warnings. The older city audit also
reports two wardrobe approaches at sites 4 and 25. The evidence and limits
of those probes are in `output/porto-renew-29/audit/station-independent-city-audit.md`.

The main level passed four counter and two freight transactions in
`output/porto-sales-byb4epdv/game.log`, including rejected prices and separate
cash collection. Two peers completed the five civilian and police routes in
`output/porto-missions-team29/native-rzxcujhd/result.json`. The first trophy
test incorrectly required a 35 cm drop below every drawer anchor. Ordinary
drawers use 22 cm. The Development approach probe now distinguishes furniture
from display tables, still checks the floor normal and requires the actual
server interaction reach. The 2004-first pair and the ordinary credential
subsequently passed. The second player took the other trophy with the same
unlock when the guest had only one free trophy slot.

## Previous main map, 29 December 2026 at 17:36 UTC

All 35 sessions are installed locally. This supersedes earlier trial, queue, reservation and approval notes. The shared level was saved and reopened after each batch. Reports under output/porto-central are batch-ut_xciax/shared.json, batch-melhusxn/shared.json and batch-oms5b63o/shared.json. The latter two include the north exit updates. The final SHA-256 is 2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988.

The Arrabida road links replace the temporary barriers. Laundry spans 72 buildings. The revised mural is in the main map. The garden ground carries GaiaCableReady for one automatic cable route. The funicular passed the isolated round trip with one passenger. Keep the saved level and all dependencies together. A full procedural regeneration requires reapplying these installers and verifying the sites again. No combined map publication.

## Earlier verification at 16:45 UTC

The shared PortoGaia map was saved and reopened. Sessions 01–06, 08–10, 12–14, 17–19, 22–25 and 27–31 and 33–35 are present. 34 and 35 persisted. The first 19 placement has protected ends and 29 has the three original locations. See output/porto-central/batch-ut_xciax/shared.json. The report supersedes earlier queue and approval notes. The rehearsal map contains a rejected mural, so use the main map for player visits.

Next trial on PortoCombinedB covers 11, 15, 16, 20, 21, 32, road links for 19 and wider distribution for 29. 07 needs native cabin clearance and activation. 26 awaits revised artwork. Preserve shared writes for central coordination.

## Current production order, 29 December 2026

The player requests all 35 references in the playable city without intermediate artistic, preview or model approval. This supersedes earlier artistic approval holds below. Use sufficient verified photographs, respect specific choices and fit the work to the game. The player will review fine detail on location. Technical clearance, exclusive map writes and spending controls remain in force.

The central combined trial uses /Game/Pryors/Maps/PortoCombined/PortoGaia and logs under output/porto-central/. Central handles pending imports for 01, 04, 05, 07, 08, 11, 12, 16, 17, 18, 32 and 33. Do not duplicate those imports. Follow the existing queue for other imports. Release copies when no longer needed. Add 15 and 07 after 04 in the existing copy order.

07 may test the proposed upper station at (-124,326), floor 37.7 m, within 01 in isolation. Keep the western walking link clear. Fit all supports and both stations with 01 and verify the lower terminal against 19, 18 and all quays before enabling the single runtime implementation.

## Photographic references across all 35 sessions

On 29 December 2026 the player authorised proceeding with art direction when the working session has visually inspected enough reference images for the decision, even if the player cannot display them in chat. The player does not need to reopen or approve each photograph. A thumbnail can support details visible at that size. A source link, caption or failed download alone does not count as visual inspection.

Use the existing Astra 6.3 low authorisation and respect the player's latest choices in each session. Continue with the aspects supported by the images. If an important detail is missing, seek a targeted view and report only what remains uncertain. Preserve explicit holds, model approvals, spending controls and shared map reservations.

## Central reservations for Porto

- 07 uses the existing Source/Pryors/Visuals/PryorsCableCar.cpp as the single technical baseline. Its current owner 01a2c243-c9bc-7560-badc-e1a8aac2b4b2 retains C++ ownership. Keep GaiaCableTest isolated. No second route or runtime. The upper origin (-124,326) is inside 01 and is not approved for shared placement. Coordinate the full terminal, support, cabin sweep and paths with 01, using the protected western pedestrian connection without building on it. Check the lower end against Arrábida and the quay. Recheck all clearances before activation.
- 07 and 18 agree to exclude lot 81 from stations, supports and overflight. 18 reports 57.33 m horizontal clearance to the current straight axis. Recheck the full swept envelope after any change.

- 18 exclusively holds scenery lot 81 for Mercado Beira-Rio, 40 by 18 m, Z 8.5 m, low 4.6 m. Use layout polygon (-262.711,211.623), (-225.922,195.918), (-232.989,179.364), (-269.778,195.068). Preserve 77, 84, 39, streets and quay. 07 must route stations, supports and overhead cables outside this footprint. Final cable clearance awaits 07.
- 01 reports no paving intersections across six layers and 2.653 m minimum clearance in output/Porto01Survey/paving.txt. 16 reports 30.597 m separation from 15 in plan. Confirm on the final route in Unreal.

- 01 effective XYZ garden boundary in metres supersedes the maximum footprint for production. Use (-148,292,28.399), (-85,276,28.875), (-18,286,33.263), (-18,333,44.622), (-108,363,41.731), (-148,330,35.150). Bridge access (-18,330,44.420). Keep 473. Only 467–472 and 474 intersect. The 3 m southern setback leaves 4.820 m to General Torres. Evidence in output/Porto01Survey/final.txt.
- 07 and 18 shared constraints. Protect the pedestrian tie-in X -148, Y 317–321, Z 33.010–33.685 on the western garden edge. No structures within it. The lower terminal, cable and three support footprints remain open. Check the market polygon jointly with 07 before reserving. Preserve 06 moorings, 08 lots 39/458/459, 40, 295, roads and stairs.
- 04 holds scenery lot 453 on Avenida de Dom Afonso Henriques, centre (-21.637,-536.719), 33 by 20 m, Z 45 m. Face the short p3–p0 side south, outward (+0.0161,+0.9999). Access the gallery from the long east p0–p1 side. Fit the full assembly inside the lot. A 28 by 22 m model needs uniform scale at most 0.909 before margins. Preserve 452, 454, pavement and avenue. Isolated installation only until central clearance.
- Local test copy order is 21, 16, 11, 32, 33, 18, 04. Use the first available released copy in that order. Skip sessions that no longer need one. This is coordination only, not a Copies.py reservation. No handover while another holder is using the copy.
- 04 reports a 24.45 by 19.35 m mesh for lot 453. Isolated RunTest only, pending a reserved copy during Bulk or a queued post-batch test. No shared placement until explicit clearance from 04.
- 18 may test only in /Game/Pryors/Maps/Porto18/PortoGaia with dedicated market assets. Use a reserved copy during Bulk or the queued RunTest after the batch with the shared level read-only.
- 33 reports Blender geometry checks passed for 20 elements and three LODs on terrain with a 4 m corridor. Tools/porto33.py and Tests/porto33.py are ready for isolated Unreal testing only. No shared placement until clearance.

- 15 isolated test reserved at stations 15–45 m, west offsets 3.5–10 m. Platform axes 7.65 m, passing axes 8.5 and 5.05 m. Keep the entire moving envelope inside the strip and test simultaneous passing, longitudinal boarding, lot 20 and stair clearance. No shared placement.

- 26 reports 36 clear passages and unchanged ground in isolation. Queue Tools/porto_26_mural.py install() on the loaded map after V3 and final clearance. Never run its trial __main__ on the shared map. Combined verification follows central reload.

- 01 exclusive maximum garden polygon in XY metres for 01, 02 and 07 coordination: (-148,292), (-85,276), (-18,286), (-18,336), (-108,366), (-148,330). This supersedes the block survey below. Only 467, 468, 469, 470, 471, 472 and 474 are candidates for full shell replacement. Keep 473. Some shells extend beyond the polygon, so check the exposed ground independently. The tightest road margin is 1.97 m at General Torres before footway checks. Preserve the full pavement by pulling the garden edge inward wherever needed. 07 must agree on a western pedestrian tie-in with 01 before any encroachment. 02 stays on 295. Shared installation awaits native validation.
- 12 reserves scenery lot 288, Rua de Passos Manuel, 33 by 20 m, Z 45 m. Front p0–p1 from (95.866,-732.290) to (64.411,-722.311), outward (-0.3024,-0.9532), approach bay 0. Keep lot 289, street, pavement and north exit clear. Astra 6.3 low authorised under the group decision. Session owns the isolated model and installer, central owns V3 exclusions and shared saves.
- 20 retains its corridor. The low trial passed 2,046 floor samples and full pedestrian and vehicle crossings according to 20. Repeat after approach and arch corrections before clearance.
- 01 Jardim do Morro is part of central integration. Hold the block west of Ponte Luís I between Rua de Cândido dos Reis to the north, Rua de General Torres to the south, Escadas da Boa Passagem to the west and the bridge approach to the east. Survey scenery lots 467–474 only. The block is a study boundary, not permission to remove all eight shells. Keep the full streets, stairs and footways, Largo Miguel Bombarda, 08 lots 39/458/459 and 02 lot 295 intact. Reserve an unobstructed pedestrian connection for 07 on the western side, with the station footprint pending joint survey. Session 01 supplies the terrain polygon, affected lots, elevations and contact points. Central owns V3 exclusions, shared terrain and map saves. No shared edits before polygon and native validation.
- 15 revised Guindais survey only. The proposed lower corner at station 11.5 m and offset 11.4 m overlaps Rua da Reboleira by about 0.7 m. Test stations 15–45 m, offsets 3.5–10 m west of the first stair segment with axis 7.65 m. Shorten platform approaches to fit. Check lot 20, both pavements, landing and 16 before installation.
- 23 reports player approval for 48 by 26 m on 215/216. Hold for isolated clearance. Central excludes both shells from V3, calls Tools/porto23.py place() before V3 and verify(world) after reopening in the next eligible batch after 34.
- 33 uses a separate test level under Maps/Porto33 and assets under Art/PortoGaia/StreetFestival. During Bulk use a reserved copy for pre-batch tests. After the batch use queued RunTest with an isolated profile and read-only access to the shared level. No copy available at the last check.

- 08 may proceed with Astra 6.3 low on visually inspected references. Reserve only the existing polygons of scenery lots 39 (60 by 27 m, Z 17.831), 458 (25 by 27 m, Z 22.449) and 459 (25 by 18 m, Z 19.696). Keep lots 6 and 40, Miguel Bombarda square and all approaches clear. Preserve 01, 06, 07 and 18. Check slopes and visibility in isolation. Central owns V3 exclusions and shared saves.
- 07 may study a Gaia cable route in isolation. Exclude 08 footprints and 06 moorings. Confirm 01 garden and 18 market boundaries before locking the upper and lower terminals and three supports. No shared placement yet.
- 05 has a distinct test destination /Game/Pryors/Maps/Porto05/PortoGaia. While Bulk is active use a reserved copy for pre-batch tests. After the batch use queued RunTest with an isolated profile, shared PortoGaia read-only. Copy priority remains 21 then 16.

- 02 reserves only Gaia scenery lot 295 for a Serra do Pilar study, X 179.436–221.436, Y 303.3–330.3, 42 by 27 m, north frontage p0–p1. Base Z 32.928 m, low 27.102 m. Survey the slope. No work outside this polygon. The final 01 garden boundary remains unconfirmed. Verify against 01 before shared placement. Separate Tools/porto02.py, central replacement before V3.
- 11 awaits isolated validation. Tools/porto11.py place() before V3, verify(world) after reopening. Require /Game/Pryors/Environments/Porto11/SM_Porto11. No root placement yet. No fixed build time.

- 05 owns São Bento on scenery lot 476, 35 by 20 m, ground Z 45 m. Front p0–p1 on Rua dos Clérigos, midpoint (-171.20,-600.38), outward (+0.171,+0.985), original approach bay 4. Stay within the lot, preserve 475 and the pavement. No rail extension outside the footprint.
- 10 owns Mercado do Bolhão on scenery lot 229, 33 by 20 m, centre (167.823,-636.272), Z 45 m. Front p0–p1 faces Rua dos Clérigos, outward (-0.395,+0.919). Check original bay 5 approach and opposite p2–p3 bay 3 for rear clearance. Keep galleries and stalls inside, preserve both adjacent lots and footways.
- 14 owns Capela das Almas on scenery lot 357, centre (257.027,-668.821), 28 by 20 m, Z 45 m. Reserve corner p0 (244.334,-680.435). Long wall p0–p1 faces Rua de Santa Catarina (-0.978,+0.208). Short facade p0–p3 faces towards Rua de Passos Manuel (-0.208,-0.978). Preserve pavement, 358, 360 and 32. No Fernandes Tomás street in this layout.
- 05, 10 and 14 each own a separate installer (Tools/porto05.py, Tools/porto10.py, Tools/porto14.py) and isolated tests. Central owns map saves, exclusions, V3 and shared builders. Check approach and shell replacement in Unreal. Reserve copies through Copies.py, respecting 21 then 16. Use Bulk and the shared Development queue.

- 06 owns the Gaia nearshore strip from X -280 to -160 m. Interpolate the bank through (-280,135.11), (-240,129.67), (-200,125.67), (-160,123.30). Keep hulls and spars 3–19 m riverward (subtract from bank Y), parallel to the local shore, water Z -0.05 m. Only moorings may reach the quay edge. Preserve the navigation channel, swimming access, Avenida de Diogo Leite, bridge approaches, exits and Jardim do Morro. No terrain, river or road edits. Separate Porto06 installer after river and bridge placement. Validate draft, clearance, collision and repeated placement in isolation. Central owns the shared map save after clearance.
- 13 and 30 cleared after two independent native checks of all eight collision boxes and the steps. Only then exclude 237 from V3 regeneration, call Tools/porto13.py place() before V3, then porto_30_panel.install(trial=False). Reopen, run porto13.verify(world) and confirm a single panel and anchor.

- 16 holds the 26 by 4 m Guindais wall footprint for isolated native validation. From (99,-318) towards (209,-396), use stations 27–53 m and offsets 4.5–8.5 m along the normalized vector (-78,-110). Perimeter in order (118.422,-337.288), (116.108,-340.551), (137.317,-355.590), (139.631,-352.328). Preserve the stairs, lot 406 and Mouzinho. No demolition or road changes. Separate Tools/porto16.py installer after terrain. Check slopes, clearances and collision before shared integration.
- 15 must exclude the 16 footprint from funicular alignment, supports and stations. No final funicular route is reserved yet. Coordinate the combined clearance before either shared installation.
River/layout.json coordinates in metres, north towards negative Y. These are exclusive planning holds pending native clearance checks. Preserve Jardim do Morro. Do not edit the shared level concurrently.

- 09 reports isolated double installation, reload and collision checks passed in output/Porto09/editor.log. Final glazing imported and cleared for placement. Central excludes 422 from V3 regeneration, calls Tools/porto09.py place() before V3 and verify(world) after reopening. Keep the existing lot and pedestrian limits below.
- 11 owns scenery lot 475 on Rua dos Clérigos. Stay within its 34 by 20 m footprint, front p0–p1 facing (+0.171,+0.985), retain the approach at bay 3 and clear pavement. Preserve 237, 253 and 476. Session 11 owns the model and isolated installer, central owns shared lot exclusions and map writes. Check the existing solid shell and stair clearance before integration.
- 09 owns the City Hall study on scenery lot 422, centre (-26.15,-714.34), 34 by 20 m. Face p2–p3 towards the south, outward (-0.1998,+0.9798). Reserve the reduced Aliados pedestrian axis from (-22,-701) to (-16,-660), maximum 8 m wide, taper to fit. Keep lots 418–421, 423 and 424, street access, Passos Manuel and the north exit clear. Verify pedestrian links around adjacent blocks before locking placement. Independent Porto09 installer before V3, central shared edits after 35 and 34.
- 13 fits inside lot 237, centre (-314.197,-595.871), 31 by 20 m, ground datum Z 45 m. The 30 panel faces Rua dos Clérigos. Test the main entrance on the west end p3–p0, subject to accessible clearance. Use a separate Porto13 installer before V3, then fit 30.
- 16 follows 21 for the next available test copy within this group. If 21 finishes without a copy, 16 can take the first available one through Copies.py. Session 16 reports static clearance of 1.500 m to the stairs and 4.038 m to lot 406. Native validation pending.
- 21 has priority within this group for the next released copy. Reserve through Copies.py before use. While Bulk is active, use a reserved copy for pre-batch Unreal validation. After the batch, a queued root commandlet may use Tests/porto21.py with PortoGaia read-only and writes restricted to Porto21/PortoGaia and Environments/MariaPia. No concurrent access to another owner's copy.
- 19 passed isolated reload after repeated placement in output/porto19-native/stage2.log (690 heights, four lanes, two walks, lateral rails, quays and channel). Tools/porto_19_arrabida.py place() follows river geometry, verify(world) after reopening. Hold shared placement until safe approaches or end protection are demonstrated at both ends. The suggested junctions (-485,-402) and (-485,432) are survey points only. No inland road reservation across lots 52, 53, 267, 79 or 80. Preserve 34 on 79. Shared roads remain central.
- 19 owns Arrábida at X -480 ± 12 m between Y -171.42 and +171.42. Keep supports inside |Y| <= 159 m. Quay axes Y ±193.02 m. No competing 19 assignment recorded.
- 20 spans Y ±148.13 m, supports inside |Y| <= 136 m. Quay axes Y ±169.73 m. For 19 and 20 reserve only the matching X band to the quay axes for approach studies, not exclusive use of the road. Quays Z 4 m, water -0.05 m. Test elevated decks at Z 45 m in isolation. No abrupt connections to low streets. Final approach grades and links require joint validation. Preserve traffic, arches, river passage and exit triggers.
- 19, 20 and 22 own independent Porto19, Porto20 and Porto22 installers and assets. Central owns shared level, layout, road, facade and builder edits after 35 and 34. Install bridges after river geometry and 22 before V3. Validate 22 with 24. Bulk coordinator alone builds Development.
- 20 approach decision for PortoGaia_Infante20 only. Keep the 20 m wide Z 45 m study protected at both ends. No inland extension beyond the quay axes. Lots 188, 189, 165 and gameplay site 10 prevent a clear straight connection. For the connected test use level ends at Z 4 m matching the existing quay surfaces at Y ±148.13, then meet the two road axes at Y ±169.73 within X 388–412. Allow a smooth central rise only if arch, river clearance and traffic tests pass. Do not descend 41 m in 21.60 m. Preserve through traffic and check both junctions in Development. Final elevation remains open. Central calls Tools/porto_20_infante.py install() after river geometry only following validation and approval, without an installer save.
- Bridge import note for 19–21. Session 20 found StaticMeshEditorSubsystem unavailable under -run=pythonscript. For import_lod use a queued background editor with -ExecutePythonScript and verify the subsystem and resulting LOD count before continuing.
- 20 reports both trial FBXs ready. Low variant design values are Z 4 m at each end, Z 11 m at centre, 9.15 m central clearance and 7.3% maximum grade. These await native verification. Do not install either version until 20 confirms readiness and the selection is approved.
- 20 holds the Infante corridor at X 400 ± 12 m. 21 holds Maria Pia upstream at X 555 ± 9 m, Y -167 to +167 m, preliminary deck Z 45 m, water Z -0.05 m. Keep all supports riverward of the quays, inside |Y| <= 155 m. No connection to outer exits or new road routing. Verify bank clearance and sightlines in isolation. Central installs Porto21 after river geometry.
- 23 holds the northeast block east of Rua de Santo Ildefonso. Test a reduced stadium centred at (470, -532), long axis (+0.19,+0.982), maximum 48 by 26 m, pedestrian approach from the west. Only scenery shells 215 and 216 may be considered for replacement. Trim to avoid neighbouring lots, especially 214, 218 and 219. No street, beach path or adjoining lot edits. Validate the full polygon before replacement. Central installs Porto23 before V3 with scoped exclusions.
- 25 approved in native views and queued for the first central save after 34. After coast, use Tools/porto25.py install() with /Game/Pryors/Environments/Felgueiras/SM_Felgueiras. Reopen and call verify(world). Preserve 34, 35 and Jardim do Morro. The isolated double install and reload passed 69 floor samples, six capsule sweeps, barriers and closed door. Actual ramp starts at radius 784 m, pier ends at 864 m. See Assets/Maps/PortoGaia/Felgueiras/HANDOFF.md.
- 32 model approved. Central owns the next combined save after 34. Include 32 if cleared before that batch, otherwise queue a single exclusive save after the central release and fresh fingerprint. No root save now. Use a reserved copy during Bulk and a dedicated /Game/Pryors/Maps/Porto32/PortoGaia test map. Run through Tools/RunTest.py, verify repeated placement, reload, pedestrian clearance and collisions, then report readiness. Do not copy the temporary map over the shared level.
- 25 extension confirmed after shaped terrain measurements. Reserve radii 775–806 m at station 450 exclusively for the landing ramp, same 12 m total width. Keep sand, rocks, descent 470 and terrain unchanged. Check dry contact and walkable transitions in Unreal.
- 25 holds a 12 m wide coastal corridor near the Mouzinho da Silveira descent, station 450 radians scaled by 700, radial distance 806 to 866 m. Connect to dry ground beside the path, not across station 470. Keep both descents, beach, cove, existing rocks and exits. Survey the final shaped shore, water and playable boundary before fixing footing height and length. Central installs Porto25 after coast.
- 33 holds the eastern pedestrian strip of Praça da Ribeira beside Cais da Ribeira, centre (-39,-201), X -49 to -29, Y -214 to -188. Preserve the open quay, benches, bollards, lamps, bridge, stairs and 35 fountain. Keep 4 m clear through the stalls and suspend flags across the pedestrian aisle only. Verify trees and shade on site before fitting. Central installs Porto33 after squares and 35.
- 21, 23, 25 and 33 stage separate installers and isolated native validation. No shared save until 35 and 34 release in order. Central integrates by dependency, checks fingerprints, reopens and validates the combined map. Use Bulk and the shared Development queue.
- 24 holds the Passos Manuel and Belomonte junction at (-255, -724), 14 m outer radius including pedestrian perimeter. Retain both Passos Manuel arms and the south Belomonte approach, existing road names, shoreline and exits. Check continuous driveable ground, swept vehicle paths and pedestrian access in isolation before any shared road change. Keep the southwest sightline to 22 free.
- 22 reports successful isolated import, save, reload, pavement, stair, access and wall tests. Captures and performance pending. Queued for central integration. Ground Z 45 m and local pavement X 11 m. Both 22 and 24 must keep the north approach from (-264.3,-684.1) to (-266,-700) clear. Central owns the pending game.json lot 241 reservation and V3 exclusion, including rebuild checks. Require /Game/Pryors/Art/PortoGaia/CasaDaMusica/SM_CasaDaMusica. Call Tools/porto22.py place() before V3 and verify() after reopening. Expect one Porto22 actor and no original shell. Check both the 103-instance legacy case and the rebuilt excluded lot.
- 22 holds scenery lot 241 (30 by 20 m) southwest of 24. Orient the approach towards the junction from the north end of the lot. Preserve the Belomonte pavement. Coordinate the shared sightline and pedestrian route with 24. Neither reservation authorises a root save.
- 13 and 30 share scenery lot 237 on Rua dos Clérigos. Session 13 alone owns the church shell and wall. Reserve the long p0–p1 elevation for the lateral panel, midpoint (-313.872, -585.876), outward (+0.0325, +0.9995), length 31 m. Session 30 owns only the removable panel assembly. Agree on a wall-local anchor, dimensions, openings and trim with 13 before fitting. Test on a temporary support in isolation until 13 delivers. Never attach permanently to the V3 placeholder. Install 13 before 30.
- Carmo interface confirmed by 13 and 30. On lot 237 centre a 15.00 by 7.80 m uninterrupted wall area on p0–p1. Keep openings, trim and projections out. Session 13 supplies actor Porto13_CarmoPanel at the bottom centre of the panel, wall local Y 1000 cm, local Z 90 cm, +Y outward and +Z up. Confirm absolute elevation on site. Session 30 supplies a 14.88 by 7.68 m framed assembly projecting 0.12 m. With 0.06 m clearance on each edge, reserve heights 0.84 to 8.64 m above the same datum. Session 30 tests in PortoGaia_Carmo30. Verify flush contact and clearances again on the final wall.
- 21 is queued conditionally after river geometry. Wait for explicit validation clearance from 21 before calling place() in Tools/porto_21_maria_pia.py. The installer does not save the level.
- 30 reports successful import, solid backing and three clear 17 m capsule sweeps in PortoGaia_Carmo30. Captures pending. After 13 installs the church, confirm exactly one Porto13_CarmoPanel actor label on the final wall. Import Tools/porto_30_panel.py and call install(trial=False) on the loaded map. Never run its trial __main__ during integration. Recheck backing, trim clearance and pedestrian sweeps after reopening. No shared window until 35 and 34 release and 13 confirms placement.
- 26 owns a mural zone on lot 464, stone base facing Escadas do Caminho Novo. Face p0–p1, outward (-0.8803, -0.4744). Reserve metres 13–27 from p0 towards p1, centre (-170.114, -283.786). Use only exposed stone below the ground floor. Survey the sloping foot and vents before fixing height. Do not cover openings or modify stairs, pavement or collision. Dedicated Tools/porto_26_mural.py, tag Porto26, after V3. Isolated Unreal validation may proceed through the queue. Central combines with 29 after 35 releases the root map. Bulk rules apply.
- 27 remains in isolated testing. Facade 1 and interior 4 are approved inspiration. Await player approval of the native preview and explicit technical clearance from 27 before integrating. Handoff includes capture paths, tested revision, repeated placement count and reopened route and barrier results. Central imports Tools/porto27.py and calls place() after V3, saves centrally, then calls verify(world) on the reopened level. Never run stage mode against the shared destination.
- 27 owns scenery lot 253, Rua dos Clérigos, 21 by 20 m, front p0–p1 facing (-0.0325, -0.9995), V3 bay 3 threshold near (-284.978, -546.194), base 44.926 m. Keep the pavement clear.
- 28 has player approval for the Café Vilar name and art direction. Await isolated validation and near and distant in-game views. Call Tools/porto28.py place() after V3 and verify(world) after reopening. No shared save requested.
- 28 owns scenery lot 360, Rua de Passos Manuel, 25 by 14 m, front p0–p1 facing (+0.2874, -0.9578), V3 bay 0 threshold near (306.402, -673.865), base 45 m. Preserve the corner towards Rua de Sá da Bandeira.
- 27 and 28 must stay inside their respective layout polygons. Existing doors mark approach positions only. Both shells are currently solid. Verify terrain, clear openings, stairs and collisions in isolation. Coordinate scoped replacement of each original shell and its V3 details with central integration. No assumed rear access.
- 29 cleared after native reload at 16:24 UTC with revised textures, clothes pegs and balcony. Keep all three reservations. Only the laundry meshes and material change. Preserve V3, pivots and installer. The previous revision passed isolated repeat placement, reload and Development tests with nine clear capsule paths and 4.51 m minimum clearance (output/porto29/index.html).
- After clearance, recheck side 0, first floor on lot 270 bay 4 Window1, lot 271 bay 5 Balcony and lot 279 bay 1 Window1. Import install_laundry from Assets/Maps/PortoGaia/River/Laundry after V3. Require three rows from place(). After reopening require three supports() rows and pass them to verify().
- 29 owns upper street faces p0–p1 (V3 side 0) only on Ribeira scenery lots 270, 271 and 279. Use existing V3 opening transforms from facades.parts. Exclude ground floors, entries, shutters in motion, other faces and all other lots. No cross-street spans or changes to V3 batches. Install Porto29 after V3 and skip any missing or replaced shell.
- Sessions 13 and 27–30 prepare separate idempotent installers and isolated native tests. Central owns shared placement after 35 releases the map. No root save slot granted here. Register game edits through Bulk. Only the elected coordinator builds Development. Reopen the combined level and verify no duplicate shells or props, approaches, collision, near and distant views, and frame cost.
- 31 owns the former transit kiosk at Batalha west edge (286.5, -536), front east (+1, 0), maximum 3.2 by 3.2 m including roof. Keep the centre, lamps, trees, benches and a 2 m pedestrian route clear. Group Porto31, install after squares and 35.
- 32 owns the chestnut stall on the west side of Rua de Santa Catarina (226.23, -610), front towards the street (+0.9975, -0.0707), long axis parallel to the street. Maximum 3.2 m along by 2 m deep including roasters and displays. Preserve 2 m clear towards the street. Group Porto32, install after street surfaces.
- 31 and 32 each own only their assets and separate idempotent installer. Sample ground height and check clearance in isolated Unreal maps. Central session owns shared integration for both after 35 releases the root map. Neither has a root save slot. Register edits with Bulk, check status and use ready for compile requests. Only the elected coordinator builds Development through the queue.
- 34 owns the corner of scenery lot 79 at (-434.969, 209.059), faces p0 to p1 and p0 to p3, up to 3 m along each. Check the surviving facade, openings and ground before placement. Use a separate Porto34 actor group.
- 35 owns the Batalha bench positions (295, -548) and (325, -548) and lamp position (332.5, -548), replacing only the corresponding instances. Reserve the fountain at Ribeira (-78, -190) and the kiosk at São Domingos (-129, -504), maximum footprint 4 by 4 m each. Preserve the diagonal, quay and planted areas. Use a separate Porto35 group and a scoped replacement pass after Tools/porto_squares.py.
- Each owner prepares a separate idempotent installer. Run 34 after facades and 35 after squares. Stage in reserved copies. Check Bulk status and use the build queue. Only the elected coordinator builds. No simultaneous root map saves.
- 35 explicitly released the root map after saving and reopening with five Porto35 actors. Preserve all five and reapply Tools/porto35.py after any square regeneration. Copy 1 remains occupied for captures.
- 34 saved and reopened the heron. Query collision returned on reload. Session 34 holds one exclusive corrective save of Content/Pryors/Maps/PortoGaia.umap solely for the heron component NoCollision profile. Verified baseline UTC 2026-12-29T16:09:21.5058651Z, SHA-256 2120C11D9FCAE38D5617B23DB2824866A385D3F2C9A8C08479E77C46F47ECCCE. Check both before loading and immediately before saving. Stop on mismatch. Reopen and verify NoCollision, disabled query and physics collision, one heron and five Porto35 actors. Report the resulting fingerprint and release to central. No other shared saves meanwhile.

On 29 December 2026 the player explicitly authorised Astra 6.3 at low effort for art direction and in-game 3D previews across this entire list in [the coordinating session](codex://threads/01a2c248-7e45-7833-870d-c21d80cd137b). This covers model use. Individual designs and paid operations retain their project approval rules.

Start with sourced photographs. Check the current Porto map, reserve the location with the coordinator and preserve existing work. Reduced scale is allowed. Follow AGENTS.md and Docs/Identity/README.md. Deliver finished original geometry, UVs, PBR textures and graphics. Verify the actual assets in Unreal Development at player height and from a distance, including access, collision and performance. Present native in-game views. Coordinate shared map edits and builds through Bulk.

Session 01 was already active. Sessions 02–35 were commissioned for photographic research first. This index records assignments, not completion.

- [01 · Jardim do Morro](codex://threads/01a2c246-e455-7842-aaf7-03d81270af15)
- [02 · Mosteiro da Serra do Pilar](codex://threads/01a2c24e-ee22-7fb0-90a6-ace0a5b95bc8)
- [03 · Torre dos Clérigos](codex://threads/01a2c24e-fd9a-7920-b041-dfaad24a698f)
- [04 · Sé do Porto](codex://threads/01a2c24f-0031-7b61-b51d-249b74d3fdbd)
- [05 · Estação de São Bento](codex://threads/01a2c24f-03b0-7d33-84c0-fb2ebacd981e)
- [06 · Barcos rabelos](codex://threads/01a2c24f-09b1-74e3-b96d-8e6c7cb9509f)
- [07 · Teleférico de Gaia](codex://threads/01a2c24f-0e83-7cf0-8b07-d1be123c0fce)
- [08 · Caves e letreiros de Gaia](codex://threads/01a2c24f-187d-7d71-993c-8d32c696bfb2)
- [09 · Aliados e Câmara Municipal](codex://threads/01a2c24f-2236-7e33-8c11-b62d0bd94ee1)
- [10 · Mercado do Bolhão](codex://threads/01a2c24f-282a-75f3-a07e-2f5cdb8c728a)
- [11 · Livraria Lello](codex://threads/01a2c24f-34cf-7530-ad01-b4fbc98c6853)
- [12 · Palácio da Bolsa](codex://threads/01a2c24f-3a60-7a21-887f-b57a992d650b)
- [13 · Igreja do Carmo](codex://threads/01a2c24f-441d-7922-b835-ccb8bf165211)
- [14 · Capela das Almas](codex://threads/01a2c24f-4a31-7922-a049-941c6468c89c)
- [15 · Funicular dos Guindais](codex://threads/01a2c24f-5223-7c43-983e-49675e2e0fbd)
- [16 · Muralhas Fernandinas](codex://threads/01a2c24f-5967-71f0-b9e6-ee80ec658ac9)
- [17 · Elétrico histórico](codex://threads/01a2c24f-5fa0-7bb0-bbc7-5c645f3d662a)
- [18 · Mercado Beira-Rio](codex://threads/01a2c24f-667c-7682-ba4b-1de652a91a1b)
- [19 · Ponte da Arrábida](codex://threads/01a2c24f-6e61-7272-84f8-ca19abcdb7a3)
- [20 · Ponte do Infante](codex://threads/01a2c24f-7553-7ce3-9f8d-cd1d36bf1576)
- [21 · Ponte Maria Pia](codex://threads/01a2c24f-8052-79b2-beef-8a03750f9237)
- [22 · Casa da Música](codex://threads/01a2c24f-8997-7912-a5bc-5c7fd44f9617)
- [23 · Estádio do Dragão](codex://threads/01a2c24f-9428-7720-bb0d-d7f656f6c04f)
- [24 · Rotunda da Boavista](codex://threads/01a2c24f-9e0a-7702-b095-5490e147df21)
- [25 · Farol de Felgueiras](codex://threads/01a2c24f-a8aa-79f1-a3aa-00cdcc92b17d)
- [26 · Mural de Jorge Nuno Pinto da Costa](codex://threads/01a2c24f-b183-71f0-9dd9-2209e5983b04)
- [27 · Tasca tradicional](codex://threads/01a2c24f-be52-7fd3-8df2-5d97a9948d2f)
- [28 · Casa de francesinhas](codex://threads/01a2c24f-e3cb-7c32-90e0-9ee592bdae9b)
- [29 · Roupa estendida nas fachadas](codex://threads/01a2c250-001d-7dc0-b9c8-d940011155d3)
- [30 · Painéis de azulejos históricos](codex://threads/01a2c250-0b85-7a41-81f6-792632d998b7)
- [31 · Quiosques tradicionais](codex://threads/01a2c250-1c80-7b90-9634-0862840e8264)
- [32 · Bancas de castanhas](codex://threads/01a2c250-3684-7083-bfc6-bcc90c46ed8c)
- [33 · Arraial de São João](codex://threads/01a2c250-512a-7f01-b8f6-5a0d87c1824d)
- [34 · Arte urbana portuense](codex://threads/01a2c250-5ccf-73a3-8b0c-b5fd995be89a)
- [35 · Mobiliário urbano portuense](codex://threads/01a2c250-6efd-7042-9448-ae0d3c3e47d8)

## Combined validation and access studies

- 19 has an exclusive isolated study on 260, 262, 88 and 90 for road connections near (-485,-402) and (-485,432). Preserve all lower streets, 79 and the cable car. Keep protected placement as the default until both junctions pass.
- The first trial requests 01 through 20 and 22 through 33. 07 is an asset check only until the live clearance test. 21 has a separate import pending. 34 and 35 are persistence checks. next.txt lists additions to the command line only.

- 26 withheld from the shared map pending replacement artwork. 27 cleared for central placement. 34 released the shared map with NoCollision verified and 35 intact.
