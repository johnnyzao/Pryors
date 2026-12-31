---
name: pryors-weapons
description: Build or rebuild the 3D base of a PRYORS weapon with the approved method of the MK4-A - a clean mesh of few triangles with the detail in the textures, separate steel, aluminium, polymer and rubber, four levels and a fixed UV ready for skins. Use whenever a weapon is created, rebuilt or made lighter, when a weapon looks like plastic, melted or dented, when it needs levels of detail or a UV for skins, or when its mesh is imported in the game (arma nova, refazer arma, base da arma, arma parece plástico). Excludes weapon sounds, animations, hands, damage tuning, inventory icons and drawing a skin over a finished weapon.
---

# PRYORS weapons

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Apply the [root rules](../../../AGENTS.md), [Assets](../../../Docs/Rules/Assets.md) and [detail in textures](../pryors-3d-assets/references/detail.md). This skill decides the mesh, UV, textures, levels and import of a weapon.

The reference is the MK4-A, approved by the player in pictures and in the game on 26 December 2026. Look at `Assets/Equipment/Weapons/MK4A/Base/` before starting another one: `MK4A/mk4a.py` and `MK4A/paint.py` are the model to follow.

For surface changes on a finished weapon use [PRYORS Weapon Skins](../pryors-weapon-skins/SKILL.md). The diagnostic skin here only checks the base.

## Why

The game runs in SM5, where Nanite does not work. A weapon imported in HD is drawn with an automatic reduction: dented faces, no detail in the relief and one shine for everything. It looks like plastic. Never import a weapon with Nanite and never deliver an automatic reduction (Decimate, Smart Low Poly, Nanite fallback). The player refused the smart low poly.

## What does not change

- The approved design, scale, pivot in the palm, orientation and the cuts of the moving parts. Hands, reload, attachments and sounds depend on them.
- The names of the assets, the sounds and the code.
- An approved weapon. Its **UV and mesh are frozen**, because every skin depends on them. Packing again gives another UV even with the same pieces, so never run `make.py` on it in its own folder.

## What it must have

| | |
|---|---|
| Triangles near | 12 to 15 thousand for a rifle, less when the shape needs less. Spend them on outline, rails and moving parts, not on flat faces |
| Levels | four, about 100, 47, 20 and 3.5 % of the triangles, same UV, no loose pieces |
| Sheets | 2048: colour, relief, and one with corner shade, roughness and metal |
| Materials | painted aluminium, steel, polymer and rubber, each with its own shine |
| UV | left and right apart where a skin can draw or write, shared only on small repeated parts |
| Zones | body, handguard, stock, grip, magazine and bare metal, for skins |

A pistol or shotgun keeps the same six zone names: use `handguard` for the slide or fore-end and leave out what the weapon does not have.

## Size: the KA-47 is the measure

Rule of the player since 31 December 2026, for every new or rebuilt weapon. Thick and long weapons go into the arms, the shoulder and the trunk. Decide the size before modelling, beside the thin KA-47 in the game.

| KA-47 | cm |
|---|---|
| Length | 88.0 |
| Behind the grip pivot | 27.1 |
| Ahead of the grip pivot | 60.9 |
| Width, handle included | 6.0 |
| Height, with the magazine | 25.2 |

- **A measure, not a target.** Size follows the kind of weapon. A sniper rifle is clearly longer than the KA-47 and stays the longest of all, a machine gun is longer than the rifles, submachine guns and pistols are smaller. Never make them all the same size.
- **Behind the grip** is what enters the body, so keep it near the KA-47. A weapon with the magazine behind the grip may need a little more. Say why and by how much.
- **Width and height** stay near the KA-47 for a long gun. A drum, a pouch or a bolt handle may be wider, the body may not. The grip must still fill the hand.
- Too long: shorten the plain stretches of stock, receiver, handguard and barrel. Never squeeze the magazine, grip, sights, round parts or letters.
- Show the weapon and the KA-47 at the same scale, aligned by the grip, and give these five numbers with the pictures. Then measure how deep the body goes into the weapon in the game.
- An approved weapon keeps its size until the player asks for a change.

## Path

1. **Read** the `HANDOFF.md` of the weapon and find the version that is in the game. The folders keep refused generations.
2. **Prepare:** `python .agents/skills/pryors-weapons/scripts/weapon.py start <W> <+x|-x>`. Work happens in `output/weapon-base/<W>/`. Check the printed box against the game.
3. **Build, bake and paint** as in [Method](references/method.md).
4. **Look with your own eyes** at every picture and correct before showing. Use the list below.
5. **Show the player** the present weapon and the new one with the same light and camera: whole, body up close, barrel and rail, wireframe, the four levels, the test skin on both sides, and Unreal. Say in each picture whether it is Blender or Unreal. **Stop and wait.**
6. **After a clear approval**, freeze the UV and put it in the game without asking again: [Installing](references/installing.md).

One approval per weapon. Approving one does not approve the next.

## Before showing

- Flat faces are flat, round parts are round, holes have a clean edge. No triangle stains on the body or magazine, seen at a low angle.
- **The detail is still there.** The first MK4-A was too clean and the player asked for chips, scratches, rings and engravings back. Compare with the HD part by part.
- Metal, grip and stock are told apart by their shine alone.
- Edges are worn unevenly, not with an even white line.
- No generated text. Clean words only where they can be read. If the brand appears, it is the whole word PRYORS from `Assets/Interface/Brand/`, never from a font. No real brands.
- The lighter levels keep the outline and nothing floats.
- Trigger, sights, magazine and muzzle are where they were. Numbers, not by eye.

## Levels

To give a finished weapon the parts of Standard, Enhanced and Masterwork, follow [Levels you can see](references/levels.md). The VX-9 is the example. The finish on those parts is in the [weapon skins skill](../pryors-weapon-skins/references/level-parts.md).

## Closing

Update the `HANDOFF.md` of the weapon and add to [Method](references/method.md) only what is new and will serve the next one. Say what nobody has seen in the game or measured. No commit unless asked.
