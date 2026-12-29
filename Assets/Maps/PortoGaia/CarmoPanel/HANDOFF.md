# Carmo ceramic panel

## Scope and reference

One removable wall finish for the church on Rua dos Clérigos, Porto, scenery lot 237. The church team owns the shell, wall collision, openings and ground. The panel attaches to its Porto13_CarmoPanel marker. Never install on the old scenery shell. The isolated test uses a separate support in PortoGaia_Carmo30. Only the central installer may save the combined PortoGaia map.

The player chose [Otourly, 12. Igreja do Carmo (Porto), 29 September 2010](https://commons.wikimedia.org/wiki/File:12._Igreja_do_Carmo_(Porto).JPG) as a visual reference. The photograph shows pale glazed squares, blue garlands, clouds, a veiled figure with a child, a friar and curved stonework. No photograph pixels were imported. Painting.png is a new image generated with the built-in image tool on 29 December 2026 using [the archived prompt](Prompt.txt). The commissioned composition omits the Latin inscription and extends the scene with a riverside landscape. Its painted drapery, garlands and cloud masses carry the visual detail. The earlier rule-giving composition stays outside production. Compare under daylight with the approved [Porto V3 street](../River/Facades/Street.png), keeping restrained blue, neutral granite and clear circulation.

## Construction

Run from the root with Blender 4.5.15 LTS.

    blender -b --factory-startup --threads 2 --python-exit-code 1 -P Assets/Maps/PortoGaia/CarmoPanel/build.py

The editable CarmoPanel.blend packs six images. The process reopens it and reimports SM_CarmoPanel.fbx to check both UV layers, material order and triangle count. Dimensions are 14.88 m across by 7.68 m high. The stone projects 12 cm and the glaze 3.8 cm from the wall. The pivot sits at the bottom centre on the rear plane. Blender -Y becomes Unreal +Y, X runs to the viewer's right and Z is up. The back is open against the supporting wall. Do not mount it as a freestanding object. The stone profile has mitred corners, a projecting lip, recessed fillets and an inner bevel.

This single static instance has 114 triangles and two sections. The two central triangles cover 96 by 48 ceramic pieces at 15 cm pitch, or 4,608 apparent tiles. The assembly requires no per-tile objects, ticks, custom collision or independent shadow geometry. The supporting wall supplies collision. Keep both channels when importing. Do not let lightmap generation overwrite UV1.

## Materials

* CarmoCeramic uses UV0 for T_Carmo_BC.png, sRGB, 2048 by 1024, converted in Blender from the original 1774 by 887 artwork to allow standard mipmaps. The unique painting cannot use a repeating floral print. No new repeating maps were needed.
* UV1 spans 12 by 6 repeats of the [pharmacy ceramic](../../../Environments/Pharmacy/surfaces/README.md). The Blender bake and VibeTextureDesigner 0.1.0 recipe at cd2ed2f supply 1.2 m by 1.2 m relief, 2.8 mm mortar, 2.1 mm bevels, glaze roughness variation and local joint deposits. Use the existing /Game/Pryors/Environments/Pharmacy/azulejo_normal and azulejo_orm, 1024 square each. The normal was flipped to DirectX once in import_pharmacy.py. The Blender file uses the original OpenGL input. ORM is linear occlusion, roughness and metallic. Separate grout from the painted glaze with the roughness channel in the engine, where the metric UV gives the narrow joints adequate resolution.
* CarmoGranite uses the project Dock07/stone procedural granite at 0.8 m. The Blender file links the [shared maps](../../../Shared/Materials/Dock07/stone/). The engine uses /Game/Pryors/Art/Town/PortoV3/M_PortoGranite with world projection and the facade mortar treatment. It requires no additional granite textures.

## Verification

The Blender source reopened with six packed images and the FBX round trip returned 114 triangles, two UV channels and the expected two slots. Native validation and permanent installation are independent steps. Check close, grazing and opposite-pavement views, collisions, route clearance, texture substitution diagnostics and frame timing in Development before approving the installation.

### Isolated Development run, 29 December 2026

The trial level reopened with one support and one panel. Unreal reported 114 triangles and local bounds from (-744, 0, 0) to (744, 12, 768) cm. The support blocked a ray. Three 17 m capsule sweeps (40 cm radius, 90 cm half-height) passed at 65, 135 and 205 cm off the support. No material substitution or shader failure appeared in either view. The open grid, drapery and glaze are visible at 1.5 m. The outer line and stone reveal remain legible across the street. The temporary support stands in front of a V3 shell with windows still visible above it. This is not the final church.

Development module SHA-256 9a659a96c525ada5b24bff7e7d270e47687ac63776418c99d9b3892a5ee3e6d7. Third person, 1920 × 1080 offscreen, streaming pool 384 MB, 60 FPS cap, parallel test queue. CSV samples cover the entire scene after warm-up. They do not measure the incremental cost of the assembly.

| Local evidence in output/ | Frames | Median frame (ms) | P95 (ms) | Median GPU (ms) | Median RHI draws |
|---|---:|---:|---:|---:|---:|
| carmo30-native-z_wc09ty/Street.png | 275 | 16.82 | 30.14 | 5.52 | 251 |
| carmo30-Near-v6e0kkiq/Near.png | 272 | 16.96 | 30.28 | 5.65 | 243 |

The first run saved the street view and the timing sample before its camera-change request failed. The remaining views each use a fresh launch with the camera position set at startup. The temporary level name does not pass the PortoGaia suffix check in PryorsMaps. Recheck the combined church, loaded city systems, wall collision, pedestrians and traffic in the main map on central integration.

### Combined church trial

The paired staging level /Game/Pryors/Maps/Porto13/PortoGaia shows the same panel correctly seated between granite pilasters below the cornice. It leaves the side openings unobstructed. See output/carmo13-wall-didhho0w/wall.png and output/carmo13-street-mg50c9d0/street.png. This is separate from the shared main map. At 1600 by 900, the final 120 samples of the 240-frame startup profiles give median frame times of 16.94 ms on the wall and 16.72 ms from the street, median GPU times of 4.43 and 4.25 ms, and median RHI draws of 302 and 624. Each log includes 24 unrelated material diagnostics. None names Carmo or PortoGranite.
