# Furniture

Drawer opening approved by the user on 22 December 2026, proposal **Direto**. One wooden slide of 0.8 s: starts at once, rolls for about half a second and fades. No knock, latch or room.

| Files | Use |
|---|---|
| `Drawer_A`, `Drawer_B` | drawer chest, one picked at random when the hold starts |
| `Drawer_Records` | [police archive](../../../Environments/Interiors/RecordsCabinet/README.md), when the hold ends |

Played by `APryorsFieldCache::SoundDrawers` at the piece, gain 0.14, full level up to 5 m and silent at 14 m. Letting go of the key early fades it out in 0.08 s. The drawers follow the sound: fast at first and easing out over the two seconds.

**Police archive:** proposal **Calha**, chosen by the user on 24 December 2026. One take of 1.2 s with two sounds: the steel drawer on its rails at once and the file leaving the row at 0.74 s. −22 dB, −23.1 dB after the game mix. Played by `APryorsRecords::OnRep_Theft` through the same `PlayDrawer` as the chest. Not heard in the game yet.

Rejected before: long slides, too long and noisy, and single knocks, which sounded like hitting and not opening.

## Redo

1. `python Assets/Shared/Audio/Furniture/mix.py [folder]` builds both takes from `raw/`. `records.py` does the same for `Drawer_Records`.
2. Reimport with [import.ps1](import.ps1), which runs Tools/Audio/import_support.py with `-PryorsFurniture`, update the hashes in the inventory and run `python Tests/test_slice_audio.py`. With `-PryorsVerifySupport` it only verifies.

## Provenance

Generated in [ElevenLabs](https://elevenlabs.io/app/flows/YWd3K7KePC0LilWGTJ92) with eleven_text_to_sound_v3, Creator plan, with the prompt «Heavy wooden dresser drawer pulled open once, deep muffled rolling glide inside a wood cabinet, short, close-mic, dry». The archive comes from [another flow](https://elevenlabs.io/app/flows/5FNwZsF8AfOb2x1YW0z1), same model and plan: «Metal filing cabinet drawer pulled open once, smooth steel rollers gliding on rails, short, close-mic, dry» (`carril3`) and «Cardboard folder pulled out of a tight row of paper files once, short dry paper slide, close-mic, dry» (`papel2`). Confirm the rights of the plan before commercial distribution.
