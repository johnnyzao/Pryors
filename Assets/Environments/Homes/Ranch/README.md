# Ranch of the street owner

The home of the street owner in My Base. Plan, plot, look and final models approved by the player on 2026-12-25. Do not change any look, size or place without being asked.

- `plan/`: `plan.json` and `plan.mjs` (plot, walls, roofs, yard, places), `house0.json` (doors, gates, triangles of the house) and `props.json` (triangles of the pieces).
- `ranch.py` and `props.py` shape the meshes, `textures.py` paints the sheets, `build.py` exports, `check.py` proves them. `Ranch_house0..2.blend` and `Ranch_props.blend` are the results.
- `fbx/`, `tex/`: what the game takes. `import_ranch.py` brings them into `/Game/Pryors/Environments/Homes/Ranch` (inside the always-cook folder `Environments/Homes`). Normals are OpenGL and get their green flipped once. Vertex colour multiplies the texture. Concrete and plaster are the Town sheets of the game.

Imported and checked in Unreal Development on 26 December 2026. The nine shell meshes keep the original plan coordinates. Apply the plot offset once at placement (Y minus 4.91 m). The front wall at -2.30 m lands at -7.21 m. Props, lights, collision boxes and door pivots are already in plot coordinates. Keep the two garage tracks and their sections at their own pivots.

The FBX files and Blender sources include projected end faces for gutters, chimney, bunk posts and pendant fittings. The export audit checks all 91 FBX files, including distant levels. The original standalone generator still needs its archived atlas region definitions. Use the existing FBX files for reimport.

After importing the house and the shared Interiors assets, run `import_wood.py` in Unreal with rendering enabled. The five Ranch furniture materials sample the existing RanchParts stained wood strip (2.8 by 0.25 m, rows 868 to 960) and the original furniture sheets. Region masks preserve upholstery, hardware and paint. The original relief, wear and ambient occlusion stay in the shared UV layout. Only the Ranch furniture components bind these materials. No new texture, geometry, material slot or collision is required.

Run `python Tools/RunTest.py -n 1 -- Tests/ranch_passages.py` on a Development editor build for the shell offset, player capsule and door regression. The test seeds its own profile in output.
