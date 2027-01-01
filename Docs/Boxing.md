## Unarmed boxing

Press the current weapon slot again and let the holster gesture finish. Press Fire with free hands to jab. A second press 0.46 to 0.96 seconds after the jab throws a cross. Each punch requires its own press. The cross recovers in 0.58 seconds. Guard settles back to locomotion 1.65 seconds after the last accepted punch. Guard is a stance and does not absorb damage.

On foot, movement capsules block one another. If the forward punch finds no surface, the server checks the shoulder sight line for a nearby character and traces again from the chest toward that contact. The server checks the first surface from chest height at 45% of the clip. Both strikes reach 140 cm and deal 15 body or 18 head damage. Aim down to hit a knocked opponent. A hit removes knock health directly. Existing protection and team rules apply. Attacking ends spawn protection. The [Quaternius clips](../Assets/Characters/Motion/README.md) keep the walking stride. The [ElevenLabs bank](../Assets/Shared/Audio/Knock/README.md) supplies the victim response and the 12 m spatial contact for other listeners.

### Network regression

Run from the root with the Development module built.

    python Tools/RunTest.py -n 3 -- powershell -NoProfile -ExecutionPolicy Bypass -File Tests/BoxingNet.ps1 -WithAudio -KeepLogs -Port 18291

On 27 December 2026 the TestZone server and both rendered clients loaded UnrealEditor-Pryors-9449.dll, SHA-256 53FC1AF87FB2D8EC59122DCAC3471F9FE68E1DF2F695FA0FEB8583617782B323. All three passed with no simulated lag. At 90 cm the two hits took health from 100 to 85 to 63. At 300 cm the third punch missed. Owner and observer measured three wrist excursions and two audio events each. Logs are local in output/boxing-net-031b577f6cab41cbba2436396050146b. This run covers torso contacts, guard, replication and audio dispatch. It does not assess subjective mix quality, full mesh collision, head hits, latency or performance.

### Client timing

The server owns hit timing. A new punch on a connected client catches up by at most 80 ms on receipt, then advances on local game time. Initial replication keeps the estimated age so joining during guard does not restart the strike.

A repeat in TestZone exposed a clock offset that skipped all three animations on one client. With the local playback clock, the isolated Development build passed on the server and both clients on 27 December 2026. Even with an initial offset of 1.463 s, both clients sampled 20, 25 and 20 frames of wrist motion, with two impacts and a silent miss. Logs are local in output/boxing-net-5e73cfcb9cea494ca2509bdb8838ca9e. Module SHA-256 3543971EF864A666BD168861A354C72813A3B34F591FFB15C850D4D00FF1D33E.

### Close contact regression, 28 December 2026

The root Development run in `output/boxing-net-cc658c57425b4484af5ed82ed4e99320` passed on the dedicated server and two rendered clients with no added latency. The movement sweep stopped after 10 cm from 90 cm apart. The lens retained clearance on both shoulders at both zoom endpoints. Two body hits took health from 100 to 85 to 70, the 3 m attempt missed, and a downward punch removed 15 knock health independently of bleeding. This checks lens geometry, not rendered facial clipping. Head damage and the off-axis correction were not measured separately. Module SHA-256 A6BA20FB70E19C0E1FBC5776744B172E62209C9058D577860403307D4987A483.

## Armed weapon strike

Press **F** (`Strike` / `Weapon strike`, default **F**, shareable only with `Siren` in police cars; remappable with primary and secondary keys in Settings beside Fire/Aim/Reload). One press performs one strike; holding does not repeat. With empty hands, the same key throws the unarmed punch (`ServerPunch`), unchanged.

- **Phases (`Source/Pryors/Gameplay/Equipment/PryorsWeaponStrike.h`):** contact at **0.30 s**, hands back on the normal hold by **0.75 s**, next strike possible at **0.85 s**.
- **Movement & state rules:** works standing, walking, running, crouched and on both shoulders. Starting a strike leaves sprint without pulling or lunging the body forward. Refused in the air, seated, swimming, knocked, in a locker, carrying a case, using a consumable or utility, reviving, unlocking, looting hands, drawing/stowing, trading/inventory, or where combat is disallowed (peaceful lobby, arena protection, fight rings).
- **Aim, reload and trigger.** The server blocks sprint and aim until the hands return. Restore held aim after completion, refusal or interruption when aiming is still possible. Interrupt eligible shell reloads with `CancelReload` and keep loaded shells. Refuse other reloads. The strike spends no ammunition. If the owner sends a queued shot before server recovery ends, retain one press and check the weapon, slot and firing rules again at release.
- **Server hit and damage.** At contact the shoulder crosshair chooses the intended character and damage zone. Check reach (150 cm) and cover from the chest. The angle of the camera relative to the chest does not veto a direct hit. Walls and glass block the path. An intervening character takes the blow. Only the intended character can take head damage, and only when the dot saw the head. Legs alone count only on knocked characters. For a crouched character a line through the legs must reach the trunk. Without a direct target, sweep a 20 cm radius along the view from the chest within 45 degrees in 3D for body damage only. Hit at most one character. Deals **25** body or **35** head damage through `HitRunner` with the same armour, team, knocked, spawn protection, kill feed and `Knock_Damage_A/B/C` audio rules as the punch. The swing itself stays silent (no approved swing/cloth sound fits). Display glass, loot and doors are unaffected.
- **Gesture & replication:** shares `Content/Pryors/Motion/Strike.bin` and the loader/pose code in `Source/Pryors/Visuals/Characters/PryorsSmash.cpp` (aim 0 standing, aim 1 crouched, no step toward glass, spine pitch lean within aiming limits, recorded hips only at rest). Owning clients predict immediately and blend out cleanly on server refusal (`ClientWeaponStrikeRefused`); observers replicate `WeaponStrikeStamp` with short catch-up (<= 80 ms) and no late-joiner replay.

### Armed strike regressions

The offline pose test requires all 48 cases in `Tests/Fixtures/Motion/pistol_baseline.npz`. It includes changes of pace and posture during long-gun strikes, a crouched leg cycle and a three-dimensional check of the support hand in weapon space. Keep the approved glass regression separate.

    python Tests/weapon_strike_pose.py
    python Tools/RunTest.py -n 1 -- Tests/weapon_strike_rules.py
    python Tools/RunTest.py -n 3 -- powershell -NoProfile -ExecutionPolicy Bypass -File Tests/WeaponStrikeNet.ps1 -WithAudio -Port 18294
    python Tools/RunTest.py -n 3 -- powershell -NoProfile -ExecutionPolicy Bypass -File Tests/WeaponStrikeNet.ps1 -LagMs 80 -WithAudio -Port 18296
