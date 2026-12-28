# Installing

Only after the player approves the look of this weapon. The order not to open the game stays: the player opens it.

1. **Freeze.** Write the md5 of `uv.json` and `levels.npz` in the `HANDOFF.md`.
2. **Sources.** Copy to `Assets/Equipment/Weapons/<W>/Base/`: `<w>.py`, `paint.py`, `uv.json`, `levels.npz`, `final.blend`, `export/` and `textures/`. Leave out `bake/`, `src/`, `img/` and `unreal/`. Keep the HD and the old generations.
3. **Import:** `python S/weapon.py import <W>`, in the background. It works in the isolated project, sets the ranges of roughness and metal to 0 and 1 (the GR12 has others), connects the corner shade, imports the four levels without Nanite and reads everything back. Run it again after any change.
4. **Read the result** in the lines `WEAPON_READ`: triangles per level, Nanite off, box, one slot, no collision, screen sizes, 2048 sheets, compression, and green flipped only on the relief.
5. **Measure the fit** against the old weapon: support hand, grip, trigger, muzzle, top mount, magazine, charm. Search the code for the numbers of this weapon (`PryorsWeaponDesigns.h`, `PryorsReloadView.cpp`, `PryorsFpsRules.h`). Below 0.3 cm nothing changes. Above it, correct the mesh before the approval or ask.
6. **Place:** `python S/weapon.py place <W>`. It refuses while the project is open anywhere. Wait, and never close a process that is not yours. It keeps the present files in `O/backup/` when git does not have them.
7. **`HANDOFF.md`:** a new section with triangles per level, distances, what changed, what only the game confirms and how to go back. Mark the old import script as history: running it puts the HD weapon back.

Compile only if C++ changed, through `Docs/Rules/Bulk.md`.

## What went wrong before

- Unreal crashes when it imports over the old Nanite mesh. `weapon.py import` takes the old one out of the copy first.
- `T_<W>_RM` keeps its name because the store finish `M_TideFinish` looks for it.
- `-ExecutePythonScript` closes Unreal when the script returns, before any picture. The photographs use `-ExecCmds`.
- Git Bash turns `/Game/...` into a disk path. Give Unreal paths without the first slash.

## What the player checks

Collection menu up close, both hands, reload, attachments, store finish, and another weapon at 6, 15 and 40 m, where the level changes. Frame time is still not measured for any weapon.
