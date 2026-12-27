# Helicopter static meshes

Run from the root of PRYORS with Blender 4.5 on PATH or in the BLENDER environment variable. The Unreal steps use UE_ROOT or the local UE 5.9 installation on E:. Keep a current Development editor build. The scripts use one Unreal instance at a time.

~~~powershell
python -B Assets/Vehicles/Helicopter/Unreal/launch.py prepare
python Tools/RunTest.py -n 1 -- Assets/Vehicles/Helicopter/Unreal/launch.py dry
python Tools/RunTest.py -n 1 -- Assets/Vehicles/Helicopter/Unreal/launch.py install
~~~

Each mode starts from the packed Helicopter.blend in the parent folder. It checks SHA256SUMS, exports three FBX files, reopens them, checks local bounds, triangle counts, material slots and UV area, and records the result under output/flight-import/ in a new run folder. The dry mode builds the assets and four detail levels in editor memory. The install mode also registers the Bulk edit, saves to /Game/Pryors/Art/Helicopter and runs Tests/flight.py after the editor exits. Follow the Bulk rules to close the registration after checking both logs. An import alone needs no C++ build.

| Asset | LOD0 triangles | Pivot in centimetres | Motion |
| --- | ---: | --- | --- |
| SM_Body | 63,184 | (0, 0, 0) | Ground under the mast. The four doors are fixed in the closed position |
| SM_MainRotor | 3,896 | (0, 0, 305) | Local Z |
| SM_TailRotor | 884 | (-569.1667, -31, 188.3333) | Local Y |

The mesh frame is +X forward, +Y right and +Z up. The gameplay actor owns collision. The visual sections are non-Nanite and have no automatic convex bodies. The editor generates the lower levels at 60%, 33% and 14% of the original triangle count. Read the actual counts in imported.json.

Enamel, rubber and steel use the nine packed maps. Base colour is sRGB. ORM stores ambient occlusion, roughness and metallic in R, G and B. The editor flips the green channel of each OpenGL normal once. Glass keeps the authored alpha, colour and roughness. The seven constant finishes use the shared M_Arrival parent with the existing parameter identifiers. All other material assets remain in the helicopter folder.

Check FLIGHT_IMPORT_OK in editor.log and FLIGHT_TEST PASS in the separate output/flight-test-*/test.log. The latter runs a solo Development exercise in the TestZone. With the current test compiled, the runner requests four offscreen captures. When the test source is newer than the linked module, the runner uses NullRHI. It measures boarding, climb, forward movement, refusal to exit in flight, descent, landing and exit. It leaves appearance, cutover between detail levels, frame time and network play to separate reviews.
If the approved loop is present in output/flight-audio/HelicopterRotor.wav, installation also saves /Game/Pryors/Audio/HelicopterRotor with looping enabled and PCM compression. Look for FLIGHT_AUDIO_OK in editor.log. FLIGHT_AUDIO_SKIPPED means the source was absent and the audio bank was left alone. The solo regression launches with sound off.
