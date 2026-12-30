# Levels you can see

Each weapon has three levels: Standard, Enhanced and Masterwork. The numbers already exist for all thirteen. This guide gives a weapon the parts that show them. The VX-9 is the finished example, approved by the player on 29 December 2026: look at `output/vx9-upgrades/vx9-tambor-ligado.jpg`, `output/vx9-icons/vx9-icones-e-ficha.png` and the last section of `Assets/Equipment/Weapons/VX9/HANDOFF.md` before drawing anything.

## What the player decided

- **Standard is bare.** The approved gun often looks upgraded already. Take those parts off first (suppressor, hand stop, sight) and give them back in the higher levels. Do not add on top of a gun that is already full.
- **Enhanced** shows better aim and control. **Masterwork** is Enhanced plus what its numbers give: larger magazine, quicker reload, range, silencer.
- Every number becomes a part the eye can find. No part without a number behind it, and no part the weapon would not really have.
- A magazine that is only longer was refused as weak and ugly. New magazines must look designed and join the gun: the first drum looked loose from its neck and went back.
- **One drum for the game** (player, 29 December 2026: "o modelo ser igual, os detalhes é que podem ser diferentes"). A weapon whose new magazine is a drum reuses the VX-9 model: `magazine`, `disc` and `wrap` in `VX9/Levels/build.py`. Only details change: neck and size to fit the weapon, bands, cover, material and wear. Do not draw another drum shape. A drum that belongs to an approved weapon is not changed. Weapons without a drum keep their own idea.
- The silencer of a Masterwork is heard to 135 m, against 150 m open. The sounds already exist, never make new ones. Only where a silencer makes sense: the player ruled it out for light machine guns and shotguns on 29 December 2026 (G-200, GR-12, R-880). LB-6 and R-38 follow the same reasoning unless the player asks. Without it the row keeps `bSilencer` false, the shot is heard to 150 m, and the range of the Masterwork needs another real part, such as a longer barrel or muzzle.
- On the icon the level is only one, two or three strokes. The name stays in every text. Both are already in the game for all weapons, and so is the "Upgrades" block of the card.
- Do not change numbers, prices, approved mesh, UV, sheets, sounds, hands or reload gestures.

## The numbers

Source: `PryorsFpsRules.h` and `PryorsRecoil.h`. Check them before using. Enhanced gains are aiming time, climb and sideways recoil.

| Weapon | Enhanced: aiming, climb, sideways | Masterwork: rounds | Reload | Range |
|---|---|---|---|---|
| MK4-A | 10%, 12%, 8% | 30 to 40 | 2.18 s | +12% |
| PX9-S | 15%, 10%, none | 12 to 18 | 1.78 s | +22% |
| R-880 | 12%, 12%, none | 6 to 8 | 0.45 s | +12% |
| AWX | 12%, 12%, none | 5 to 7 | 2.4 s | none |
| KA-47 | 10%, 16%, 10% | 30 to 45 | 2.27 s | +11% |
| MX7 | 15%, 12%, none | 32 to 45 | 2.2 s | +20% |
| GR-12 | 10%, 10%, none | 12 to 16 | 2.09 s | +10% |
| VX-9 | 15%, 14%, 10% | 32 to 50 | 2.0 s | +25% |
| Desert Hawk | 12%, 15%, none | 7 to 9 | 1.97 s | +20% |
| R-38 | 15%, 12%, none | 6 to 6 | 2.02 s | +20% |
| T-45 | none, 15%, 12% | 50 to 65 | 2.18 s | +20% |
| LB-6 | 10%, 12%, 12% | 60 to 75 | 2.22 s | +20% |
| G-200 | none, 10%, 8% | 200 to 200 | 4.25 s | +16% |

The R-38 and the G-200 get no extra rounds. The PX9-S and the MX7 have a suppressor in the approved body, as the VX-9 had.

## Order of work

1. **Read** the `HANDOFF.md`, the approved base (`Base/`) and the finishes of the weapon. List the loose parts of the approved mesh (`output/vx9-upgrades/inspect_base.py`): they come off with the same UV.
2. **Picture of the three levels**, from the real model in Blender, same camera and light, large and close. Show two or three ideas for the magazine or the main Masterwork part. **Stop and wait for the player.** Correct until approved.
3. **Models for the game** in `Assets/Equipment/Weapons/<W>/Levels/`, following `VX9/Levels/` (`paint.py`, `build.py`, `import.py`): `SM_<Id>_L0` to `_L2`, each with `_Fixed`, plus `_Piece` only for a level with another magazine. Four levels of detail, slot 0 with the approved sheet so finishes still cover the gun, slot 1 `M_<Id>_Parts`. Keep pivot, scale, moving parts and the names of the reload pieces. Every level mesh keeps two material slots, also a `_Piece` made only of new parts: the reload copies finishes by slot number, so a single slot would wear the sheet of the gun. Weapons with special parts (AWX bolt, GR-12 handle, R-880 pump and shells, R-38 cylinder) keep those meshes as they are.
   **Ready for skins** (player, 29 December 2026: skins paint the level parts too). A skin is one item with two sheets: the gun on slot 0, as today, and the parts on slot 1. The patches of `M_<Id>_Parts` are shared by many faces, so a drawing would repeat on them. Give every level mesh a second UV, `Skin`, with `scripts/skin_uv.py`: `plan` once with the LOD0 parts, `apply` on each part at each level of detail, `empty` on the approved pieces, all before the join, then `save` as `Levels/skin.json`. `VX9/Levels/build.py` shows where. `UVMap` stays first and unchanged, so the approved look does not move. The mask of what takes paint is made from the patches of your own `paint.py`: polymer, aluminium, wood and magazine shell yes; steel hardware, worn edges, glass, openings and the dot no. In step 3 only make the UV and `skin.json`. The paint is step 8.
4. **Import** in an isolated project first, look at it in Unreal, then copy to `Content/`. For photographs use `output/vx9-upgrades/photo_plain.py`: setting `never_stream` in that script turned the gun white.
5. **Icons**, one for each level: the approved drawing in `Icons2D/cutouts` stays, only the parts change. Take existing parts from the drawing and draw the new ones from the model with ink lines (`output/vx9-icons/ink.py`, `icons.py`). The OpenAI image generator refuses some weapon pictures: do not insist. Save `<file>_L0` to `_L2.png` in one frame, add the weapon to `levels` in `Assets/Interface/Inventory/V3/build.cjs` and to `sizes.json`, run the whole `build.cjs`, check that no other texture changed, import with `-OnlyIcons`. **Show the player the icons on the tile and the card (`page.py`) before importing.**
6. **Switch it on:** fill the row of the weapon in `PryorsWeaponLevels.h` (`bReady`, `bSilencer`, `Magazines`). Nothing else in the code should need a change. If it does, tell the VX-9 session (`claude-vx9-levels` in Bulk) instead of editing the shared logic.
   ZINGUT (VX-9) and GETAWAY (KA-47) keep the approved model at every level (`KeepsModel`). The sound and the icon still follow the level.
7. **Check:** `Tests/icon_shadow.py`, `weapon_catalog.py`, `interface_colour.py`, `foreign_names.py`, a syntax compile as in `output/vx9-icons/syntax.py`, then the shared build. Update the `HANDOFF.md` and say what nobody has seen in the game: hands on the new magazine, reload, carry, sights, sound by level, network.
8. **PRYORS finish on the parts** (player, 29 December 2026: VX-9 approved, then the same for every weapon when it finishes). Start only when the levels of the weapon are approved and in the project. Follow [Finish on the level parts](../../pryors-weapon-skins/references/level-parts.md) in the weapon skins skill: picture first, wait for the player, then import.

## Thirteen sessions, one computer

- Same folder for all, no worktree. Edit only the files of your weapon. Shared files get one small entry each: `PryorsWeaponLevels.h`, `build.cjs`, `sizes.json`, `textures.json`. Read them again right before writing, because another session may have changed them.
- Game edits go through `python Tools/Bulk.py --session claude-<w>-levels edit "…" &&`, then `ready`, then `Tools/Build.ps1`.
- One heavy step at a time. Before a Blender render or an isolated Unreal project, wait until fewer than two `blender.exe` are running. Never close a program of another session.
- TestZone only. Do not open the game.
- Nothing is committed until the player closes the weapon, and then only the files of that weapon. The shared table and the card belong to the VX-9 session, which has to be committed first.
