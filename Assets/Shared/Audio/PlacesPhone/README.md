# Places and phone

The player selected all ten recommendations in the 0.7.5 Lot 5 study. These are byte-for-byte copies of the approved WAV masters. Keep all leading and trailing silence. Each file is mono PCM16 at 48 kHz. Pitch and volume on the Unreal asset are unity. Apply the linear gains below at playback.

Since 29 December 2026 the game plays PP_04, PP_05, PP_06, PP_08 and PP_10 from the [stereo bank](../Stereo/README.md). PP_04 and PP_08 are stereo with distance only. The files here stay as the approved centre.

| Wave | Event | Choice | Gain | Loop |
|---|---|---|---|---|
| PP_01 | Phone vibration | Direct | 0.14 | No |
| PP_02 | Answer phone | Direct | 0.072 | No |
| PP_03 | Hang up | Direct | 0.081 | No |
| PP_04 | City street | Direct | 0.14 | Yes |
| PP_05 | Foz surf | Soft | 0.14 | Yes |
| PP_06 | Plantation extractor | Soft | 0.14 | Yes |
| PP_07 | Irrigation drop | Direct | 0.14 | No |
| PP_08 | Pipas outdoors | Soft | 0.14 | Yes |
| PP_09 | Popcorn kernel | Cinema | 0.14 | No |
| PP_10 | Popcorn machine motor | Soft | 0.14 | Yes |

## Sources and processing

The [recipes](recipes.json) record source paths, SHA-256 hashes, selected ElevenLabs Sound Effects V3 generation IDs, prompts, reported take prices and proposal numbers (1 Direct, 2 Cinema, 4 Soft). Only the five selected MP3s are archived here. The other sources remain in their original banks. The V3 recordings use flow BT5097nIrqoqvlZ65bvU. The two sustained motors use only steady sections with overlapping ends. The vibration has short fades and silence on both sides. Take 10_4 produced a single pop, used for the kernel, while 10_2 supplied the motor.

PP_02 preserves Cave_Lift. PP_03 preserves every sample of Cave_Down with one leading zero sample. PP_04 already mixes Street_Breeze, Street_Leaves, Street_Robin_2 and Cave_Street. Avoid layering the old traffic or birds over this loop. PP_08 uses breeze, leaves and Street_Dove_1 without traffic. PP_05 is cut from SupportV2Sources/surf.wav. Keep isolated drops and pops separate from the machinery loops.

Run `python -B Assets/Shared/Audio/PlacesPhone/verify.py` from the root to rebuild all ten arrays in memory and compare every sample. Import with `Tools/Audio/import_support.py -PryorsPlacesPhone` and repeat with `-PryorsVerifySupport` in a fresh Unreal process. The readback checks PCM, inline loading, pitch, volume, loops, length and sample differences within one PCM16 unit after Unreal export.
