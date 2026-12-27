# Jeweller displays

Five assemblies for the TestZone jeweller. On open displays the portable support and its contents disappear as a single mesh after a successful transfer. The window bust awards a necklace. Opening a glazed counter switches its four pieces to the regular loot inventory. All five assemblies use existing inventory kinds. See [the working reference](../concept.png) and [the control sheet](CONTROL.md).

| Mesh under /Game/Pryors/Environments/LegendaryJeweller/Goods | Depth × width × height (cm) | Triangles near / middle / far |
| --- | --- | --- |
| SM_JewellerNecklace | 19.50 × 19.60 × 13.42 | 2000 / 890 / 448 |
| SM_JewellerRing | 9.30 × 9.80 × 8.53 | 892 / 388 / 276 |
| SM_JewellerDiamonds | 13.16 × 12.42 × 12.23 | 764 / 384 / 226 |
| SM_JewellerWatch | 13.00 × 13.00 × 11.42 | 1460 / 532 / 284 |
| SM_JewellerWindowBust | 20.88 × 34.44 × 45.98 | 2412 / 1206 / 612 |

## Placement

The origin is the centre of the bottom bounds. The front is −X in Blender and +X after importing the FBX. On model 12, use the same facing as the counter and place the four types of valuables at local Z 61.5 cm, where the velvet lies. Use X 0 and Y −51, −17, 17 and 51 cm. The tallest cased display reaches Z 74.92 cm, more than 19 cm below the glass. Keep the larger bust on a window plinth, top shelf or raised deck. The furniture and exterior glazing provide collision. Each loose piece has an independent interaction target. No extra physics body is needed on the contents.

One 1024 × 1024 opaque material across all five meshes, including the stones. Slightly enlarged dials and gems preserve recognition through the case. Each cut face of the diamonds uses a different mineral tone with real-time specular response. No refraction. Rolled wire and strand relief stand in for loose moving chain links. Ring shoulders and watch-band grooves use the normal map. The seconds dial and hands are stamped from a separate relief model. Their position is fixed.

## Rebuild

Everything is original project work. The gold uses the project's VibeTextureDesigner 0.1.0 brushed steel grain from [Dock 07](../../../Shared/Materials/Dock07/steel/) and the brass and velvet stock of [SteelProps](../../Shared/SteelProps/). The trimmings, embossed leather, lining, filigree and watch relief are specific to this sheet. See `surfaces.py` for the seeded recipe. No external geometry or Tripo operation.

From a working copy of this folder in the project, in PowerShell, with Blender 4.5 in PATH and Python with NumPy, Pillow and SciPy installed, run the following. Archive the new revision only after checking it.

```powershell
$goods = (Get-Location).Path
$root = (Get-Item $goods)
while (-not (Test-Path (Join-Path $root.FullName 'Pryors.uproject'))) { $root = $root.Parent }
$skills = Join-Path $root.FullName '.agents/skills'
blender -b --factory-startup --python-exit-code 1 -P "$goods/dial.py" -P "$skills/pryors-3d-assets/scripts/height.py" -- "$goods/dial-height" 0.04 0.04 504
python -B "$goods/surfaces.py"
blender -b --factory-startup --python-exit-code 1 -P "$goods/build.py"
$pieces = Get-ChildItem -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'prop.json') }
foreach ($piece in $pieces) { python -B "$skills/pryors-decor/scripts/check_prop.py" $piece.FullName }
$models = (Get-ChildItem -Recurse -Filter *.glb).FullName
foreach ($test in 'verify','validate-materials','detail') { python -B "$skills/pryors-3d-assets/scripts/$test.py" @models }
$env:PRYORS_PROP = $pieces.FullName -join ';'
```

With this variable and the tested folder, follow the [project import procedure](../../../../.agents/skills/pryors-decor/references/game.md) with one RunTest ticket. Creating the material requires `-RenderOffscreen`. The initial `-NullRHI` run imported the three textures but could not compile the material. The importer flips the normal map green channel once. The three levels use the same pivot, envelope and material. A later update to an already imported sheet needs a texture reimport because the shared importer reuses existing materials.

## Validation

Reopened all five packed Blender files and all fifteen GLBs. The geometry, floor, level, material and flicker checks passed. Khronos found zero errors and zero warnings. Every level met the density, normal relief, shade, gloss and colour checks. The technical comparisons for this run are in `output/legendary-jeweller/goods`. In `reopen.png` the rear chain sank into the fabric. The revised path around the collar is visible in `front.png`. The cushion is seated lower and the easel brace stays behind the board. `readback.png` checks the standalone GLBs on a dark background with and without the material and at both lighter levels.

The TestZone import on 27 December 2026 confirmed all five triangle sets, sizes and materials in the project. The run log is `output/legendary-jeweller/visit-20261227-183652/goods.log`. It recorded five import passes, with no material compilation or fallback warning for these assets. The separate shelf check in `output/legendary-jeweller/goods/fit.json` found a supporting surface at each of 22 placements against every level of the shop model.

The first successful Development visit reported eight goods in four closed cases and the transfer of one ring. The stock disappeared when the case opened. `tray.png` shows the watch and onyx ring through the counter. `reverse.png` shows the six front stands from behind. In that run the separate shop glazing fell back to the default material on the building, hiding the street view and the wall cabinets. Recheck those views after the building fix. Player approval, frame cost and packaged-game coverage remain separate.
