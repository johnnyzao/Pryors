# Porto 23 stadium

The player approved a reduced 48 by 26 m stadium on 29 December 2026 with a curved roof, exposed steel structure, blue stands, open ends and an entrance plaza. This is a scenery landmark with a public exterior and closed glazed doors. No club marks, sponsors, branded graphics or playable items. The architecture reference is [Risco, Estádio do Dragão](https://www.risco.org/pt/projectos/estadio-do-dragao). No photographic pixels or outside models are included.

## Rebuild

- Run Blender 4.5 in background with build.py. The packed Stadium.blend contains each LOD at metric scale. Stadium.json.gz carries the triangle corners, UVs and simple collision to import_stadium.py. The project geometry pipeline follows Porto 22. Geometry and placement are specific to this stadium.
- Reuse the Town concrete maps at 3 m with a custom joint mask. Dock07 stone at 0.8 m, steel, lamp and navy at 1 m, ivory at 1.5 m and glass at 1.6 m use the existing PortoD2 surfaces. See the [library](../../../Shared/Materials/README.md) for recipes and licences. The pitch uses the project Pipas grass. No new texture set. The normal conversion is for Blender only on Town concrete.
- The model spans 26 m in local X and 48 m in Y. The origin is at plaza height. LODs contain 16804, 8308 and 2632 triangles. Eight surface slots. The 217 box shapes approximate the perimeter, stands and canopy. The stair rises in four 18 cm increments. The lower structure extends 2 m below the plaza to meet the slope.
- Run python -B Tests/porto23.py. Run the Unreal Python import through Tools/RunTest.py in Development. Tools/porto23.py stages a copy at /Game/Developers/PortoGaia_23 and tests the saved result. Run Tests/porto23_views.py through the same queue for in-game views and matched street measurements.

## Central integration

The centre is (470, -532, 45.04) m. Positive local Y follows normalized (0.19, 0.982). Keep only lots 215 and 216 out of the regenerated scenery and V3 batches. Call Tools/porto23.py place() on the loaded map and verify(world) after reopening. Do not copy the development map onto the shared map. The coordinator owns the shared save and fingerprint checks. Preserve the west approach, Jardim do Morro and all other groups.

## Isolated Development results

On 29 December 2026 the headless import reused the compiled M_CasaDaMusicaConcrete surface. Keep that package available even if lot 241 is regenerated. The mesh package is 949240 bytes. In output/porto23-native/stage.log the installer matched 132 facade instances and six original scenery instances. After reopening, no matching pieces remained. Entry floor samples, west capsule and wall trace passed. These checks cover the exterior only.

In output/porto23-views-qml11su6 the 1600 by 900 street comparison recorded 5.1566 to 5.2583 ms median frame time, 8.2607 to 14.0627 ms p95, 4.56635 to 4.4559 ms median GPU time and 261 to 286 median RHI draw calls. Concurrent workloads limit attribution. The captures use the native player and HUD. The isolated test does not certify the combined level.

## Shared installation

The central coordinator saved and reopened the main PortoGaia level on 29 December 2026. The shared log in output/porto-central/batch-ut_xciax records CENTRAL REOPEN PASS 23 and the plaza, approach, wall and replacement checks. The main level contained one Porto23_Stadium actor label at SHA-256 dc559ee2fc944badcfb5f27effced6360a583428f01e85d04113ccf9c2c0b1ed. The screenshots and performance timings above were captured on the isolated level before this combined save.
