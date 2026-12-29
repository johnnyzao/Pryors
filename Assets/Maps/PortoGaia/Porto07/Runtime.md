# Gaia cable car runtime

The runtime owner maintains Source/Pryors/Visuals/PryorsCable* and Tests/GaiaLine.cpp. Porto 07 owns FBX, PBR materials, the importer and native capture. Central owns shared map writes. Use only one reserved test copy for the line and film together, respecting the central queue. No second placement script is needed.

## Integration contract

The C++ integration is ready for an isolated Development build with -GaiaCableTest on PortoGaia. No map save is required. Required meshes under /Game/Pryors/Environments/Porto07/ are SM_Cabin, SM_Lower, SM_Upper, SM_Shaft and SM_Crosshead. No prototype is spawned when packages are missing.

- Use metres below, Unreal centimetres on import. X follows the climb, Y crosses the line and Z points up. Cabin yaw follows travel.
- Cabin origin is at the cable grip (path height +4), bottom at -3.88 relative to grip. Lane offsets are +/-2.65. Keep the 2.65 m turnaround clear inside both stations.
- Station pivots are at path height -4. The lower station faces along +X and the upper along -X. The lower pier meets the quay at Z 4. The 10 m mast scales from the traced ground up to each crosshead at cable level.
- The provisional lower pivot is near (-530.8,170.5,4), upper (-124,326,37.7), heading 0.365 radians. Support distances along the plan are 117.6, 301.35 and 404.25 m. Preserve the western pedestrian connection at X -148, Y 317 to 321. The upper station is inside the garden reservation. Test after the garden replaces lot 468, whose roof intersects the cabin path. Confirm the footprint with 01 and central before enabling normal play.

## Verification

The native path test samples the full 632 s cycle at 60 Hz. Each leg takes 300 seconds. The fitted route measures 441.03 m with 5.30 m minimum centre spacing. Confirm PRYORS_GAIA_LINE cars=20 stations=2, all three PRYORS_GAIA_SUPPORT ground hits, station clearance and cabin movement in Unreal. Check roads, roofs, bridge, stairs, access and collision on the actual map. Check time sync on two clients. The standalone test does not cover these checks.

## Native verification

The shared level was saved and reopened with the GaiaCableReady actor tag on Porto01_Ground (output/porto-central/batch-melhusxn/shared.json). Older maps without it do not spawn the line. The Development launch on /Game/Pryors/Maps/PortoGaia without the editor override reported 20 cabins, two stations and three ground hits at base elevations 4.69, 21.12 and 32.25 m. See output/porto07/combined01/combinedB/game.log.

On the combined trial, the near, far, quay and high shots each passed 180 frames. The swept cabin body hit no external blocking geometry. This test excludes the line's own actor. It does not measure overhead clearance for every moving aircraft or verify two-client synchronisation.

The 1600 by 900 timing runs used 720 samples each. Upper-station median frame time reached 282.34 ms on the trial and 248.80 ms on the main level under concurrent load. Reversing the trial order gave 6.31 ms enabled and 6.34 ms disabled in that view. Near and mid views measured 9.61 vs 6.92 ms and 11.63 vs 5.54 ms in the repeat. These runs do not establish an isolated GPU cost. Keep the performance result open pending an uncontended comparison.
