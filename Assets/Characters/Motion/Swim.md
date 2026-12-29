# Surface swimming

The player selected both Quaternius Universal Animation Library Standard takes
on 28 December 2026. Source asset [UAL1_Standard.fbx](https://github.com/IAFahim/humanoid-clips/blob/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24/com.humanoid.clips/Models/UAL1_Standard.fbx)
under [CC0](https://github.com/IAFahim/humanoid-clips/blob/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24/LICENSE.md).
The source file digest and revision are in `SwimSource.json`.

| Take | Action | Original at 30 Hz | Bank at 60 Hz |
| --- | --- | --- | --- |
| Swim_Idle_Loop | Tread water | Frames 1–101 | 201 samples |
| Swim_Fwd_Loop | Forward stroke | Frames 1–41 | 81 samples |

Both ranges include the repeated end pose. The player movement component
owns travel. The motion bank only moves the body relative to the capsule.
Its water surface is 147 cm above the mesh origin, with 92 cm from the mesh
origin to the capsule centre and 55 cm of immersion above that centre.

## Rebuild

Run from the root with NumPy and SciPy installed.

```powershell
python -B Tools/Atelier/BakeSwim.py
python -B Tools/Atelier/BakeSwim.py --check
```

The first command writes identical `Swim.bin` copies here and under
`Content/Pryors/Motion`. The second compares them without writing.
Use `--output output/<run>/trial.bin` for an isolated bake.
The clock, pelvis and all 25 parent-space quaternion tracks follow the
Gesture 11 layout. The SWIM version 1 bank has four clips in order of body
(0 Raven, 1 Hush) then action (0 tread, 1 forward). Both identifiers
are signed 32-bit integers before duration and frame count.

The original 30 Hz samples were extracted with Blender 4.5.15. To refresh
them from the pinned FBX in the animation skill's local catalogue, run

```powershell
blender --background --factory-startup --python-exit-code 1 --python Tools/Atelier/BakeSwimSource.py
```

`SwimJoints.json` records the component-space bind positions in centimetres
of SK_Model_F and SK_Model_M from the locomotion exports, rounded to five
decimal places. The shared driver uses SK_Model_F axes and lengths. Use
that spine to register both mouths to the water surface. A change to either
skeleton requires exporting its bind positions again. Both clips are
already fitted to the driver. Do not convert them again.

Check both bodies at full weight and during transitions. In particular,
watch the fingers on the glide, the palms passing outside the knees,
the mouth at the waterline and the passage from the last sample to the
first. Keep the 1.2 cm tolerance and check the equipped and unarmed entries
and exits in Unreal.
