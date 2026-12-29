# Porto 03 · Clérigos

Exterior landmark for one scenery parcel. Candidate lot 236 is flat at 45 m, 32 by 20 m centred at (-347.3485, -612.984). Local +X follows p0 to p1 towards the church staircase. The tower is at -11.9 m. The two sides leave at least 2.80 m each. This is a reduced reconstruction, not surveyed dimensions. No interiors or player-facing text.

The oblique view (Alamy 3E77W1F), side elevation (2CYX8B8), steps (RTGAF4) and Wikimedia Commons Pormenor Torre dos Clérigos informed the massing. No reference pixels were incorporated. Follow the Porto V3 Street and Cellar references for adjoining buildings.

Run Blender 4.5 in background with build.py. Clerigos.blend packs the source textures. Three SM_Clerigos FBX files share six projected UV slots. Reuse the local PBR sets in materials.json, with repeat widths in cm. Dock07 stone, lamp, glass and ivory, PurpleJeweller limestone and Town roof tile keep their original provenance. No new texture or paid operation. Near, middle and far triangle counts are 28577, 15997 and 4763. The clock, relief and arcade use project primitives adapted from SaoBento. The belfry openings are real. Simple collision approximates the curved nave and finials.

## Central installation

1. Run Assets/Environments/Clerigos/import_unreal.py through the Unreal Python queue. Only /Game/Pryors/Environments/Clerigos/SM_Clerigos is saved.
2. Run Tools/porto03.py as an Unreal Python script for the unsaved double-placement and collision test. Use absolute paths to the root scripts from a reserved copy.
3. For central integration only, coordinate reservation 236 in game.json and installations.json, placement module porto03, tag Porto03 count 1 and the required mesh above. place() removes the old shell and V3 instances by family and position. verify() tests the loaded world. Neither saves a map.
4. Check in Development from both ends of the street, from the paths and at skyline distance. Confirm material response, LOD transitions, gameplay and frame cost in the combined build. Do not infer frame cost from geometry counts.

## Native check, 29 December 2026

Unreal 5.9 imported all three LODs and 49 collision boxes. Copy 1 loaded the actual PortoGaia level without saving it. Two place calls removed 144 old instances and left one tagged actor. Both capsule sweeps, 30 ground traces, three wall traces and eight step traces passed in output/Porto03Check/ue.log. The copy was released. The combined trial can prepare the mesh when session 3 is selected and the package is missing. Central owns the final reservation and live map. NullRHI does not validate appearance or GPU cost.
