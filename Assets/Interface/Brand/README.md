# PRYORS brand

The game changed its name from Pryors to PRYORS on 26 December 2026. The player approved study 04 the same day: dripping black blackletter on a cell wall, with a steel crowbar as the stroke of the Y. The player approved the final icon the same day, after asking for the dripping paint of the first logo back. Do not redraw the logo or the icon without a new approval.

The study, with its prompts and earlier rounds, is in `.runtime/previews/pryors-marca-01` to `pryors-marca-04`. The final icon is `b-forte.png` in `pryors-icone-05`, with its round version in `pryors-icone-06`. On Windows the player asked for a round icon and chose `1-osso` in `pryors-windows-01`, also on 26 December 2026.

| File | Use |
|---|---|
| `Icon.png` | Approved icon, on the broken wall |
| `IconWindows.png` | Round icon on plain bone with transparent corners. Source of every size of `Build/Windows/Application.ico` |
| `IconRound.png` | The same icon with room around the Y, for places that cut a circle, such as Discord |
| `LogoLight.png` | Logo with light letters, for dark backgrounds |
| `LogoDark.png` | Logo with black letters, for light backgrounds |
| `Wall.png` | The logo on the cell wall |
| `Installer.png` | Generated. Light logo at 960 px, for the installer window |

## Rebuild

After changing a source picture, run one command:

`python Tools/Menu/build_brand.py --all`

It writes the generated picture and `Build/Windows/Application.ico`, and builds a test installer in `output/pryors-nome/`. Without `--all` it stops at the pictures and the `.ico`.

The packaged game and the installer of a release take the new icon at their next build. The development window and the shortcuts read the `.ico` directly. Windows may show the old shortcut icon until its cache refreshes.

## Where the icon comes from

- Packaged game: Unreal Build Tool compiles `Build/Windows/Application.ico` into the executable, and the window uses that resource. The small launcher next to it gets the same file when the package is staged.
- Development window: it runs inside `UnrealEditor.exe`, so `Source/Pryors/Pryors.cpp` loads the same file when the game starts.

Do not put the icon or the logo on art of the old look, such as the drum, the gold coin or the navy and yellow pages. Those screens get a new design.

## Colours

Taken from the logo: ink `15, 13, 12`, bone `226, 220, 208`, steel `150, 146, 138`, dark steel `44, 41, 38`. The installer uses them.
