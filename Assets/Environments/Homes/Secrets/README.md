# Interactive home props

The approved references and their Blender scenes are archived beside each runtime source. Shape.png is the initial neutral sheet. The PNG named after each piece is the accepted finish. The two GLBs in each folder are portable comparison states only. The runtime uses the lightweight FBX parts in fbx/ and one 1024 sheet per object. SmallSafe keeps the existing source in ../../Interiors/SmallSafe/final and its existing installed meshes.

## Rebuild

Run maps.py with Python, Pillow, NumPy and SciPy, then atlas.py. It packs the original study masks, the HouseFurniture rail and the shared Dock07 steel into the local sheets. The maps are base colour (sRGB), OpenGL normal and linear occlusion/roughness/metallic. Run export.py in background Blender 4.5 to regenerate the centimetre placements, FBXs and prop.json files. Import both folders together through the decoration skill import_prop.py under Tools/RunTest.py. The importer flips normal green once. Keep the two folders under /Game/Pryors/Environments/Interiors/HomeSecrets in the existing cook path.

| Runtime object | LOD0 / LOD1 / LOD2 triangles across parts | Contact and travel |
|---|---|---|
| MissionBoard | 234 / 124 / 116 | 150 × 6 × 100 cm. The cover and upper fold meet at Z 76.5 cm. The case retains box collision. |
| PantryJar | 692 / 284 / 196 | 11.8 cm lid, 18.6 cm closed height. The cap twists and lifts 6.7 cm. The packet stays inside. |
| SmallSafe | 402 / 110 / 52 articulated | The existing shell retains collision. The five visible parts follow the existing safe model and hinge. |

Source/Pryors/Visuals/PryorsHomeSecrets.cpp holds plot-local placements in residence choice order. Only the occupied private residence receives these objects. The board and jar have temporary visual state and no inventory transaction. The original safe station and home panel retain all authority. No sound, character animation or key binding is added. In an isolated editor profile under output/ use -HomeSecretsTest -ExecCmds=Pryors.TestHomeSecrets to exercise the bound key, capture each pair and check closing. Use a disposable owned profile and Tools/RunTest.py for each launch.
