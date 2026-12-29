# L1 / PortoGaia / Rua de Passos Manuel

The L1 residence is installed at runtime on each peer by PryorsL1::Build, through FTierTwoLayout at site 25 only on PortoGaia. River building 233 is already reserved. No edit to the shared level or to the ground batches is required. If the mesh is unavailable the runtime emits an error and retains the original townhouse. Keep sites 26 and 27 and Marina on their existing layouts.

## Source and placement

SM_PortoL1.fbx is the fitted source for import. The isolated furnished study is in output/porto-L1-build/final/L1.blend. Run export.py in that packed file only when rebuilding. The export removes the static desk, wardrobe, alarm and safe and their boxes. The shared replicated actors provide them in their original index order. The desk chair is moved to the side of the drawer, the wardrobe stands on the west bedroom wall and the small wall safe faces west from the east office wall. The books are fixed dressing. L1 does not change stock odds, tools, alert timings, progression or the master furniture kits.

The model is 24 × 20 m including the court and footpaths. The shell is 20 × 15 m. The floor is at (-29539.5, -70905.8, 4502) cm with yaw 154.080 degrees. The threshold centres in local centimetres are (0,-650) and (0,850). The finished floor and court share a datum 2 cm above terrain. The outer 50 cm taper to that terrain on all four edges. Do not shift the level or apply a second offset. Source and imported collision use 185 boxes and four sloped convex hulls. The site has no pavement-class face along the gate in the source samples. Keep street connections outside the reserved footprint under the map owner's control.

## Materials and verification

The project kits are Homes, Interiors, Watchmaker and Town. The court uses the existing bridge paving. The L1-only materials use existing maps and parameters. The compiled object is under /Game/Pryors/Environments/PortoL1. Use import_house.py through the Unreal Python commandlet and Tools/RunTest.py for a changed FBX only. It also runs the read-only Tests/porto_l1.py check. To check a saved mesh without importing, run that test directly with the same queued commandlet. It loads the three terrain layers, probes the ground, places a temporary shell and removes it without saving the level.

After the combined Development build run python -B Tools/RunTest.py -n 2 -- Tests/porto_l1_live.py --development --port 19253. The headless test checks the actual site on both peers, the four cache indices on the server, four opposing passes at 250 and 600 cm/s, and the two shoulders with and without aim. It does not open the containers, certify visual shading or measure GPU time. The delivery evidence is in output/porto-l1-live-u3x5u2rh and output/porto-L1-integration. The original source terrain audit is in output/porto-L1-build/graded.csv.
