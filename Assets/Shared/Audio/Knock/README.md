# Knock · Cinema 02

The player selected Cinema 02 from the second comparison on 26 December 2026. These nine WAV files are byte-for-byte copies of the approved masters in `output/knock-reference/audio/cinema-{fall,crawl,damage}-{a,b,c}.wav`. They cover the victim's experience. The shooter's existing [knock and elimination cues](../KnockKill/README.md) remain separate.

| Master | Samples at 48 kHz | Duration | Contact from start | Loudest 100 ms, K-weighted |
|---|---:|---:|---:|---:|
| Knock_Fall_A/B/C | 43,200 | 900 ms | 360 ms, with a second accent at 412 ms | −18.5 dB |
| Knock_Crawl_A/B/C | 20,640 | 430 ms | 20 ms, friction through the weight transfer | −31.9 dB |
| Knock_Damage_A/B/C | 11,520 | 240 ms | 20 ms | −16.6 dB |

For a landing at 650 ms, start the fall at 290 ms. Trigger a crawl take 20 ms before each hand plant. Play damage immediately on the received hit. Preserve the lead-in, silence and tails. A single sound represents each contact.

## Recipe and provenance

Original ElevenLabs [flow](https://elevenlabs.io/app/flows/iECSjbi3XJbYXbxeUu1F), model `eleven_text_to_sound_v2`, 0.8 seconds per source, prompt influence 0.5. The second round used 16 generated takes at 21.3312 credits total. Only the following nine source takes contributed to Cinema. Confirm the plan's rights before commercial distribution.

| Source | ElevenLabs generation IDs in listed order |
|---|---|
| Rubber sole scuff on pavement, slide 1, 2, 4 | xCIN0SL2ONSDQFleAG5N, dnZmXY0nImPdPJDyNmVZ, 8c08rPWYYiIOYv9bGH4E |
| Padded knee on concrete, pad 2, 4 | P6KErAfpyqc9WOd7ezUw, 2nSOiSRTqTOPt3BIzVQh |
| Glove against a heavy bag, hit 1, 2, 3, 4 | HKvNWRUDbNORyVtWaygZ, 7yZ6q6CLtH2kG2g5he2Y, AeKGCvaqhTInPObW5I7S, d66TJNkS4WSl5vhRcpHo |

All audio in this bank comes from the ElevenLabs recordings.

In A/B/C order, the scuffs are 2/4/1 and the body hits are 3/4/2. Fall combines the scuff at 218/253/241 ms, pad 2 at 76 ms, the body hit and hit 1 at the two landing accents. Crawl places pad 4/2/2 at 20 ms, the body hit at 55 ms, the scuff at 136/158/122 ms and pad 2 at 261 ms. Damage aligns the body hit and hit 1 at 20 ms. Cinema uses a base pitch shift of −2.8 semitones, a tail factor of 1.14 and power balancing at 160 Hz. The local study's `render.py` and `sources.json` contain the full processing parameters. The approved WAVs here are the import source.

## Import and verification

Run `Tools/Audio/import_support.py` in the Unreal Python commandlet through `Tools/RunTest.py` with `-PryorsKnockCinema`. Add `-PryorsVerifySupport` to check the saved bank. The importer validates mono PCM16 at 48 kHz, looping off, unity volume and pitch, with at most one quantisation step of error on PCM export. Packages live under `/Game/Pryors/Audio/Knock/`. Keep the gameplay gain separate from the masters.
