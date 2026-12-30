# PRYORS network audit | Unreal follow-up, 29 December 2026

Network Engineering. Diagnostic scripts and logs only. No gameplay, profile service or source changes. Main 168349c80caeb9be870bde18838d7b39aa2eb27a with concurrent local work. Runtime identification takes precedence over Git. Five process launches confirmed the same root Development DLL SHA-256 2a786c08734eed969b954bfb7229594f2f005afd626ac8d691ecadf0cc7718c5 via Tests/pryors_editor.py and log configuration lines. Tests ran through Tools/RunTest.py --exclusive. No additional build requested.

## Demonstrated population and cost

One playable listen host plus three simultaneous remote game processes on one Windows machine in PortoGaia. Four players is the highest observed population. It is also the local test-process limit. The saturation point was not reached. No extrapolation to the configured 24 slots. Four bots or four controllers sharing one connection would not establish this result.

Development editor, NullRHI, 35 FPS cap, loopback, no injected delay, stationary dispersed spawn locations. One ascending series and one reconnect. Nominal 30 s at each population after 5 s settling. Retained only complete 175-frame host profiler captures within each interval with matching remote connection count throughout. The timer in trial.py overwrote its start variable. Discard its seconds, begin and CPU rates. Select windows from logged wall-clock ends with a conservative 9.9 s lookback from the first end. No claims based on process CPU or GameThreadTime. Use the independent native NetDriver metric instead. Engine/Source/Runtime/Engine/Private/NetDriver.cpp:6160–6167 reports ServerReplicateActorTimeMS in milliseconds. This measures actor replication only. Figures below use the mean, nearest-rank p95 and maximum across retained frames.

|Players|Frames|Host FPS|Replication mean / p95 / max ms per frame|Outgoing packets/s|Frame p95 / max ms|
|---|---:|---:|---|---:|---|
|2|700|31.99|0.449 / 0.586 / 0.972|31.99|32.08 / 41.67|
|3|875|35.00|0.661 / 0.940 / 1.389|69.59|28.58 / 28.86|
|4|875|32.07|0.840 / 1.139 / 1.845|96.07|32.02 / 41.45|
|4 after return|875|34.62|1.100 / 1.579 / 10.269|103.59|29.04 / 92.74|

Adjacent mean increases were 0.211 and 0.179 ms/frame. Four after return cost 0.260 ms/frame more than the first four, a larger difference than either increment. Position, elapsed time and scheduling changed. This does not isolate a causal reconnect penalty or a universal per-player slope. Maxima may be on different frames. No saturated connection or outgoing reliable queue growth recorded. Byte counters stayed zero despite nonzero packet counts. Bandwidth remains unknown. No packet loss or WAN tolerance claim.

Local evidence under output/audit-network/20261229-live-c382/ in 1798577606681230600/events.jsonl, host/Saved/Profiling/CSV under that folder, metrics.txt and queue.log. Run python -B analyse.py 1798577606681230600 from this folder to recompute. Ignore the bracketed process estimates in the original metrics. The CSV metadata row can look numeric, so the parser selects the first 175 data rows and checks connection count. All five logs were free of fatal, ensure and network failure markers in the final scan.

## Session and inventory

Stopped only the isolated guest process, left host and two guests running, waited for all three to observe three players, then reopened the guest with the same user directory. All four saw four again. Session player 257 returned as 260 at another location. Stack IDs 2896/2897 became 2911/2912, still 120 of kind 82 and 60 of kind 80. The other guests retained 2901/2902 and 2906/2907. Nine of nine structured comparisons matched the authority by ID, type, quantity and cell, including an observation during absence. Source/Pryors/Tests/HeistNetwork.inl exposes the authority bags and local packs. No evidence that this unauthenticated return restored the old objects. The isolated seed with plates and pills did not appear in the session. Tests/open_bay.py mask expected job 2 and timed out because the guest already had job 0. A separate input probe in action.log did not change ammunition. Neither is counted as a mutation pass.

QA cross-check on identical DLL, output/audit-qa/20261229-c382/garage-control.log and output/lugares-rede-shf7z8hd. Account recovered with fresh credentials in an empty user directory. Owner departure, same vehicle, uninterrupted driver and borrower return passed without injected latency or loss.

## Next acceptance gates

P0 no confirmed blocker in this sample. P1 gameplay and persistence should race a shared item, interrupt an acknowledged transfer and verify exactly one owner after authenticated return. P2 performance and network need distributed clients, budget agreement, dense simultaneous combat, driving and loot, repeated staggered joins and matched dedicated baselines. Step through 4, 8, 12, 16, 20 and 24, then bracket the first repeatable budget or consistency failure. Capture bytes with a verified per-connection source. P3 QA should reject invalid duration fields and require positive packet and byte control measurements before pricing bandwidth. P4 preserve scenario, module hashes, CPU and frame distributions and connection counts separately.

Proposed reusable checks for Tests/ and pryors-qa, subject to approval. Assert every sampled duration is close to its target, filter CSV metadata and verify expected connections on every included frame. Keep distinct assertions for admission, same account, durable inventory identity and unrelated guests. Require an actual inventory delta for a mutation pass. Retain all diagnostic evidence pending review.

## Independent follow-up | inventory mutations and authenticated return

A later root Development DLL was loaded on all six launches in this set. SHA-256 2ad810123c5f1e01ecc5ce130fd384fb7a72545457ac78ec86dbd97c8f042886. Do not mix this build with the earlier cost series. See inventory.log and python -B output/audit-network/20261229-live-c382/check.py for the offline acceptance check. No gameplay changes.

**Inventory mutation passed.** Tests/car_reload_network.py --lag 80, output/car-reload-net-8jjp80e_, both logs confirm PktLag 80. The parked vehicle fixture swaps driver and passenger. Four server checks and matching owner results. Each PX9-S moved 12 of 120 into the magazine with 108 remaining. Each KA-47 moved 30 of 360 with 330 remaining. This demonstrates ammunition conservation with simulated delay. It does not cover simultaneous looting or disconnect during transfer.

**Authenticated reconnect and durable close observed.** The isolated revisit.py extension of Tests/progress_visit.py used a disposable loopback account and local service. Practice left the profile alone. The same dedicated PortoGaia server recorded two separate verified admissions at 21:43:02 and 21:43:24 in output/visit110c4bb2552c/city.log. The same account returned after its first session closed. Both client stops resulted in cleared visiting state. Credits, carried inventory, weapons, weapon research and visit state matched between closes. No refused save, fatal or ensure marker. This does not demonstrate resumption before an old connection expires or durability of a newly acquired item. Keep local test credentials private.

**Raw assertion failed.** The diagnostic extension incorrectly required equality of weaponRevision across writes. Services/Guilds/src/progress.js:73 exposes p.stamp, and lines 156–174 assign a new stamp on profile writes. The recorded inequality is compatible with ordinary progress saves. check.py independently verified the original log against that contract. The original failing assertion is preserved. The PowerShell wrapper's exit status alone is not a verdict. QA proposal for Tests/progress_visit.py after approval: compare semantic fields separately, require the same account and a new confirmed visit, and verify an intentional nonempty transfer across the interruption. No fixes applied.

## Initial source review and historical baseline

This phase preceded the Unreal runs above. Read-only diagnosis of main 168349c80caeb9be870bde18838d7b39aa2eb27a plus local files. See worktree.txt and revision.csv for dirty paths and source SHA-256. The snapshot is not atomic across concurrent work. Paths below start at Source/Pryors unless given from root. No runtime certification, security review, changes to gameplay or build. Bulk showed ongoing Porto edits and a ready sound job during performance work. No new Unreal processes during this initial phase. Historical data is not evidence that the present DLL passed.

## Observed in source | high confidence

* Tools/Pryors.ps1:205–206,247–261,357–364 supports local listen PortoGaia, Alpha TestZone listen with four slots and local editor dedicated PortoGaia. Tests/RewindNet.ps1:24–32 uses an editor dedicated TestZone server plus two rendered clients. Standalone has no remote peer. Source contains game and editor targets, no separate Server target identified. Config/DefaultGame.ini:9 sets 24. No packaged dedicated or WAN capacity established.
* On foot, Gameplay/PryorsCharacter.cpp:320–329 submits direction to CharacterMovement. Gameplay/Equipment/PryorsCombat.cpp:438–447 branches between actor and inherited network receive. Gameplay/PryorsHideLocker.cpp:150–168 changes relevance and disables smoothing while locked, restoring exponential smoothing. Native saved moves, server correction and proxy interpolation are inferred from delegation to Unreal. No timing trace of that path. Core/PryorsGame.cpp:1199–1223 drives CityTick with frame delta. Neither actor update rates nor solver steps establish server FPS.
* Shot path, Gameplay/PryorsCharacter.cpp:1188–1204,1245–1314,1462–1470. Client sends look, shoulder, observed time and prediction ID by reliable ServerViewAttempt (Core/PryorsCharacter.h:626), updates local recoil, authority checks readiness and ammo, spends a round, traces and applies HitRunner. Equipment/PryorsRewind.h:8–23 under Gameplay limits age to 225 ms with estimate fallback. PryorsShot.cpp:137,219–263 samples historical bodies and vehicles. Gameplay/Equipment/PryorsCombat.cpp:270 applies damage. Visuals/Characters/PryorsRig.cpp:105 registers HP, :1304 handles RemotePulse on rendering peers. Core/PryorsCharacter.h:396 marks pulse unreliable. Lost transient events can coexist with correct health. A late observer needs current HP, not old pulses.
* Inventory, UI/PryorsFieldInventoryInput.cpp:793–811 → Core/PryorsConnection.h:295 reliable ServerFieldMove → Gameplay/PryorsFieldInventory.cpp:1922–1944 checks request, actor, mode and access, attempts move then swap and conditionally sends ClientFieldResult. Gameplay/PryorsCity.cpp:42–55 registers pack, equipment, pouch and external view on controller. Check each viewer's refreshed view separately from the owner's acknowledgement. Missions use explicit owner conditions in Gameplay/Heists/Missions/HeistMissions.cpp:563–567.
* Vehicles, Gameplay/Equipment/PryorsCombat.cpp:564–583 polls keys every eligible frame after 30 ms, host applies directly. Remote driver queues sequence then unreliable ServerRoadInput and ClientRoadAck (Core/PryorsCharacter.h:454–455). Gameplay/Vehicles/PryorsRoadPrediction.cpp:9–85 rejects older commands, captures state before applying held control, spaces replies by at least 29 ms and matches buffered commands. Lines 121–180 gate forecast and smooth corrections below 250 cm. History is bounded by 32 entries and 650 ms. PryorsCar.cpp:466–467 resets accepted sequence, :2229–2236 sets inputs, :1188–1197 neutralises stale controls after 420 ms and caps simulated delta at 150 ms. PryorsRoadStep.h:29 caps the inner step at 1/240 s. PryorsCar.cpp:151–156,240–250,1601–1606 enables post-physics tick, always-relevant movement at nominal 50 Hz and interpolates remote position with speed 20. A remote driver can request about 33.3 inputs/s at most in steady game time. This is a scheduling bound, not bytes or packets.
* Gameplay/PryorsFieldCache.cpp:127,178,255,264 uses 6000 cm culling and dormancy flushes. Gameplay/Heists/PryorsHouse.cpp:112–127,344 sleeps houses and boxes then flushes on changes. Gameplay/Heists/HouseInteraction.cpp:18,189 wakes box state. No blanket dormancy assumption. Compare first replication, mutations and relevance re-entry independently.
* Core/PryorsGame.cpp:1091–1169 waits for garage identity outside standalone and arena, checks duplicate account, scans for existing ownership before assignment and forces updates for driving arrival. Lines 1172–1196 notify vehicles, dismount, release case and squad, keep files and flush progress on logout. This is partial restoration logic. Arbitrary interrupted inventory, active heist and in-flight progress recovery remain unverified.

## Evidence and limits

The initial local evidence is under output/audit-network/20261229-c382/. surface.tsv records textual matches with hashes, not generated engine traffic. Server reliable/unreliable 68/4, client 23/4, multicast 6/15. Matches output/audit-c344/Networking.md (97 reliable of 120). Use the existing domain boundaries per output/architecture-c37f/Decision.md. No module split needed for measurement.

Reprocessed 29 named paired traces under output/roadPrediction21 with the project road parser, adapting the historical verdict prefix in memory. traces.csv has 28 accepted rows including retired models. Use comparison.csv in the original directory for render classification, especially root 75 ms files. Report.md there documents multiple builds, a detector revision and a separate failed first render. Do not assign the final DLL hash to all cases. These are same-machine events, one run per cell, not input-to-photon or measured ping.

| Case | Local / host / replicated turn ms | Local / host / replicated brake ms | ACK / replay peak | Peak correction / final gap cm |
|---|---|---|---|---|
| 7 headless 0 |141 / 142 / 141|63 / 79 / 96|56 / 1|23.18 / 0.49|
| 7 headless 150 each |158 / 328 / 547|78 / 248 / 388|61 / 9|16.01 / 0.26|
| 7 rendered 150 each |153 / 298 / 468|142 / 229 / 406|61 / 12|140.58 / 0.58|
| 8 stress 150 each |155 / 298 / 468|80 / 266 / 406|47 / 10|33.88 / 0.13|
| 9 stress 150 each |139 / 342 / 547|28 / 235 / 376|49 / 11|13.86 / 0.16|

Stress requests 35 ms variance and 3% loss per peer. For these two valid stress cases median / worst local turn 147 / 155 ms, replicated turn 507.5 / 547 ms and peak correction 23.87 / 33.88 cm. Different models, no repeated distribution. Rejected stress/m7_150.txt:9,19 despite two PASS markers. Host decel preceded client brake by 495.497 ms. This invalidates timing attribution, not proof of a vehicle fault. Rendered model 8 at 75 each peaked at 242.48 cm under contention and 138.34 cm in a separate run. Pre-smoothing distance is not a displayed jump. Current GarageCars in Gameplay/Vehicles/PryorsCar.h:236 lists 7–21. Only 7–10 overlap the historical headless matrix. Docs/Identity/Vehicles.md records 648 matching checks in 216 simultaneous three-seat rounds on module 21441380dd43bc8c371d672a0dfad6b286ba6961ccdbe683f98f6c3520fc81d0. Scripted seating, no boarding or new fleet guarantee.

## Priority and QA handoff | proposed gates, pending execution

P0 — No confirmed release blocker in reviewed evidence. Escalate reproducible permanent duplication, loss or session failure immediately. No claim of absence.

P1 — Network + gameplay + QA + progress sandbox. High confidence in lifecycle paths, unknown recovery outcome. Two clients race one revealed item, one moves out of range and jumps, disconnect winner before reply, then reconnect same profile. Repeat with seated driver and case holder. Join a third peer after a house mutation, leave and re-enter cache range at 59/61 m. Require single item ownership, no stale occupant, duplicate delivery or reset of unrelated activity, current container state and agreed persisted fields after settling. Record before/after IDs, server commit and all client views. Agree transient versus persisted fields with economy first. Use isolated local profiles only.

P2 — Vehicles + performance. Medium confidence risk. Repeat below with 7, both bikes, 18 and then all 15. Add driver swap, 450 and 700 ms input gaps, obstacle, airborne recovery and drift. Require both peer verdicts, ordered events, stale neutralisation and bounded replay, no old-driver control and convergence after rest. Flag corrections at or above 250 cm and compare frame stalls with a matched baseline. Preserve failures and separate rendered trials.

P2 — Combat + movement. Strafe through cover, change shoulder, fire before and after draw, switch during reload, enter and exit locker. Compare ammo, HP and hit ID across server, owner and observer. Require one debit per accepted shot, no damage on refusal, movement recovery after unlock and no historical pulse on join. Sweep across the rewind cap. Record correction distance and visible offset separately.

P2 — Capacity gate with performance owner. Unknown cost. On a quiet machine run dedicated + 1/2/3 clients separately from listen + 1/2/3 guests, identical map, bots, vehicles, build and FPS cap. Warm 30 s, capture 120 s five times per cell, alternating parked, convoy, dense loot and combat. Collect server game-thread and replication ms/frame, achieved tick, bytes in/out by actor and connection, RPC frequency, retransmits, pending reliable data and join spikes with engine network profiling. Report medians and p95 plus worst stalls. Compute adjacent delta of server bytes/s and CPU ms/s divided by added clients within each repeat. No comparable counters in reused reports. Global vehicle relevance suggests fan-out, not observed saturation. Require agreed tick and bandwidth budgets, stable queues and functional gates before capacity claims. More machines needed beyond four processes. No projection to 24.

P3 — Instrumentation. High confidence historical detector issue. Require input before deceleration on both peers, versioned logs, one DLL hash per peer and matching clocks. Inspect reliable backlog during inventory sweep and rapid fire before considering transport changes.

P4 — QA maintain a fleet and build coverage matrix. Keep editor, package, LAN and WAN separate. Security assessment remains with Security.

### Queued reproduction

After build coordination, verify Development module parity, free UDP and auxiliary ports and exclusive measurement time. Run sequentially from root. Road runner already wraps RunTest with two slots. Keep each output folder. Rewind uses three slots and rounds half the requested delay per peer. Road uses the full value per peer. Validate injection from both logs. These commands describe additional regression coverage beyond the measured cases above.

~~~powershell
$road = '.agents/skills/pryors-driving-tests/scripts/road.py'
python -B $road --run 7 8 9 18 --lag 0 75 150 --repeat 3 --port 19620
python -B $road --run all --lag 150 --stress --repeat 3 --port 19720
python -B $road --run 7 8 --lag 75 150 --render --repeat 3 --port 19920
python -B Tools/RunTest.py -n 3 -- Tests/RewindNet.ps1 -LagMs 200 -Port 17992 -KeepLogs
python -B Tools/RunTest.py -n 3 -- Tests/RewindNet.ps1 -LagMs 250 -Port 17992 -KeepLogs
python -B Tools/RunTest.py -n 3 -- Tests/car_reload_network.py --trio --corner --fleet --lag 80
~~~

These commands cover existing fixtures only. Lifecycle fault timing, observer samples and a matched cost series need coordinated fixtures or manual QA. No gameplay corrections authorised.
