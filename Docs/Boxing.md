## Unarmed boxing

Press the current weapon slot again and let the holster gesture finish. Press Fire with free hands to jab. A second press 0.46 to 0.96 seconds after the jab throws a cross. Each punch requires its own press. The cross recovers in 0.58 seconds. Guard settles back to locomotion 1.65 seconds after the last accepted punch. Guard is a stance and does not absorb damage.

The server checks the first surface from chest height at 45% of the clip. Jab and cross reach 75 and 72 cm. Initial torso damage is 15 and 22, head damage 20 and 28. Existing protection and team rules apply. Attacking ends spawn protection. The [Quaternius clips](../Assets/Characters/Motion/README.md) keep the walking stride. The [ElevenLabs bank](../Assets/Shared/Audio/Knock/README.md) supplies the victim response and the 12 m spatial contact for other listeners.

### Network regression

Run from the root with the Development module built.

    python Tools/RunTest.py -n 3 -- powershell -NoProfile -ExecutionPolicy Bypass -File Tests/BoxingNet.ps1 -WithAudio -KeepLogs -Port 18291

On 27 December 2026 the TestZone server and both rendered clients loaded UnrealEditor-Pryors-9449.dll, SHA-256 53FC1AF87FB2D8EC59122DCAC3471F9FE68E1DF2F695FA0FEB8583617782B323. All three passed with no simulated lag. At 90 cm the two hits took health from 100 to 85 to 63. At 300 cm the third punch missed. Owner and observer measured three wrist excursions and two audio events each. Logs are local in output/boxing-net-031b577f6cab41cbba2436396050146b. This run covers torso contacts, guard, replication and audio dispatch. It does not assess subjective mix quality, full mesh collision, head hits, latency or performance.

### Client timing

The server owns hit timing. A new punch on a connected client catches up by at most 80 ms on receipt, then advances on local game time. Initial replication keeps the estimated age so joining during guard does not restart the strike.

A repeat in TestZone exposed a clock offset that skipped all three animations on one client. With the local playback clock, the isolated Development build passed on the server and both clients on 27 December 2026. Even with an initial offset of 1.463 s, both clients sampled 20, 25 and 20 frames of wrist motion, with two impacts and a silent miss. Logs are local in output/boxing-net-5e73cfcb9cea494ca2509bdb8838ca9e. Module SHA-256 3543971EF864A666BD168861A354C72813A3B34F591FFB15C850D4D00FF1D33E.
