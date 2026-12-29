# H1 | PortoGaia runtime handoff

The implementation uses the expanded house at reserved index 411 and city site 0. No ground cut, shared generator edit, level save or changes to the other maps are required. The server still owns the three original caches. Their centres and rotations come from the existing house code. The imported shell omits their mesh and collision. The other furniture is static.

## Sources

The packed H1.blend and assembly.json are the approved expanded control with provisional steps. Use export.py for the runtime mesh. In the project root run the following commands.

    python -B Assets/Environments/H1/survey.py
    blender -b Assets/Environments/H1/H1.blend -t 3 --python-exit-code 1 -P Assets/Environments/H1/export.py

The second command removes the two temporary landings, lowers the footing bottom to -48 cm, builds the measured approaches, consolidates materials and reverses the local Y axis for FBX. Do not mirror again. Import SM_H1.fbx through Tools/import_h1.py using the Development Unreal Python commandlet through Tools/RunTest.py. This only saves /Game/Pryors/Environments/H1/SM_H1. The accompanying Tests/porto_h1.py opens PortoGaia transiently with no level save. Use the existing city assembly and normal Bulk build. A missing asset falls back to the original shell with a warning.

## Fit

Local metres, finished floor at (60.394,-387.039,44.922), yaw -9.292 degrees. Terrain input is Assets/Maps/PortoGaia/River/terrain.json. The two fixed thresholds are centred at Y +/-3.4. Each ramp starts flush at |Y| 3.5 and reaches |Y| 5.5 within the plot. The 4.4 m apron is split into 22 transverse samples at 20 cm spacing for collision. Each collision box follows the mean of its two edge grades. The exposed lip is 3 mm above the source triangles before collision approximation. The mesh remains level inside. Re-run the survey before any subsequent terrain revision.

| Local position | Ground relative to floor in cm |
|---|---:|
| Front west / east corners | -10.43 / -33.17 |
| Rear west / east corners | -0.70 / -16.21 |
| Front centre inside / outside threshold | -17.47 / -18.24 |
| Rear centre inside / outside threshold | -9.21 / -8.83 |
| Front / rear end of approach on axis | -21.90 / -6.85 |
| Front pavement centre at Y 6.5 / 8 / 9.8 | -23.68 / -27.06 / -31.36 |

The narrowest measured interior link on the three main routes is 2.60 m. Both exterior openings remain 3.20 m. The floor after partitions is 153.34 square metres, with 132.67 square metres free of static and cache footprints. The approved room kit comes from Homes/pieces and Interiors at original scale. The authoring materials use Dock07, Homes and Pharmacy. The import reuses existing game materials. Check render, granite and iron against the approved concept since the project material families are not identical.

## Checks

Tests/porto_h1.py checks the terrain against fit.json, longitudinal profiles, capsule sweeps in both directions and both camera boom offsets. The runtime house is a local static mesh actor on both peers. Its stable name PryorsPortoH1Floor and its default mesh component must resolve to the same path for character movement corrections.

After the coordinated Development build run the network regression from the project root.

    python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_h1_network.py

The unattended NullRHI test uses -PryorsH1Check on both peers. The listen server moves two players in opposite lanes through both doors at 250 and 600 cm/s and counts the three caches. The owning client samples its actual pawn without setting its movement base. Each of four trips must cross the pavement, both graded approaches and the interior in order. Within 510 cm of the centre along the route, the walkable contact must be the same static H1 component as the movement base. At the pavement seam the test checks support and height without requiring a particular owner. Both peers test left and right shoulder placement with and without aim.

Keep both logs and the module digest under output/porto-H1-build/network-stable-*. The runner writes proof.json only after verifying the complete route and rejecting unsupported mesh references, unresolved movement bases, ignored corrections, blocked views and floor failures. The test exercises server-driven movement and client updates on loopback. It does not evaluate rendering, manual input or network latency.
