# Guindais · Porto 15 and 16

**Offline handoff, 29 December 2026.** The Guindais detail session owns this folder. The map coordinator owns Unreal import, placement, level saving, native tests and photographs. No change to either original mesh, actor, terrain, collision volume, player action, readable text, light or street. No purchases, new texture imports or changes to the material graphs.

## Installation

Load [detail_guindais.py](detail_guindais.py) by file in the coordinator's editor process. The only new packages are `SM_GuindaisDetailLine` and `SM_GuindaisDetailWall` under `/Game/Pryors/Art/PortoGaia/GuindaisDetail`. No level load or save in this module.

1. Call `build(ue)` once with Geometry Script and StaticMeshEditorSubsystem available. It reads [GuindaisDetail.json.gz](GuindaisDetail.json.gz), checks its hash, writes the three authored LODs and saves only those two static meshes. No dependency on new landmark materials.
2. On the populated PortoGaia level, after the fixed sites and district fit, compare two calls to `place(ue)`. They match the original Line and Wall transforms and reuse only actors tagged `PortoGuindaisDetail`. The two existing Porto15 actors and Porto16 wall must remain in their surveyed locations. A changed alignment or scale needs new clearance checks.
3. Save and reopen centrally. Require `verify(world)` to equal the first placement report. It reads the open editor world and checks identities, host transforms, materials, bounds, triangle counts, draw limits, shadow and collision state. To remove the pass, remove only the two tagged actors.

Expected placement and verification result

```json
{"tag":"PortoGuindaisDetail","actors":2,"triangles":{"Line":[5696,3368,1152],"Wall":[4136,2284,1008]},"collision":false}
```

## Details and sources

* **Ribeira and Batalha.** The three posts and existing rail heights determine the open iron diamonds and socket feet. The sign stays visible between the two fascia returns. Curved knee braces meet the underside of the roof. Each landing has a ribbed control enclosure with louvres, latch, cable glands and paired conduit on its fixed backplate. Their handedness follows the available clearance. The ring of the upper portal receives a granite hood and wider central key.
* **Incline.** Two longitudinal stringers, ten cross supports, stiffeners, plates, clamps and a service conduit tie the underside of the maintenance steps to the existing track structure. The [operator's description](https://www.mobtporto.pt/transporte-publico/funicular-dos-guindais) identifies cable haulage, the drive above and the return below. Power detail stays on the fixed infrastructure. The existing cable, rails, switches, wheel path and two cars remain untouched. The [engineering reference](https://geg.pt/?export_pdf=1814&lang=pt-pt) informed the support and drainage treatment. These fittings are original interpretations for the shortened game site.
* **Muralhas Fernandinas.** Shallow splayed, blind arrow slits, alternating granite corner stones and projecting weather courses break up the two tower faces. Four open spouts step up with the parapet. Forged ties with pressure plates and nuts follow the rise, with a few lower repairs facing the stairs. The 56 merlons, existing 12 stages, walk and silhouette remain in place. No new entrance, traversal, combat cover or route obstruction.
* **Local controls.** [Original track](../../../Environments/Guindais/track.py), [car geometry](../../../Environments/Guindais/Cabin/README.md), [Porto 16 wall](../GuindaisWall/HANDOFF.md), [runtime poses](../../../../Source/Pryors/Gameplay/Modes/Simulation/PryorsFunicular.cpp) and [street links](../StreetLinks/README.md). The existing V3 balcony is a different size and would duplicate the station rails. The stock wall and opening modules cannot supply this inclined support run or meet the tower projection limits. The new meshes reuse the hosts' exact pivots. The Blender work surface offsets the wall object for editing only.

The approved [Identity](../../../../Docs/Identity/README.md) rules for Guindais, daytime Porto, sober colour, physical wear and clear routes govern the pass. [Street V3](../River/Facades/Street.png), [Cellar V3](../River/Facades/Cellar.png) and [streets 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg) are finish references only. The current root map and inventory fix placement. The central 20:48 onward baseline matches the map hash below. Its junction view shows the current street treatment and is not a close view of these sites.

## Surfaces and cost

[Dock 07](../../../Shared/Materials/README.md) project sources, VibeTextureDesigner 0.1.0. Shared 1024² sRGB colour, OpenGL normal in Blender, DirectX normal in Unreal and linear ORM. The neutral paint of `M_Bridge_Iron` uses lamp at 1 m with its world-space wear variation. Clamp edges, replaceable covers, fasteners and parts of the roof trim use steel at 1 m through PortoD2's `M_Bridge_steel`. The projecting stone uses `M_Bridge_Granite` at 0.8 m with joint runoff. The base ashlar and damp gradient remain on the host. World projection varies the grain with position. No new stains baked onto repeated plates.

| Mesh | LOD0 | LOD1 | LOD2 | Sections | Draw limit |
|---|---:|---:|---:|---:|---:|
| Line | 5,696 | 3,368 | 1,152 | 3 | 97 m |
| Wall | 4,136 | 2,284 | 1,008 | 2 | 123 m |

Screen sizes 1.0, 0.79 and 0.36. Two fixed actors, no shadow casting or overlap events, NoCollision on both components and actor collision disabled. No additional runtime logic. Native frame time and memory are pending.

## Evidence and rebuild

Main checkout at survey revision `168349c8`. Root map SHA-256 `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`. The [manifest](manifest.json) records the source hashes, component groups, triangles and contact results. Run in the project root using Blender 4.5.15 and Python with NumPy and Shapely 2.2. The script also looks in the coordinator's local `output/porto-renew-29/py`.

```powershell
blender -b -t 2 --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/GuindaisDetail/build.py
python -B Assets/Maps/PortoGaia/GuindaisDetail/check.py
python -B Tests/guindais.py
python -B Tests/languages.py
```

The [Blender source](GuindaisDetail.blend) reopens with nine packed maps and reproduces all six buffers. Every closed solid touches its original FBX or a chain supported by it. The first contact check caught four detached canopy returns at LOD2. The arch lip ends were inset to remove coincident radial faces. The final coplanar check found zero overlapping same-facing triangles within the new parts or against either host. Checks include clockwise export, metric UVs, catalogue hashes, unique triangles and both site reservations. [Offline survey](survey.json) records the input fingerprints.

| Conservative minimum across LODs | Line | Wall |
|---|---:|---:|
| Escadas dos Guindais corridor | 0.506 m | 1.508 m |
| Other road corridors | 3.792 m | 2.413 m |
| Adjacent lot polygons, including Districts plan | 2.632 m | 4.046 m |
| StreetLinks group bounds | 43.306 m | 7.929 m |
| Bridge bounds | 76.182 m | 102.166 m |

The site hulls remain over 30 m apart. The car sweep uses the seven FBXs, both lanes, the full passing offset and the grade plane under the axles. Minimum margins are 9.3 cm at the car envelope, 11.08 cm below the running gear and 11.56 cm around landing leaves and sensors. The 1.60 m boarding opening and a 1.20 m lane on each flight remain clear. Tests/guindais.py passed 2,401 paired positions with the original 0.650 m passing clearance. The wall side and end probes retain at least 0.588 m beyond the 42 cm capsule radius. No claim about performance or network behaviour follows from those tests.

The isolated Python exercise in `output/porto-guindaisdetail-team29/` repeated import and placement against in-memory doubles, changed actor order, checked equal reports, rejected duplicates, collision and offset, and repaired the offset. It does not execute Unreal serialization. The same folder holds the coplanar check and logs.

The terrain check intersects the projected detail triangles with the actual ground and six street layers. It evaluates vertices and edge crossings to cover long beams between samples. The smallest vertical separations are 0.11031 m on the line and 0.98685 m on the wall. The river plane covers the sites in plan, with its top below datum. The lowest detail remains at Z 28.3495 m.

## Blender photographs

The two review images are in `output/porto-renew-29/team-09/`. The station close view is `01.png`. The wall elevation is `02.png`. Both use the complete local hosts and LOD0 fittings, at the surveyed alignment, with the original cabins at their stops. Sources are `photo_setup.py` and `photos.py` in `output/porto-guindaisdetail-team29/`. Cycles used one CPU thread, five samples, denoising and 1280 × 800 output. Daylight, the shared PBR maps and a Blender approximation of the granite joints illustrate the fit. The terrain is the local extract of River, including streets.bin. Other neighbourhood buildings and game lighting are outside these assembly views. Native captures are still required.

## Central review

Repeat the [Porto 15 boarding checks](../../../Environments/Guindais/HANDOFF.md), [Porto 16 floor and capsule checks](../../../../Tests/porto16.py) and the two-client round trip after central reload. Use the same light and camera in both passes. Inspect the door gap, platform approach from both shoulders, jump, tracks under moving cars, portal ring, guard edges, anchor heads, stone joins, long views and LOD transitions. Check the log for material substitution and measure draw calls and frame time before approval.

Suggested camera starts from the surveyed pivots, in the coordinator's X Y Z (cm), pitch yaw roll format. Adjust for moving cars in the native scene.

```text
Ribeira stair approach     10329 -29588 3093 4 112 0
Lower guard and service    10165 -29051 3161 -8 123 0
Loop from stairs           10479 -29630 3106 10 208 0
Batalha portal             9897 -30814 3527 28 205 0
Lower tower                11866 -33194 3870 19 289 0
Tie and drain              12886 -33917 3945 20 267 0
Wall uphill return         14391 -34984 4029 12 177 0
```
