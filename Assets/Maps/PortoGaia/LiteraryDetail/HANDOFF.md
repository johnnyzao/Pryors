# Porto 11 and 14 street detail

**29 December, enlarged bookshop.** Use [BookshopHall](BookshopHall/HANDOFF.md) on lot 475 with 485 released. The expanded SM_BookshopHall contains the fitted bookshop ornament. Install that host first, then run detail_literary for the chapel. The two-child flow below remains available for the original SM_Porto11 host only. The new hall replaces the original interior, stair fixtures and room dimensions described below.

The district coordinator owns the level and the native test. This is a source delivery in the main project. No editor, map save, C++ build or publication was run by this session.

## Installation

Add this directory to the editor Python search path. Run after the [shared finishes](../LandmarkFinishes/finishes.py) have been built. Place after [district fitting](../Districts/placement.py) on the loaded map.

```python
import detail_literary as literary
counts = literary.build(ue)
before = literary.place(ue)
assert before == literary.place(ue) == literary.verify(world)
# The coordinator saves and reopens the level, then refreshes world.
assert before == literary.verify(world)
```

Only `/Game/Pryors/Art/PortoGaia/LiteraryDetail/SM_LiteraryBookshop` and `SM_LiteraryChapel` are written. No import runs at module load. Repeated placement updates the same two actors by tag `PortoLiteraryDetail` and label. They copy their actual host transforms, including nonuniform scale. Neither carries a numbered site tag. There are no lights, new collisions, shadows, gameplay actors, text or texture imports. Each mesh uses three existing material slots. LOD screen sizes are 1, 0.78 and 0.39 with a 94 m draw limit.

| Host and lot | Local axes and bounds in cm | Triangles near / middle / far |
|---|---|---|
| Porto11_Bookshop · 475 | +Y street. X −1673.562 to 1651.75, Y 948 to 999.2, Z −2 to 426 | 8912 / 3944 / 756 |
| Porto14_Chapel · 357 | −X portal and +Y nave. X −1296 to 1234, Y −588 to 634.4, Z 2 to 667 | 6204 / 1896 / 884 |

## Architectural fit

The [bookshop](../../../Environments/Porto11/HANDOFF.md) front gains six engaged granite shafts, cut sills and grilles, paired iron lancets on the original walnut transoms, patinated fasteners, a scrolled header and individual lintels on the closed wings. The [heritage description](https://imovel.patrimoniocultural.gov.pt/detalhes.php?code=72272) informed the geometric and plant-like iron curves. No lettering or photographs were imported. Keep the entrance centred at local X −212.5 cm. The two stair flights, gallery, fitted bookcases and shell are part of the same original mesh and scale together. The three lamps stay with the coordinator's site fit. The existing wood floor edge remains visible at its original threshold.

The [chapel](../../../Environments/Porto14/HANDOFF.md) retains the cobalt panels, closed timber leaves, handles, thresholds, two window heights and three original downpipes. The [corner reference](https://commons.wikimedia.org/wiki/File:POR_Porto_Capela_Almas_02.jpg) and [portal description](https://www.jornaldasautarquias.pt/edicoes/porto/cultura.php) informed the returned ends of the segmental pediment. The carved key, rolls and stops mount on the existing surround. The nave gets staggered dressed stone, a sloping drip below the tiles, drain shoes, a sacristy grille and three vents. The chapel stays exterior only.

## Material and source notes

Follow [Identity](../../../../Docs/Identity/README.md) for sober colours, restrained wear and the V3 granite, projecting sills and barred openings in [Street](../River/Facades/Street.png) and [Cellar](../River/Facades/Cellar.png). Both are finish references. The fit comes from the original mesh sources, the coordinator's inventory, [plan](../Districts/plan.py), [access fixtures](../Districts/access.py) and [StreetLinks](../StreetLinks/README.md).

The [shared library](../../../Shared/Materials/README.md) covers the surfaces. The project owns the procedural stone and painted iron sets prepared with VibeTextureDesigner 0.1.0, revision cd2ed2f, MIT. Quoin and Basalt use Dock07/stone at 80 cm. Bridge Iron and Landmark Cast use Dock07/lamp at 100 cm. Landmark materials project in centimetres so enlarging the buildings preserves mineral grain. The shared shaders vary roughness and stone joints, wear on iron and patchy oxidation on bronze. Chipped arrises are concentrated in the bottom course and the clamped pipe shoes. No new shader, scan, purchase or Tripo operation.

The editable Blender 4.5.15 file uses metres in the same XYZ directions as the editor buffers. The two origins coincide. Unhide one site and level at a time. Its material nodes link to the shared 1024² colour, OpenGL normal and ORM files with relative paths. Unreal uses the existing DirectX data, sRGB colour and linear ORM. Blender proxy tints and isolated lighting do not reproduce the runtime shaders or interior light. Keep `Literary.json.gz` and `manifest.json` together.

## Reproduce from the root

```powershell
blender -b --factory-startup --threads 2 --python-exit-code 1 -P Assets/Maps/PortoGaia/LiteraryDetail/build.py
blender -b --factory-startup --threads 2 --python-exit-code 1 -P Assets/Maps/PortoGaia/LiteraryDetail/check_blender.py
python -B Assets/Maps/PortoGaia/LiteraryDetail/check.py --survey output/porto-renew-29
```

The optional survey argument binds the check to the coordinator's pre-fit inventory. Omit it when those local files are absent. The desktop check needs NumPy. The editor needs only its Python standard library and Unreal.

## Verification on 29 December 2026

The root map at the check and all seven initial native baseline entries in `output/porto-renew-29/baseline/results.json` shared SHA-256 `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`. The current market and axis captures show the street finish. Neither is used to infer facade positions. The inventory supplied the actual pre-fit transforms. The runtime street work in `PryorsPort.cpp` and `PryorsRoads.h` targets scenery batches. The two additions are separate non-blocking static mesh actors.

| District fit | Origin in m | Yaw | XYZ scale | Checked route intervals per LOD |
|---|---|---|---|---|
| 11 | −211.35083, −603.85958, 45.0826 | −9.85130° | 1.08, 1.25, 1.18 | 722 |
| 14 | 254.57549, −668.81096, 45.0000 | 77.99700° | 1.23, 1.26, 1.32 | 341 |

The two bookshop stair and gallery routes, the extra entrance approach and the chapel corner walk clear the new geometry at all three LODs. This checks swept boxes around the district reference capsule every 15 cm or less, including both endpoints. It does not simulate ground contacts. The conservative lower bounds from the complete building footprints to the StreetLinks walking centrelines are 2.494 m and 3.621 m respectively. Neither lot has a StreetLinks side facade. Recheck if the plan changes.

Blender reopened the 725,035 byte source and matched all six levels to the 600,300 byte compressed input. The tests found no detached solids, overlapping coplanar surface pairs or cobalt intersections. The geometry has positive volume, valid tangents, nonzero UV areas and no duplicate triangles within each LOD. In the correction pass the bookshop corbels moved clear of existing brass, the three pipe sockets grew around the original risers and the chapel half-columns and bottom trim cleared the reserved door and sill volumes.

Local evidence is in `output/porto-literarydetail-team29/`. See `contacts-final.log`, `layout.json` and `adapter.json`. The adapter test uses a Python test double for two builds, two placements, a copied and reordered actor list, failed scale verification and refitting. It confirms deterministic return values in isolation. The Blender control and detail checks use the same camera and light for each pair. The portal check precedes the final 1 cm lift of the lower apron. The actual UE material projection, saved map, building collisions, playable door access, lighting and performance remain for central verification.

After native import, compare both shoulders at the bookshop threshold and both stair returns. Check the chapel corner, closed doors and the side grille at walking distance, then step back across the road for LOD transitions. Repeat `access.verify(world)` with the full district set, check the editor log for material substitutions and inspect the combined frame and memory costs before sign-off.
