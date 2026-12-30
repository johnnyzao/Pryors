# Loot take

Sounds of the free hand taking an object, replaced on 30 December 2026 by the version the player chose. One sound for each stroke of the collection gesture, chosen by the first object of that stroke. It starts 0.04 s after the hand arrives, so 0.44 s into the gesture and then every 0.785 s.

| Bank | Takes | Heard for |
|---|---|---|
| `LootTake_Cash` | 5 | Notes, documents and the police file |
| `LootTake_Weapon` | 4 | Weapons, crowbar and drill |
| `LootTake_Metal` | 4 | Ammunition, grenades, keys and passes, lockpick, hacking and gate devices, cutlery, coins and gold bar |
| `LootTake_Valuable` | 4 | Jewels, watches, small electronics, medicine, groceries, decoration and everything else |
| `LootTake_Large` | 4 | Paintings, violin, silk, bags, backpacks, vests, server, crates, television, hi-fi and loudspeaker |

The table is `SoundOf` in [PryorsLootGesture.cpp](../../../../Source/Pryors/Visuals/Characters/PryorsLootGesture.cpp). Only the player who takes the loot hears them, at gain 0.14, about 8 to 13 dB under a shot. The same take never plays twice in a row. The last one rings out after the gesture, and an interruption fades it in 0.15 s. The cash table and the gold cart keep [LootDrag](../LootDrag/README.md), and raids keep [FieldSounds](../FieldSounds/README.md).

## Change

The WAV files are the masters in mono. The player hears the versions of the [stereo bank](../Stereo/README.md), at half the level. After changing one, run `Tools/Audio/import_stereo.py`, update the hashes in the [inventory](../../../../Docs/Identity/Audio-Inventory.csv) and run `python Tests/test_slice_audio.py`.

## Provenance

Montages of 30 December 2026, cut from small contacts of three free libraries (Kenney and Chequered Ink, both CC0, and a pill bottle by DiTroia, free for any use) and from the project's own ElevenLabs takes. No sample of another game was used.
