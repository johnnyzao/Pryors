# Finish on the level parts

The new parts of Standard, Enhanced and Masterwork (sight, muzzle, drum, well...) wear the finish of the weapon too. The player decided it on 29 December 2026 ("Sim, pintam tudo") and approved the VX-9 with the PRYORS finish as the example for every weapon. How the levels themselves are made is in [Levels you can see](../../pryors-weapons/references/levels.md).

## How it works

- A finish is one item with two sheets: the gun on slot 0, as always, and the parts on slot 1.
- The parts have two UV maps. `UVMap` keeps the approved bare look and is never touched. `Skin` is only for finishes: each part seen from its six sides, in the place it has on the weapon. `pryors-weapons/scripts/skin_uv.py` makes it and `Levels/skin.json` keeps it. `skin_uv.places` gives the point on the weapon of every texel, so a drawing crosses from the gun to the part.
- `T_<Id>_Parts_Skin.png` is the drawing, with paint where alpha is white. `T_<Id>_Parts_SkinMask.png` says which materials take paint and serves every finish of that weapon.
- In Unreal, `M_PryorsPartsFinish` joins both over the bare sheets of the parts. Each weapon has `MI_<Id>_Pryors_Parts`.
- Code: `PryorsSCView::ApplyPryors` puts it on slot 1 when it exists, the reload pieces copy it and `Dress` takes it off. Nothing to write for another weapon. Another finish needs its own `MI` and one line in its `Apply`.
- ZINGUT, GETAWAY, OPEN SEASON and the tints do not paint the parts.

## What the player corrected

1. The suppressor is painted. Only its end cap stays metal. A suppressor that sits on the sheet of the gun is painted there.
2. A magazine or drum is never almost all white. It needs detail: broken concrete, iron, cracks.
3. It has to **connect**. No black band with a hard straight line at the joint. The wall comes down from the magazine without a break, the hole opens on the shoulder and turns over the edges into the caps.

Also learned: unroll round parts, or the drawing becomes a barcode on narrow rims. Give the small steps of a rim one worn tone, because both faces share the same texels. Keep paint on the edges, with rare worn spots: a mask that wears every edge looks drawn with a pen. Middle bands, buttons, steel, glass and the dot stay bare. Fill the empty part of the sheet with the nearest paint, or the far levels go dark at the seams.

## Path

1. The levels are approved and in the project, with the `Skin` UV and `skin.json`.
2. Write `Assets/Equipment/Weapons/<Id>/Skins/Pryors/parts.py`, following the one of the VX-9. It uses the approved recipe of the weapon (`output/weapon-skins/pryors-bundle/<Id>/recipe.json`). Check that the approved sheets of the gun did not change outside a suppressor.
3. Picture of the three levels, the magazine from both sides and the suppressor, large (`output/vx9-skin/look.py`, `page.py`). **Stop and wait for the player.**
4. Import in an isolated project with `pryors-weapons/scripts/skin_import.py` (`SKIN_ID`, `SKIN_SRC`; `SKIN_BODY=1` only if the sheets of the gun changed). Open the whole editor with `-ExecutePythonScript=<script> -RenderOffscreen`. With `-run=pythonscript` the materials do not compile and the mesh tools are missing. Photograph with `-NoTextureStreaming`, or the sheets come out blurred. Copy `M_PryorsPartsFinish` and the VX-9 textures it shows by default into that project first. Photograph it in Unreal and compare with the approved picture.
5. Copy to `Content/` only `T_<Id>_Pryors_Parts`, `T_<Id>_Parts_SkinMask` and `MI_<Id>_Pryors_Parts`. If the gun sheets changed, copy those too and update their hashes in `Tools/Atelier/WeaponSkins/Pryors/approved.json`.
6. Update the `HANDOFF.md` and say what nobody has seen in the game: putting on and taking off the finish, each level, the reload.
