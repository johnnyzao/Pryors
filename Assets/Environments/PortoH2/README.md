# Porto H2 | Rua de Serpa Pinto

PortoGaia, River building 110, TwinSites ID 2. Keep the two 3 m entrances and four separate rooms. This building uses the existing reservation in River/game.json. No terrain cut or persistent level actor is needed. The house spawns on each peer through PryorsHouse.cpp and PryorsPortoH2.h. The server owns the drawers, wardrobe and safe. Do not bake those pieces into the static shell.

## Sources and rebuild

Use Blender 4.5 in background on build.py from this folder. It assembles the editable scene in output/porto-h2-prep/Rooms. The GLB and stills there are studies, not game packages. Keep visual authorisation for new renders. Sources are the existing pharmacy surface library, home room pieces and sheets, and Interiors LOD0 props. Materials in Unreal reuse the 16 existing packages listed by import_h2.py. The project home shader supplies the paint mask on the native meshes.

Run grade.py for the current terrain mesh and check.py for the 20 clearance checks on the assembled footprint. With the generated H2.blend open in background, run export.py. It writes geometry.json.gz and boxes.json here, reflecting winding while preserving XY in centimetres. The three source levels have 20556, 16352 and 2167 triangles including slot keepers. Use Tools/RunTest.py -n 1 with the Development UnrealEditor-Cmd, the project, -ExecutePythonScript pointing at import_h2.py and the project commandlet options. The importer writes only /Game/Pryors/Environments/PortoH2/SM_PortoH2 and runs Tests/porto_h2.py against a transient actor without saving the level.

## Fit and acceptance

World origin in cm (-36799, 71169.8, 4502), yaw 14.440 degrees. The 417 terrain samples from the source mesh lie at 4500. Keep the floor two centimetres above grade to avoid overlapping faces. The visual threshold descends over 20 cm. Simple collision meets the terrain with at most a 2 cm transition. The floor is 16 by 13 m including walls. Four 6 by 6.2 m rooms open to a 3.2 m corridor. Door openings are 3 by 2.6 m. The fitted plan has 167.91 square metres clear before movable panels and trim. No interactive door leaf. The east wall is solid in this design.

After the shared build, verify the PORTO_H2 log in a live PortoGaia visit. Check both players entering in opposite directions, walking and running through all four branches and returning through the other entrance. Repeat right and left shoulder, walking and aiming, including turns at occupied caches. Confirm the three replicated searches and absence of duplicate shell or furniture. The commandlet probes geometry only. It cannot certify live movement, rendering, replication or camera behaviour.
