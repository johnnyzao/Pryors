# Terminal

The handheld Terminal, its plug and its cable, used by the hack gesture at the gate device (`PryorsHackGesture.cpp`). Gesture and model approved by the player on 25 December 2026: do not change unasked. Copied from `output/bairro/portao/gesto/terminal`, which stays out of Git.

| Mesh | Triangles near / mid / far | Use |
|---|---|---|
| `SM_Terminal` | 368 / 184 / 88 | in the left hand |
| `SM_Terminal_Plug` | 56 / 28 / 12 | on the side of the Terminal, in the right hand or in the socket |
| `SM_Terminal_Cable` | 336 / 120 / 48 | straight tube, 10 cm along X, bent by the game as one spline mesh |

One sheet of 1024 for the Terminal and the plug: base colour, ORM, glow and an OpenGL normal, whose green is flipped by the import. `Level` in `M_Terminal` is the strength of the glow. No collision, no Nanite, no shadow, visible only during the gesture.

Axes in Unreal, cm: the origin of the Terminal is its middle, with the screen at +Y. The origin of the plug is 4.2 cm before its tip, with Z from the tip to the hand. **Do not move them**: the grips were solved on them.

## Rebuild

```powershell
blender -b terminal.blend -P lods.py
blender -b --factory-startup -P cable.py
node Tools/Atelier/BakeHack.mjs
```

`make.py` built `terminal.blend` from the approved drawing. The header of `import_terminal.py` has the import command.
