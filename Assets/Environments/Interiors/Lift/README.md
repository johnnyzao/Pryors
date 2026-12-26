# Lift

Worked textures and more detail approved by the player on 25 December 2026; the first version of the same day, from `first/concept.png`, is kept in `first/`. Front wall 470 x 262 cm, cabin 302 x 293 cm. It stands at the back of the [large container](../LargeContainer/README.md), 265 cm behind its middle and 16 cm above the ground.

Imported in Unreal on 25 December 2026 as fifteen meshes `SM_Lift_*` in `/Game/Pryors/Environments/Interiors`: 1514 / 726 / 405 triangles near, mid and far. The shaft is `SM_LiftShaft_*`, a piece of 90 cm repeated (`final/poco`). `M_LiftProps` adds the light of the strips from `T_LiftLight` (`final/material.py`). Sheet `T_LiftProps`, 1024 x 2048, never streamed because the number is small on it. `M_LiftGlass` is the clear glass and `M_LiftGlow` shows the colour of the sheet as light.

Seen in photographs taken in the editor, not in the game. `APryorsLift` moves the doors and the cabin and draws the shaft, with plain boxes behind it against the sun and `M_LiftLine` ([line.py](line.py)) for its amber lines. `M_LiftNumber` is `M_LiftGlow` with a `Shift` along the sheet, for 0 and -1. Still missing: sounds. Movements in [CONTROL.md](final/CONTROL.md) and `final/prop.json`.
