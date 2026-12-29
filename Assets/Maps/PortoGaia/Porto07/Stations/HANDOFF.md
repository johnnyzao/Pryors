# Gaia line terminals

Original static scenery. Run Blender 4.5.15 in background with build.py. The project reference photographs are the lower glazed station and open stair on OITAF page 11 and the upper folded terrace on page 12. The photographs supply no texture pixels. Both models are shortened to fit the line and use a raised platform to keep the shared cable height. No boarding or player transport.

Local origin is grade at plan centre. In the source the route leaves towards +X at Y ±2.65 m and Z 8 m. The floor is at 3.24 m, with 8.5 m clear width through the return. Check imported direction with Force Front X disabled. Keep UCX hulls from the base mesh only and disable automatic hull generation. The lower undercroft is clear at the origin with a 2.78 m soffit. The closed landing gate blocks boarding. The upper roof switchbacks are scenery, not an accessible route.

| Asset | Width along route × depth × height including foundations (m) | Triangles near / middle / far | Convex hulls |
|---|---|---|---|
| Lower | 17.96 × 11.917 × 9.56 | 21596 / 2400 / 1068 | 18 |
| Upper | 17.969 × 11.989 × 10.04 | 12472 / 1404 / 732 | 20 |

Blender uses packed originals and metre-based tile UVs. Concrete uses Poly Haven brushed_concrete CC0 1K from the KnollPolyHaven study at 2.8 m. Steel, Glass and Aluminium use the shared Dock07 lamp, glass and steel VTD 1K sets at 1, 1.6 and 1 m respectively. See the shared material catalogue for recipes. Base colour is sRGB, normal is OpenGL, linear ARM supplies roughness and metallic. No new texture set. The Unreal importer binds existing project materials independently. Check their colour, opacity, texture scale and shader response in the native scene.

Blender reimport checked bounds, UV presence, four material slots and object counts on all six FBXs. Native clearance, imported hulls, line motion, material substitutions, distance transitions and performance remain for the integrating session.
