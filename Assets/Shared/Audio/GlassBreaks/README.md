# Breaking glass

The player chose five real recordings from the listening study. The active bank is [Real](Real/sources.json). Each listener draws a take independently for each break, with equal probability among the takes of that size. Consecutive repeats are possible. Keep the approved WAVs unchanged.

| Master | Proposal | Length | Freesound source |
| --- | --- | ---: | --- |
| Real/Small1 | 11 Small pane | 0.7205 s | [MikaF, 163364](https://freesound.org/people/MikaF/sounds/163364/) |
| Real/Small2 | 12 Window crack | 0.6055 s | [gevaroy, 173615](https://freesound.org/people/gevaroy/sounds/173615/) |
| Real/Large1 | 13 Indoor window | 1.6655 s | [gevaroy, 173559](https://freesound.org/people/gevaroy/sounds/173559/) |
| Real/Large2 | 14 Glass smash | 1.2255 s | [chewiesmissus, 244238](https://freesound.org/people/chewiesmissus/sounds/244238/) |
| Real/Large3 | 15 Plate on wood | 2.1055 s | [egomassive and Craig Smith, 536763](https://freesound.org/people/egomassive/sounds/536763/) |

The sources are Freesound HQ MP3 recordings under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The [source records](Real/sources.json) give the file URLs, original and master SHA-256 hashes, and excerpt boundaries. Each master uses one excerpt at its original speed, downmixed to mono at 48 kHz, with a 50 Hz high-pass filter, short fades and a loudest K-weighted 100 ms of −14.5 dB. Only 12 needed soft peak limiting.

Import with Tools/Audio/import_support.py and the -PryorsRealGlass flag. Repeat in a fresh process with -PryorsVerifySupport added to compare the saved SoundWaves against the masters with one PCM16 step of tolerance. The destination is /Game/Pryors/Audio/GlassBreaks/Real. Use PCM, Force Inline, pitch and volume 1, looping off. The [inventory](../../../../Docs/Identity/Audio-Inventory.csv) records the package hashes.

Small breaks cover headlights, security cameras, side and quarter windows. Large breaks cover windscreens and rear windows. For scenery (including car collisions) and displays, panes below 0.6 m² are small (display IDs 12 and 17). Larger or unknown panes use the large bank (display ID 11). The pharmacy cabinet still uses the [original crack](../Glass/README.md) on the first blow.

## Archived generated takes

The previous bank remains in this folder for reference. It is no longer selected for playback.

| Master | Proposal | Length | Editing |
| --- | --- | ---: | --- |
| Small1 | 04 Sharp snap | 0.627 s | Two simultaneous takes, second at 0.45 gain. Lift the low mids and the fading fragments. |
| Small2 | 07 Fine slivers | 0.70525 s | Start at 129 and 212 ms. Stretch the second take to 1.22 times its length and add at 0.48 gain. |
| Large1 | 05 Long cascade | 1.307 s | Stretch one take to 1.76 times its length. Lift the body and shape the falling shards. |
| Large2 | 09 Heavy collapse | 1.39525 s | Start at 68 and 155 ms. Stretch to 1.93 and 2.10 times the original lengths. Add the second at 0.85 gain. |

### Archived sources and import

The archived sources are original ElevenLabs sound effects. [Generation records](sources.json) identify each take, prompt and approved WAV hash. The listening studies used only timing and frequency measurements as references. All audio in these masters comes from the listed takes.

The masters are mono PCM16 at 48 kHz. Their loudest K-weighted 100 ms measure −14.5 dB. The two later proposals use an envelope and four-band equalisation to shape the attack and decay. Each file contains a single break with silence at both ends.

The archive uses /Game/Pryors/Audio/GlassBreaks with the original WAV stems. Use SoundWave PCM, Force Inline, pitch and volume 1, looping off. Export each asset from disk and compare every sample against its master with one PCM16 step of tolerance for Unreal's float conversion. The [inventory](../../../../Docs/Identity/Audio-Inventory.csv) records the package hashes.
