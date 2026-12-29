# Porto T1 hotel

River layout building 261 at Rua de Ferreira Borges. The shared map owner calls porto_t1.place() on PortoGaia and includes T1 in porto_ground_cuts.apply after coastal shaping. Reserve 261 for regeneration. No shared file is saved by either hotel commandlet.

The fitted Blender control in output/porto-t1-prep/Fit/Hotel.blend uses a 33 by 20 m plate with the entrance at local (28.5, 3) m and elevation 28.030 m. The floor is 31.681 m. Tools/export_porto_t1.py converts the Blender vertices to local Unreal metres (negative Y inward) with UVs. geometry.json.gz is the import source. Tools/import_porto_t1.py uses the project material library, a single static mesh with per-triangle collision and a temporary placement check. Run through Tools/RunTest.py in Development. The layout is furnished but has no scripted locks or loot.

The authoritative cut is Tools/porto_t1_fit.py clip. cuts.json records the 20 affected original faces as flat outside vertex sequences for inspection only. Never apply both. The entry cut is 3.60 by 15.80 m. The street remains unchanged. The high corner behind the building sits below finished floor level. No rear access.

After the combined save, verify that the original body, both roof halves and 72 window instances are absent and that the hotel tag is present. Check both shoulders walking and running the approach, 22 steps and opposite traffic at each landing. Verify the upper return and furnished rooms. The contents are static geometry. Check frame cost and materials with a rendered client.
