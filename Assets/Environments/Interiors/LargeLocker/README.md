# Large metal locker

The player approved the enlarged model on 26 December 2026 and requested a clearer texture. This is a separate hiding place for one player. The [original locker](../Locker/README.md) and its shared material remain unchanged.

Width × depth × height is 100 × 90 × 210 cm including handle. Floor-centred origin, front +X in Unreal, −X in Blender. The threshold is 4 cm high. The opening is 94.5 × 204 cm. The empty shell has no shelf or rail. Door pivot in UE centimetres (42.1, −46.7, 105), yaw −98°. Leave room in front for the 93.4 cm leaf.

| Asset under /Game/Pryors/Environments/Interiors | Triangles near / middle / far | Collision boxes |
|---|---|---|
| SM_LargeLocker | 150 / 50 / 42 | 1 |
| SM_LargeLocker_Body | 38 / 26 / 26 | 5 |
| SM_LargeLocker_Door | 112 / 24 / 16 | 1 |

All three use M_LargeLocker. UE 5.9 import verified the bounds, triangle counts, material slots, three levels and texture settings. This check covers the assets. The game owner tests placement, player fit, interactions and multiplayer separately. Frame cost and packaged build have not been measured here.

From final/ run python textures.py, then Blender 4.5 in the background with build.py. Open LargeLocker.blend in background mode with the decoration skill's export_prop.py. Follow the [import procedure](../../../../.agents/skills/pryors-decor/references/game.md) with PRYORS_PROP set to the absolute final/ directory. The importer keeps existing materials, so changes to the maps require an explicit texture reimport. See [visual controls and sources](final/CONTROL.md).

## House D in TestZone

The normal TestZone spawns one APryorsHideLocker beside the kitchen in House D, next to the pharmacy. Local position (2360, 1120, 0) cm from the block origin, yaw 180°. It is separate from loot furniture. The admin catalogue offers the mesh for inspection.

Hold Interact for 0.28 s to hide or Reload for one second to check. Release early to cancel. Press Interact inside to leave. A check releases the occupant if there is a safe position. The server checks clearance against both the world and nearby players, even when practice pawns ignore one another. The hidden player can orbit an exterior camera anchor with the mouse. The arm is 165 cm long and sweeps a 13 cm sphere. Pitch is limited to -55 through +38 degrees. The orbit becomes the aiming direction on exit. Entry and exit each take 0.45 s. Entry includes a 0.135 s approach and a 0.315 s door cycle. The weapon starts coming up 0.20 s before control returns. A held fire binding resumes through the normal weapon checks at release from the locker. Opening takes 0.20 s. On entry the door swings shut in the last 0.095 s. Exit and check retain the 0.76 s door cycle. The existing locomotion rig uses the path velocity through a centred threshold. The right arm and fingers follow the exterior pull as the player opens the door to enter. The door closes independently behind the player on exit. The player chose [Direto](../../../Shared/Audio/Locker/README.md), two independent spatial cues with gain 0.14 out to 5 m and silence from 14 m.

Regression test: python Tools/RunTest.py -n 2 -- Tests/hide_locker.py --development --port 19263. Local listen server and one remote client. Both instances render with audio. The test samples the passage, door angle, mouse orbit and playback dispatch for both network roles. Check cancellation, replicated concealment and collision, occupancy refusal, release with the primary exit blocked, reuse, voluntary exit and an empty check. This does not measure internet latency, disconnect recovery or frame cost.
