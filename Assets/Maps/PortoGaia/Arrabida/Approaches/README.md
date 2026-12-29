# Ponte da Arrábida approaches

Rebuild with Blender 4.5 in background mode using this folder's `build.py`.
Use the [main bridge](../README.md) pivot, FBX conversion, six material slots and
existing VTD and Poly Haven maps. No additional textures. Apply no scale to the actor.
Blender Y is the negative of game Y. After placement, local X ranges from −15.8
to 10 m, with Porto at −389 m and Gaia at +419 m along Y.

Let d be absolute Y in metres and S(t) = 3t² − 2t³ with t clamped to [0,1].
The roadway follows X = −5.8 S((d − 171.42)/158.58) and
Z = 45 + (target − 45) S((d − 171.42)/(end − 171.42)).
Porto uses end 386 and target 34.37, Gaia uses end 416 and target 37.75.
Each end has three more metres of level road for the buried overlap.
Railings, raised footways and divider taper over three metres to d = 383 or 413.
Pier centres and ground elevations are in PIERS. Footings extend two metres
below the surveyed terrain. Keep the quays and cable car corridor open.

The FBX has 31,008 triangles and 384 convex hulls. Reimport in Blender confirmed
27 continuous road sections on the Porto side and 30 on the Gaia side. Maximum
sampled deviation from the analytic profile was 1.3 cm on either axis.
The source reopened with 18 packed maps. Unreal retained 384 hulls, the six
material slots and the intended orientation.

## Street integration

Use Tools/porto_19_links.py for the open crossing in place of the protected
installer. Its place() owns the bridge, the removal of both end stops, the
approaches and the scenery on lots 260, 262, 88 and 90. Run before rebuilding
the street facades. Do not run the protected installer again over this version.
Only the central coordinator saves the shared map. Use verify(world) on reload.

In the isolated Development level the two placements and reload passed. The
lower street checks cover Reboleira, Ferreira Borges, Cândido dos Reis and
Choupelo. The junction checks cover Mouzinho da Silveira and General Torres.
Both cable lanes were sampled under the elevated roadway. This is a geometric
clearance check, not a cabin ride.

Run `python Tools/RunTest.py -n 1 -- Tests/arrabida_crossing.py` for an
isolated import and drive. Append `--main` to test the saved city without editing
it. The initial isolated trial in output/porto19-drive-y0bwbi55 passed all 83
checkpoints per direction on a nominal 834 m route using BayDrive at 60 Hz
with normal steering and throttle input. The test stops within 5.5 m of each
target. It does not measure multiplayer traffic or high-speed cornering.

The central save and reload passed in output/porto-central/batch-melhusxn/shared.log.
The same Development test on the main PortoGaia level passed all 83 checkpoints
in each direction. See output/porto19-drive-17lpzy6f/Gaia.log and Porto.log.
