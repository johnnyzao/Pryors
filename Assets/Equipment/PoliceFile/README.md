# Police file

The folder a player steals from the Police Station (`Docs/Wipe.md`), proposal 2 "Retrato", chosen by the user on
2026-12-24 with the portrait of the owner's own character. It is item 138 of the backpack, and it sticks out of a dropped bag.

| File | What it is |
|---|---|
| `pictures.py` | Paints the card, the stamp, the photograph with a silhouette and the plate. Writes `parts/` and `T_PoliceFile*.png` |
| `model.py` | The folder in Blender: `SM_PoliceFile.fbx`, 390 triangles, slots `File` and `Cover`. With `-- icon`, the drawing of the icon |
| `icon.py` | `paint` finishes the drawing for the V3 inventory artwork. `fit` measures where the photograph falls (`place.json`) and cuts what lies over it (`T_PoliceFile_Top.png`) |
| `import_file.py` | Imports the folder and its icon, without touching the other icons |

Order, with `NODE_PATH` on a folder that has `sharp`:

```
python pictures.py
blender -b --factory-startup --python-exit-code 1 -P model.py
blender -b --factory-startup --python-exit-code 1 -P model.py -- icon
python icon.py paint
node build.cjs            (in Assets/Interface/Inventory/V3)
python icon.py fit
UnrealEditor-Cmd <project> -run=pythonscript -script=<import_file.py> -AllowCommandletRendering
python Tests/police_folder.py
```

If `place.json` changes, copy the corners to `Corners` in `Source/Pryors/UI/PryorsMugshot.cpp`. The test compares them.

The portrait is taken in the game by `PryorsMugshot`, once for each look and name: head and shoulders in the light of
the Wardrobe, in front of the height lines. Until it is ready, or when the owner is unknown, the silhouette shows. The icon
has black bars where the cover has the owner's name.
