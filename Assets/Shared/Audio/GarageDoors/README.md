# Garage doors

These two mono PCM16 48 kHz cues are for overhead garage doors only. The street gate keeps its own bank. The player delegated selection on 25 December 2026. Listening in game is pending.

The Second house team prepared the ElevenLabs recordings in output/bairro/segunda-casa/som. Check plan rights before commercial release. No new generation was needed. The WAVs are unchanged from that delivery.

- Open uses latch1 at 0.02 s (-4 dB), roll3 from 0.28 s at 0.06 s, and floor1 at 2.06 s (-6 dB, low-pass 1800 Hz).
- Close uses roll4 from 0.24 s at 0 s, and floor2 at 2.00 s (0 dB).
- Both rolls last 2 s with an 80 Hz high-pass, 100 ms fades and a -26 dB target. The mix caps samples at 0.9.
- PryorsHomeDoors starts playback at 0.02 s. PryorsHomeAudio uses gain 0.14 and adjusts pitch to put the stop at the end of the 1.4 s movement. An obstruction cancels closing audio before reopening.
- Import with Tools/Audio/import_support.py and -PryorsGarageDoors. Add -PryorsVerifySupport for verification only.
