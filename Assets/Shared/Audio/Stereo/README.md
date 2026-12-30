# Stereo

The player approved the stereo comparison on 29 December 2026, after a review of 806 sounds side by side. What the player does is heard in stereo. Everything with a place in the world stays mono, so its direction is clear.

- `bank.json` says which package each file goes to, and the package whose settings it copies.
- **The timbre did not change.** The left and right channels of a file always add up to the approved mono recording. Below 110 Hz everything stays centred.
- **Files carry half the level.** Unreal splits a mono 2D sound in two halves, 0.5 for each side, and plays a stereo file whole. With half the level in the file, the gains in the code are the same for both. The rides already include their distance: 0.51 for cars and motorcycles, 0.71 for the helicopter.
- **Never place a stereo file in the world.** Near the camera Unreal adds both channels and plays them centred, louder than the mono one.
- **Two versions.** A sound that others also hear keeps its mono package. The stereo one lives in the folder `Own` beside it, with the same name: steps, damage taken, engine layers, tyres, rotor, `Door_Open`, `Loot_Land` and `LootDrag_Notes_Close`. `PryorsSfx::LoadOwn` finds it, and `PryorsSfx::SetInside` changes a running layer when the player gets in or out. The counter of Pipas has mono copies that end in `_World`.
- **Steps.** Odd files are the left foot, even ones the right.
- `PP_04` and `PP_08` are the open air of the street and of Pipas. They have no direction, only distance.

The bank also has mono files. Those replace a sound with a measured defect: a loop too short, a clipped peak, a late start, or three takes that were the same recording.

## New recordings

ElevenLabs, `eleven_text_to_sound_v3`, prompt influence 0.5. Each took the balance, shape and level of the approved take.

| File | Description |
|---|---|
| `Cave_StoreTape2`, `3` | Short strip of paper tape pressed once onto cardboard, small soft crisp tap, close-mic, dry |
| `Cave_GuildBrush3` | Stiff bristle brush tapped once on dry wood, short crisp tap, close-mic, dry, silent background |
| `Cave_GuildDoor3` | Small thin metal key cabinet door swinging shut once, light hollow steel knock, close-mic, dry |
| `M12_Pack_*_3`, `4` | Loaded nylon backpack settling once on the shoulders, short soft fabric and strap thump, close-mic, dry |

`M12_Pack_*_2` uses another take of the 24 December backpack session. The mono files in the other banks stay as the approved centre.

## Import

Run `Tools/Audio/import_stereo.py` in the Python commandlet. Add `-StereoVerify` to only check the saved packages, sample by sample. `import_support.py` and `import_movement12.py` leave these packages alone. `python Tests/test_stereo_audio.py` checks the files, the two versions and the inventory.
