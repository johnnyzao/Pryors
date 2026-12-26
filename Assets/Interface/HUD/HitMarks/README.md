# Hit marks

`Dazed.png` is the approved persistent marker above a knocked player. It is a standalone transparent texture, not a strip. Import with `Tools/Series13/import_safe.py -DazedOnly` and check the visible teammate in the TestZone with `-PryorsDownPoseTest -DownHUD`.

Chosen by the player on 24 December 2026. They replace the elimination and shield break of [SafeBase](../SafeBase/README.md), which stays as history and still provides the bone and ceramic materials.

| File | Moment | Frames | Side in the HUD | Centre from the crosshair |
|---|---|---|---|---|
| KnockPunch.png | Knock: a boxing glove hits a balaclava and its eyes turn to X | 28 | 66 | 0, +102 |
| KillHole.png | Elimination: the red skull takes a hole and drains to bone | 42 | 84 | 0, +102 |
| ShieldShatter.png | Shield break: it cracks and bursts into five pieces | 32 | 58 | -39, -37 |

Cells are 256 px, eight per row, at 60 fps, with the fade painted in. Sizes are in the 960 x 540 HUD. Contact is frame 3, on the first beat of the [knock and kill cues](../../../Shared/Audio/KnockKill/README.md).

- One mark at a time under the crosshair. A kill replaces the knock and always finishes. A knock during a kill is only heard.
- The knock has no red: the runner is still alive. The glove keeps its bone colour and size.
- The damage number is a single total for 0.5 s. Armour paints its share of the digits blue from the foot up. There is no sum.

`python Assets/Interface/HUD/HitMarks/Source/marks.py` rebuilds the three files. `Tools/Series13/import_safe.py -EstouroOnly` imports them to /Game/Pryors/Art/Clay/HUD. The code is in PryorsHitFeedback.h and PryorsHUD.cpp. A new version needs new asset names, because an open game locks the asset it has loaded.

glove.png and mask.png were made with Z-Image Turbo (Apache 2.0).
