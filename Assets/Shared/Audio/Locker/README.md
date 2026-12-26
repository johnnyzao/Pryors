# Large steel locker

The player selected Direto for the locker in TestZone house D. These are independent, non-looping PCM16 mono 48 kHz cues, each 0.36 s long. Start Locker_Open at release (peak 18 ms later). Locker_Close peaks 7.5 ms after playback starts. The comparison used frame contact at 1.48 s after opening, following 0.32 s of closing motion. Use the actual contact when the timing varies.

The selected raw takes are Open1 and Close3 from [ElevenLabs](https://elevenlabs.io/app/flows/tkHGUdP17jB11bk1Dpky), Sound Effects v2, 0.6 s, prompt influence 0.5. See raw/manifest.json for prompts and generation IDs. Check plan rights before commercial release.

Mix recipe using clean_sound.py in the project sound skill: read each MP3, apply hit with 18 ms pre-roll, 290 ms tail, unchanged pitch, no low-pass and 90 Hz high-pass. Pad to 0.36 s. Run eight normalization passes at -21.0 dB for opening and -19.9 dB for closing, soft limiting absolute values above 0.50 to 0.50 + 0.18 * tanh((abs(x) - 0.50) / 0.18) with original sign each pass. Zero the first two and last 240 samples, then save PCM16. Expected levels after the game mix at gain 0.14 are -22.1 and -21.0 dB.

Import with Tools/Audio/import_support.py and -PryorsLockerAudio. Add -PryorsVerifySupport for the disk comparison.
