# Loot drag

Sounds of the hand that takes a whole pile ("Remexer", chosen by the user from three). One continuous bed while the hand is on the loot and one close as the hand shuts at the bag for the last time. Nothing else is heard.

| File | Moment |
|---|---|
| `LootDrag_Notes`, `LootDrag_Gold` | From 0.35 s until the last stroke leaves the pile, faded out in 0.22 s |
| `LootDrag_Notes_Close`, `LootDrag_Gold_Close` | The hand shuts at the bag for the last time. The hand shuts 0.35 s into the file |

Notes play at the cash table and gold at the gold cart. Only the player who takes the loot hears them, from `Cue` in [PryorsLootGesture.cpp](../../../../Source/Pryors/Visuals/Characters/PryorsLootGesture.cpp): gain 0.13 for the beds and 0.14 for the closes, about −30 to −23 dB and −21 dB. An interruption fades the bed in 0.15 s and the close never plays.

## Rebuild

The four files are finished masters since 30 December 2026, so `build.py` only rebuilds the previous version. After changing one, run `Tools/Audio/import_stereo.py`, update the hashes in the [inventory](../../../../Docs/Identity/Audio-Inventory.csv) and run `python Tests/test_slice_audio.py`.

## Provenance

Montages of 30 December 2026, cut from small contacts of three free libraries (Kenney and Chequered Ink, both CC0, and a pill bottle by DiTroia, free for any use) and from the project's own ElevenLabs takes. No sample of another game was used.
