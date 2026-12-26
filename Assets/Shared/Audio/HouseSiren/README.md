# Siren of a house under raid

`House_Siren` repeats without a gap for 60 s while a house is being raided. Chosen by the user on 25 December 2026 out of five proposals: two notes. The five loops are in `output/bairro/siren/loops`, with a page to hear them at each distance.

Played by `FPryorsOwner::Siren`. Full at the walls of the plot and gone at 300 m, approved by the player on 2026-12-24. Gain, curve and the 2 s before it starts are study values. The visual sound indicator shows it with its own icon.

## Redo

`raw/` holds the take behind each proposal. Run `python Assets/Shared/Audio/HouseSiren/build.py` from the project root, copy the chosen file from `loops/` to `House_Siren.wav`, run `import.ps1`, update the inventory and run `python Tests/test_slice_audio.py`.

## Provenance

Generated for Pryors in ElevenLabs with eleven_text_to_sound_v3 on 25 December 2026. Confirm the rights of the plan before commercial distribution.

| Take | Description |
|---|---|
| `duas1` | Outdoor house burglar alarm siren, two-tone |
| `trompa4` | Deep horn siren rising and falling |
| `piezo2` | Fast chirping alarm sweep |
| `sino1` | Old mechanical alarm bell |
| `grave4` | Low electronic buzzer with short beeps |
