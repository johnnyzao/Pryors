# Loot take

Sounds of the free hand taking an object, approved on 27 December 2026. One sound for each stroke of the collection gesture, chosen by the first object of that stroke. It starts 0.04 s after the hand arrives, so 0.44 s into the gesture and then every 0.785 s.

| Bank | Takes | Heard for |
|---|---|---|
| `LootTake_Cash` | 5 | Notes, documents and the police file |
| `LootTake_Weapon` | 4 | Weapons, crowbar and drill |
| `LootTake_Metal` | 4 | Ammunition, grenades, keys and passes, lockpick, hacking and gate devices, cutlery, coins and gold bar |
| `LootTake_Valuable` | 4 | Jewels, watches, small electronics, medicine, groceries, decoration and everything else |
| `LootTake_Large` | 4 | Paintings, violin, silk, bags, backpacks, vests, server, crates, television, hi-fi and loudspeaker |

The table is `SoundOf` in [PryorsLootGesture.cpp](../../../../Source/Pryors/Visuals/Characters/PryorsLootGesture.cpp). Only the player who takes the loot hears them, at gain 0.14, about 8 to 13 dB under a shot. The same take never plays twice in a row. The last one rings out after the gesture, and an interruption fades it in 0.15 s. The cash table and the gold cart keep [LootDrag](../LootDrag/README.md), and raids keep [FieldSounds](../FieldSounds/README.md).

## Change

The WAV files are the approved masters, each one put together from short events of the takes in `raw/`. After changing one, run `import.ps1`, update the hashes in the [inventory](../../../../Docs/Identity/Audio-Inventory.csv) and run `python Tests/test_slice_audio.py`.

## Provenance

ElevenLabs text to sound, flow `PgvXMSgQ5JeyKl3gfTqm`, generated on 27 December 2026. No sample of another game was used.
