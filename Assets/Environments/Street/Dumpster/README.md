# Dumpster

Approved by the player on 22 December 2026, from `final/concept.png`. W × D × H 180 × 105 × 135 cm, pivot on the floor, front −X in Blender and +X in Unreal. Exported and imported in Unreal on 22 December 2026.

The five TestZone placements spawn replicated `APryorsDumpster` actors with the separate body and lid at LOD0. Use enters or leaves a single-occupant hiding spot from the front. The server checks reach, occupancy and exit clearance. The lid rotates 100 degrees and the hidden player can orbit the camera.

The character and lid share a server timestamp with 150 ms of lead time. Entry takes 2.4 seconds. Exit reverses the traversal, with a separate landing chosen by the server. The visible pose follows the handle and folded rim, then releases the hands and tucks the legs. The weapon is holstered during the climb. Keep the rim at 120 cm and the hinge at local X −51.25 cm, Z 121.25 cm when changing the mesh.

Run `python Tools/RunTest.py -n 2 -- Tests/dumpster.py --development` to exercise all placements with a listen host and guest. Use `Tests/dumpster_hands.py` in the same command for close views from both sides of the central dumpster. Timing samples include screenshot overhead.

| Mesh in `/Game/Pryors/Environments/Interiors` | Triangles near / mid / far |
|---|---|
| `SM_Dumpster` | 496 / 224 / 140 |
| `SM_Dumpster_Body` | 410 / 172 / 96 |
| `SM_Dumpster_Lid` | 96 / 62 / 54 |

Sheet `T_StreetFurniture`, 1024, borrowed from [StreetLamp](../StreetLamp/final/). Used by the [TestZone town](../../../../Docs/TestZone.md). Until the import the game shows blocks of the same size.

From `final/`: `blender -b --factory-startup --python-exit-code 1 -P build.py`, then `export_prop.py` of the [decoration skill](../../../../.agents/skills/pryors-decor/references/game.md). Differences from the image in [CONTROL.md](final/CONTROL.md).
