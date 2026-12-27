# Symbols of the HUD and the map

> Read [PRYORS identity](README.md#icons) first. Item icons follow the [V3 recipe](../../Assets/Interface/Inventory/V3/README.md), not this page.

A symbol is a flat silhouette in one colour, with few and wide cuts, that reads at 16 px. On the HUD it is white. Before drawing one, check whether the same meaning already has a symbol and reuse it.

1. Start from the outline of the real object. Use a square board of 96 units.
2. Keep one colour. The silhouette carries the meaning, not an accent.
3. Compare at 16, 24 and 32 px over a dark scene, a bright scene and the map. Over the map, keep a dark protection behind it.
4. Show it to the player before it enters the game.

## Files in use

The game reads one atlas of 512 × 256 px with cells of 128 px. The order of the indices is fixed. The folder names are technical. These five drawings stay until they get an approved replacement and are not a model for new ones.

| Index | Motif | Dark background | Light background | Origin in pixels |
| --- | --- | --- | --- | --- |
| 0 | Bag | [SVG](../../Assets/Interface/HUD/HazeIcons/Cobalt/bag.svg) | [SVG](../../Assets/Interface/HUD/HazeIcons/Salt/bag.svg) | 0, 0 |
| 1 | Tidal GT | [SVG](../../Assets/Interface/HUD/HazeIcons/Cobalt/tide-gt.svg) | [SVG](../../Assets/Interface/HUD/HazeIcons/Salt/tide-gt.svg) | 128, 0 |
| 2 | Ferry | [SVG](../../Assets/Interface/HUD/HazeIcons/Cobalt/ferry.svg) | [SVG](../../Assets/Interface/HUD/HazeIcons/Salt/ferry.svg) | 256, 0 |
| 3 | Lighthouse | [SVG](../../Assets/Interface/HUD/HazeIcons/Cobalt/lighthouse.svg) | [SVG](../../Assets/Interface/HUD/HazeIcons/Salt/lighthouse.svg) | 384, 0 |
| 4 | Compass | [SVG](../../Assets/Interface/HUD/HazeIcons/Cobalt/compass.svg) | [SVG](../../Assets/Interface/HUD/HazeIcons/Salt/compass.svg) | 0, 128 |

## Generating and importing into Unreal 5.9

In the project root, run `node Tools/hud_haze_icons.cjs`. The [generator](../../Tools/hud_haze_icons.cjs) uses Node.js and `@resvg/resvg-js` 2.6.2, the same installation as the fitting room in `.artifacts/bruma-provador`. On a new machine, install it with `npm install --prefix .artifacts/bruma-provador --no-save @resvg/resvg-js@2.6.2`. The canonical SVGs are enough to repeat the generation.

With the path of UnrealEditor-Cmd.exe in `$editorCmd`, run the [importer](../../Tools/import_hud.py) in PowerShell.

```powershell
& $editorCmd (Resolve-Path Pryors.uproject).Path -run=pythonscript "-script=$((Resolve-Path Tools/import_hud.py).Path)" -BrumaIcons -NullRHI -NoLiveCoding -unattended
```

`Tools/import_hud.py` without options imports only `/Game/Pryors/Art/Clay/HUD/HazeIcons.HazeIcons`. The texture uses the UI group, icon compression, sRGB, no mipmaps and streaming disabled.
