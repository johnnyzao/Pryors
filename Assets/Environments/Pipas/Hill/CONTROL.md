# Pipas hill

The player approved version 4 on 1 January 2027. See the [six approved views](../../../../Docs/Identity/README.md) and [yard rules](../../../../Docs/Pipas.md). Keep the first flight clear of loose bushes on earth. Keep vegetation on grass. The ring, paper, steel, wood and lamps use their existing assets. There is no new light source.

## Coordinate system

[zone.json](zone.json) uses metres in the yard. World coordinates are (Y, X, Z) in centimetres. The pivot of the ring is (−915, 6240, −160) cm at yaw 90°. Only the hill stand and stair collision reflect local Y to match the asymmetric paths. Paper actors and the entrance use the original ring transform. The upper gallery is 400 cm above the fighters’ lane. The flat [stand](../Stand/CONTROL.md) remains in TestZone.

## Geometry

| Part | Triangles at the three levels | Contact |
|---|---|---|
| SM_FightHillStand | 9374 / 4124 / 2728 | 85 simple boxes including 48 supports |
| SM_FightHillSteps | Hidden | 528 triangles including the 14 sloped guards |
| SM_Pipas_Miradouro_Land | 4544 / 4296 / 4038 | 1580 triangle custom collision mesh |
| SM_Pipas_Miradouro_Cards | 2330 / 2228 / 1948 | None |

The visible terrain and contact sheet have a maximum vertical difference of 1.80 cm. Land is the only terrain floor. The contact donor is never placed separately. The yard and roads share the projected ground material. Keep the unmodified Valley assets for reference. The vehicle guard uses one box at the approach and ignores pedestrian and wheel traces.

`M_Pipas_Hill` blends the yard and the two dirt paths into the same grass field in world space. Keep the rounded apron connected to the landing. `M_Pipas_HillCards` reuses the Miradouro atlas and reduces the cutout mask at grazing and overhead views. Both materials are local to the hill. Run `Tools/pipas_apron.py` through the same editor queue to update only these materials.

## Reproduction

Run from the root with a registered edit before updating generated game files. Keep the Blender gate and Unreal queue.

1. Run `python -B Assets/Environments/Pipas/Hill/zone.py` to generate the plan include.
2. The ground recipe is `python -B Assets/Environments/Pipas/Hill/ground/rebuild.py`. It uses the original Miradouro layout, the shared zone and the stand inputs. Check the exported plant list against `Source/Pryors/Visuals/PryorsHillPlants.inl` before updating the runtime copy. Preserve the approved inputs and the unchanged geometry digests.
3. For collision alone use `python -B Assets/Environments/Pipas/Hill/stand/collision.py` and `python output/armas-finas/gate.py -- blender --background --factory-startup --python-exit-code 1 --python Assets/Environments/Pipas/Hill/stand/export_steps.py`. The editable visual is `stand/model/FightHillStand.blend`. The visual builder takes the stand directory after `--` and uses the existing table sheet. Keep the seven visual hashes in `stand/visual.sha256`.
4. Run `python output/armas-finas/gate.py -- python -B Assets/Environments/Pipas/Hill/ground/seams.py`. It checks tread joins, the surface under both waiting spots and the planned exits, then runs the stand walk and its three negative controls. Check the zone digest, both levels of seats and both directions. Run `python -B Tests/matine.py` for the plan, escape spacing and unchanged flat stand.
5. Import through the Development editor queue with `-ExecutePythonScript=Tools/import_pipas_hill.py -PipasReliefOnly`. Require `HILL_IMPORT PASS`. Use the native tests in [Pipas](../../../../Docs/Pipas.md) to check movement, paper use, visibility, returns and timing. Geometry tests alone cannot establish gameplay or frame time.

## In-game checks on 1 January 2027

The root Development run completed 101 walking and running segments in both directions. All 41 rail jumps landed beyond the guard. On the two stairs beside the stand, cross the paired rails at the last tread. Each jump used normal movement. All three papers opened, both fighters received the call and all 36 release positions had room. Blocking every exit cancelled the start and let the visitor walk out.

The lobby checks covered both elevations, the six new perimeter segments, the original approaches and both roads. A car can reverse away from the pedestrian boundary. To exercise the rescue path outside that boundary the test puts a car there directly. The independent TestZone plot, two-player bout, four-player accounts and table checks passed.

The [approved renders and plan](../../../../Docs/Identity/Reference/PipasHill/) define the approved layout. The game captures use the existing light and vegetation, without the reference figures. The plan capture is a view straight down over the new work. Keep raw captures, comparisons and timing records under `output/pipas-monte/` during review.
