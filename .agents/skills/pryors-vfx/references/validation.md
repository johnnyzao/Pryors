# Validation and handoff

Run commands from the directory containing Pryors.uproject. Follow the current project rules for registration, building, live sessions and output. A skill-only edit needs no game build.

## Any effect

1. Reproduce the event through normal play. Match the camera, light and event sequence across versions. Capture onset, peak, late residue and a clean frame after expiry. For a sustained source capture start, steady state, interruption and restart. Inspect native frames at gameplay size before zooming in.
2. Check missed contact, occlusion, first use after load, simultaneous emitters, a rapid burst, old slots reused, world reset and no further work when idle. Measure lifetime in game seconds under variable steps. Use fixed-step tests for reproducible simulation. Measure actual render cost separately.
3. For networked effects, test a real local trigger and a remote observer. Check origin, material, ordering, suppression and duplicate predictions. Match the authoritative facts. Local cosmetic randomness may differ. Test late join for persistent sources.
4. Save the command, module identity, scenario, logs and images under output. Distinguish an injected component test, a multicast check, a normal gameplay capture and player approval. A counter cannot prove the screen looks right.

## Natural bullet regression

Read Source/Pryors/Tests/PryorsNaturalImpactTest.cpp and the PryorsNaturalImpacts branch of Source/Pryors/Tests/PryorsWalkthrough.cpp. Check the build contains both tests. Use an available port for the network run. Each invocation below enters the shared queue.

```powershell
$probe = '.agents/skills/pryors-vfx/scripts/natural.py'
python Tools/RunTest.py -n 1 -- $probe run 4
python Tools/RunTest.py -n 1 -- $probe run 60
python Tools/RunTest.py -n 2 -- Tests/Walkthrough.ps1 -Scenario NaturalImpacts -Pair -Render -NoCapture -Port 19873
```

The local launcher uses Tests/pryors_editor.py with UE_ROOT or the local UE 5.9 location. Pass --engine with the engine installation folder to override it. Keep the two printed run directories. To check existing evidence offline, set $slow and $normal to those directories and run:

```powershell
python -B $probe check --pair $slow $normal
```

- The local probe injects ten profiles into the real contact pool, checks mapping and batch availability, requests a frame around 90 ms and checks cleanup at 3.5 game seconds. At 4 Hz the first sample falls on a coarser tick. Counts may differ. The script checks the command, probe records and PNG boundaries. Open each capture and inspect it. Pair checking establishes rate coverage only. Check both runs used the intended source revision.
- The paired scenario sends repeated impact events on the actual multicast. Require both peer verdicts and client observations 0 through 9. This checks delivery and active particles near the expected positions. It does not fire a weapon or prove each pixel matches across peers.
- For changes to classification, shoot actual town walls, paving and vehicle parts. Compare scenery glass with a car window and a lamp. Fire through two panes and observe the second contact. Check a miss and repeated shots at the same mark. Keep separate outcomes for unrelated scenarios. If Contacts fails before its first shot, inspect its fixed PortoGaia fixture and record the failure independently.
- For other families replace the injected cases, origin checks, expected lifetimes and peer assertions with those of the new event. Preserve Natural as a regression for shared code. Do not claim family coverage from the bullet probe alone.
