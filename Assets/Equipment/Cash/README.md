# Cash bundle and pile

The approved PRYORS note held by a thin rubber band. The user chose it on 26 December 2026. It replaces the dollars with the orange paper band.

| Piece | Measurements | Mesh |
|---|---|---|
| `SM_CashStack` | 12.2 × 7.2 × 1.8 cm, base at zero | 324 triangles, simple collision |
| `SM_CashBrick` | five bundles, 12.4 × 7.3 × 9 cm | 204 triangles, no collision |

Both read `T_CashStack_BaseColor`, `_Normal` and `_RM`, 1024 each. Nanite is off. The note keeps its shape, so a bundle is shorter than the old 15 cm one. The band runs between the R and the Y so that the crowbar stays in sight.

## Reproduce

1. `python Assets/Equipment/Cash/textures.py` paints the maps from `Assets/Interface/Menu/Drum/T_Note.png`.
2. `blender -b --factory-startup --python-exit-code 1 -P Assets/Equipment/Cash/bundle.py` builds both pieces.
3. Run `import_cash.py` with UnrealEditor-Cmd `-run=pythonscript`, through `python Tools/RunTest.py -n 1 --`. It ends with `CASH_IMPORT PASS`.
4. `Assets/Interface/Inventory/Cash/render.py` draws the inventory pictures from the same bundle, at 1024. The game uses them at 512.

## Retired

`Cash.glb`, `finish_cash.py`, `../CashTable/sources/brick.py`, `../CashTable/SM_CashBrick.blend` and the `T_CashBrick` maps belong to the old dollars. Do not run those two scripts: they write over the new files.
