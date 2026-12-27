# Counter sale and visits

One close banknote slap and one dry English reply from the buyer. Play at the counter on a successful sale. The server selects a line and nearby listeners suppress new replies for 2.5 seconds while keeping the cash contact. Both sources use a 0.14 gain, full level to 3.5 m, silent beyond 12 m. No loops.

Original ElevenLabs output generated in the project account on 27 December 2026 under its plan terms. Flow YN6Qp34PPcy7wKOziKlt. The reported charges across all candidates were 4.6662 credits for four effects and 55.9944 for eight voice takes. No external samples or cloned voices.

Open plays when the shop opens. Leave plays only when the player exits without selling anything during that visit. Both groups use the same voice, gain and processing as the sale lines, without cash. The six additional lines used 93.9906 credits for twelve candidates in the same flow.

| WAV stem | Event or script | Generation |
|---|---|---|
| Seller_Cash | Banknotes on counter | ugyB2zYjFP8HL98ia2Fj |
| Seller_Line1 | I'll take it. | BxUsdId4A5xc9YPHJruY |
| Seller_Line2 | Here's your cut. | 0JLz4MhMLuLB23b8PilO |
| Seller_Line3 | We're square. | EpAa0tKbwMY0o8MpAgzN |
| Seller_Open1 | What've you got? | p96PniSNEz7YQ6sOKZf1 |
| Seller_Open2 | Let's see it. | ebqcAVSdubyK8CUvOn6L |
| Seller_Open3 | Got something for me? | GOSQLnfWsSdUMbsnJvgZ |
| Seller_Leave1 | Maybe next time. | n1rl9byddRy4WfO5triY |
| Seller_Leave2 | Suit yourself. | E0NR7MQsEEWwAc0t9Icf |
| Seller_Leave3 | No deal, then. | Ty8SkXX8QUw3kWLvde47 |

- Cash uses eleven_text_to_sound_v2, the SFX model available through the connector. Prompt “A thick wad of crisp banknotes slapped down once on a solid wooden counter, sharp papery snap with a tight low thump, close-mic, dry.” Duration 0.70 s, influence 0.50. Use clean_sound.py mix, direct version, one take, 0.32 s, peak at 0.045 s with 0.043 s before and 0.22 s after. Target −20 dB.
- Voice uses eleven_v4, Callum (N2lVS1w4EtoT3dr4eOWO), each line verbatim with default settings. Resample to mono 48 kHz, trim at absolute amplitude 0.003 with 25 ms before and 50 ms after, apply a 70 Hz second-order Butterworth high-pass, squared linear fades of 10 and 20 ms, normalize the loudest K-weighted 100 ms to −18.7 dB, then pad with 200 ms silence before and 10 ms after.
- Masters are PCM16 mono at 48 kHz. Import with Tools/Audio/import_support.py and -PryorsSeller. Add -PryorsVerifySupport for the disk check. Use -SellerAudioTest with audio enabled for playback diagnostics.
