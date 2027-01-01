# Water in Porto and Marina

The [water direction](Identity/README.md#world) covers the daylight surface, shore foam and player contact. The city owns the ground, bridge piers and water height. Character movement owns swimming. The surface never changes collision, movement, damage, sound or network traffic.

## Surface and inputs

The world subsystem in `Source/Pryors/Visuals/PryorsWater.cpp` uses the existing single large cube with the wave material. Its upper face is at −5 cm in Porto and −170 cm in Marina. The other 25 small instances in Marina keep their materials. The subsystem leaves dedicated servers alone. It leaves the original material in place if the new asset is absent.

The surface is opaque and lit. World normals and roughness break up the existing scene reflections. The waves change the normal, not the height of the mesh. The flow bends with the quays and fades into the ocean beyond the mouth. The wind, swell and shorter ripples use different directions and frequencies. The two current samples alternate while the other one wraps. The surface uses the project's existing linear ground noise from `Assets/Environments/Street/Ground/tex/T_GroundNoise.png`.

The shared library has no field describing where these two maps intersect their water planes. `Tools/water_field.py` creates that data from the project terrain, shaped beach, ledges, bridge foundations and Marina land polygons. The linear 4096 × 4096 atlas covers 2,048 m per side. Red measures proximity in Porto about (0, 0), green in Marina about (−200, 1200) metres. Blue holds Porto's beach and reef revision. All channels are one at contact and zero six metres away. The material uses blue when the loaded Porto terrain has the extra sand and reef slots. A checkout without the beach generator preserves this channel from the stored atlas. Regenerate after changing these boundaries. Keep the two map centres in sync with `Tools/import_water.py`.

Porto levels tagged `PortoCoastRim` load `CoastRim/T_ShoreRim`. The red channel preserves the surveyed rim. Blue adds the intersections of the outer granite shelves at -0.05 m via `water_field.rim_field`. The land crossing and the green channel stay fixed. After promoting the atlas from the shore generator, call `import_water.build(rim=True)` in a rendering Unreal editor to refresh this mask alone. Check the original field with `Tests/water_shore.py` and the added contacts with `Tests/porto_coast.py`.

## Contact

Each client samples the visible characters in the world. The capsule must straddle the sheet and move horizontally or enter it at 15 cm/s or more. A new contact from the same player needs 28 hundredths of a second and half a metre of separation while the previous contact is active. Four material parameters store the positions in world metres, ages in seconds and strengths. Each packet expands at 1.35 m/s and fades by 1.4 seconds. The oldest eligible packet can be replaced under load. Removing a player stops new emission. A world change discards the pool.

## Rebuild and verification

1. Run `python -B Tools/water_field.py`, then `python -B Tests/water_shore.py` on Windows with the SDK installed. The latter rebuilds the available channels in memory, checks the stored pixels, samples the river and piers, and compiles the shader body as a standalone pixel shader.
2. Through the shared test queue, run `Tools/import_water.py` as an Unreal Python commandlet with `-AllowCommandletRendering -RenderOffscreen`. It writes only the shoreline texture and material under `/Game/Pryors/Environments/Water`. The material requires instanced mesh usage. Check the compilation result and the save marker in the log. This folder must be in the cook list.
3. Use `python -B Tools/RunTest.py -n 1 -- Tests/water_surface.py` to check the saved map geometry without writing either level.
4. After the shared Development build and material import, use `python -B Tools/RunTest.py -n 1 -- Tests/water_runtime.py`. Check the two captures per map and the logs. The command injects contacts into a separate material instance to verify pool behaviour. It does not prove a real swimmer or remote observer triggered the effect.
5. In a paired test, watch a player enter, swim, pause and leave. Check an observer on the quay and a player on the bridge. The latter must not emit rings. Verify the coastline, camera motion and reflection stability at player height, then compare frame time with the original surface along the same route.
