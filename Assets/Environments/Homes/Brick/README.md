# Brick owner's house

Static mesh source for the owner's brick house on the street. The five aggregate meshes are assembled from the house placements awaiting player review and keep three FBX LODs each:

- `SM_Brick_Brick`
- `SM_Brick_Wall`
- `SM_Brick_Trim`
- `SM_Brick_Glass`
- `SM_Brick_Props`

`plan/build.json` records the source placements, triangle counts, bounds, materials and copied texture sources. The build currently covers 325 static placements including the open inner doors and the furniture behind interaction markers. Interactive beds, lockers, desk and safe are emitted into `BrickSet` in the generated C++ data; moving doors and the reused garage/workshop equipment stay separate.

## Rebuild the FBX and house data

From the Pryors root, run:

```powershell
& "$env:LOCALAPPDATA/Programs/Blender/4.5.15/blender.exe" -b --factory-startup --python-exit-code 1 -P Assets/Environments/Homes/Brick/build.py
python Assets/Environments/Homes/Brick/generate_fhome.py
```

The generated C++ initializer is `output/house-rescue-brick/BrickHome.inc`. It contains the walls and openings, rooms, roof, concrete routes, workshop, garage equipment, security data, interactive set and 328 static collision boxes. The plan already uses metres. Exclude door and garage frame envelopes so they cannot seal the opening. The wall segments provide jamb and window collision. Exterior boundary transitions split the shared garage wall so internal door openings retain `Out=0`. The gate start uses `Deep/2+10 m`.

The `BrickWalls` table in `Source/Pryors/Visuals/PryorsNeighbourhoodBrick.inl` was corrected by hand after generation. Keep that table and copy everything else from the generated file.

The build also exports `SM_Brick_Door` and `SM_Brick_Gate_Section1` to `4`, in the axes of the street doors. Vertex colour carries the paint of the office, kitchen and main bedroom.

## Import into Unreal

Import with the project Python plugin and the shared Unreal test queue. Use the full editor execution mode so the static mesh editor subsystem exists and material compilation has a renderer:

```powershell
$ue = 'E:\EpicGames\UE_5.9'
python Tools/RunTest.py -n 1 -- "$ue/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$PWD/Pryors.uproject" "-ExecutePythonScript=$PWD/Assets/Environments/Homes/Brick/import_brick.py" -RenderOffscreen -AllowCommandletRendering -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -ModelContextProtocolPort=19800 "-abslog=$PWD/output/house-rescue-brick/import.log"
```

The script imports the five meshes and their three LODs into `/Game/Pryors/Environments/Homes/Brick`, assigns house materials, sets LOD screen sizes, and checks triangle counts against the FBX manifest. It is safe to repeat after a failed import.

Collision is supplied through the generated `BrickSolids` data. Doors remain with the shared runtime doorway and gate system. Nothing in this folder changes `Source/`.
## Repairing the furniture batch

Use the Blender command above with `--props-only` after the script separator and set `BRICK_PROPS_ONLY=1` for the Unreal import process. This retains the current shell, materials, and hand-adjusted runtime layout. The props build uses the First home fixture helper for the sink and cartons, and Brick's own office timber for the exposed joinery. The three props LODs have 38,529 / 21,434 / 8,675 triangles and 13 slots. Validate with `python Tests/brick_passages.py`. The joint room views and night checks are under `output/brick26/fotos/final/home5`.
