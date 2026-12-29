# Body of ink

Materials of the noclip effect chosen on 29 December 2026, and the see-through preview of the admin editor. The code is `Source/Pryors/Visuals/PryorsInkBody.cpp`.

- `noise.hlsl` goes before each of the others. `cover.hlsl` is the ink running down the body, `melt.hlsl` the body melting (offset in centimetres), `skin.hlsl` the wet surface and `puddle.hlsl` the ink on the ground.
- `M_BodyInk` takes `T` (0 body, 1 puddle), `Tall` in metres and `Feet`. `M_InkPuddle` takes `Amount`, `Dry` and `Seed`.
- `SM_InkDrop.obj` is an own sphere of 80 triangles, 1 cm in radius.

`import_assets.py` runs inside the Unreal editor and writes to `/Game/Pryors/Effects/Ink`:

```
python Tools/RunTest.py -n 1 -- UnrealEditor-Cmd.exe Pryors.uproject -ExecutePythonScript=<full path>/import_assets.py -RenderOffscreen -unattended
```
