# Natural bullet impacts in Unreal

Paths below start in Source/Pryors. Read the current functions before editing. The source owns numerical tuning.

## Trace one round

1. Gameplay/PryorsCharacter.cpp resolves the hit. A miss emits no contact. A character uses the separate character path. Car panes can break before a later hit. Preserve the existing pellet grouping, individual marks and audio suppression.
2. Gameplay/Vehicles/PryorsBulletSurface.h encodes town render and masonry when the original classification was unmapped. In Visuals/Characters/PryorsRig.cpp, Impact_Implementation decodes Debris for the effect and Original for the old sound and mark logic. Verify actual material instance names in Content and test an unmapped fallback. Do not silently repurpose network values.
3. The existing Impact multicast supplies the point, normal, surface and vehicle flags. Retain the dedicated-server and distance guards. Gameplay/Vehicles/PryorsContact.cpp dispatches Show to PlayBullet. ShowCar handles collision events separately. Keep the fallback path for unavailable render resources.
4. Gameplay/Vehicles/PryorsNaturalImpact.h owns FNaturalImpact. Finish prioritises rubber and lamps, distinguishes vehicle glass from scenery glass before the panel fallback, and selects the remaining surface profiles. Keep its enum order aligned with Recipes. Gameplay/Equipment/PryorsBulletMarks.cpp owns fixed marks. Check Visuals/Vehicles/PryorsPanels.cpp for vehicle contacts and damage anchors.

## What makes the materials different

| Contact | Read first | Watch for |
|---|---|---|
| Rendered wall | Pale dust expanding after fine fragments | The burst should leave the target visible |
| Stone | Heavy chips and a delayed second release | Avoid a uniform radial cloud |
| Wood | Long splinters and fine sawdust | Align with available grain and keep the tear legible |
| Steel | Short, hot directional streaks | Keep them brief and separate from dust |
| Sheet metal | Paint flakes and fewer sparks | Preserve the vehicle's moving damage anchor |
| Scenery glass | Irregular shards and glints | Check transparent surfaces and the floor |
| Car window | Finer, denser scattering | Test entry and exit panes on one shot |
| Headlight | Smaller shower confined to the lens | Check it is distinct from a pane |
| Tyre | Short dark crumbs | A puncture and a tyre burst have different triggers |
| Unknown | Restrained neutral chips | No invented material-specific response |

## Rendering and lifetime

- A world-local dynamic mesh batches 72 cloud slots and 384 piece slots. These are current capacities, not universal targets. Separate ring indices limit contention. The material M_DriftSurfaces supplies a soft tile and a solid swatch. Check Tools/make_drift_material.py and Visuals/Vehicles/PryorsDriftFX.cpp before changing shared UVs or alpha.
- Emit constructs a tangent plane from the normal, including a near-vertical fallback. World-space fragment centres follow ballistic motion. Only the faces rotate towards the camera. Sparks follow velocity, fine dust expands and fades independently. Local serial numbers vary repetitions and do not guarantee identical peer patterns.
- Draw updates vertex positions and colours, hides expired geometry and stops when idle. Overwriting a slot with a delayed chip must hide the previous geometry immediately. Clear must remove old geometry before the next burst.
- PlayShatter adds a separate floor-settling layer. BulletShard advances age by the full game delta. The older capped step left glass alive under severe stalls. Keep any capped integration step separate from lifetime accounting. Test a new shot after cleanup to detect stale geometry.
