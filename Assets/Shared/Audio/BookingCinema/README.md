# Booking Cinema

The player selected the immersive Cinema mix on 1 January 2027 for the police photograph. These stereo masters play in 2D only. They already contain their final balance, including the room reflections. Do not spatialise them or add a second room loop.

| Cue per character | Length | Playback |
| --- | ---: | --- |
| Intro | 7 s | Start with the police room. The officer calls the player forward and gives the instruction. |
| Wait | 8 s | Loop at the name board. Only room, weather, street and a breath. Fade out when the player confirms. |
| Exit | 14.916667 s | Start at confirmation. Both shutter reactions, the turn, prints and the final two officer lines lead into the painted wall. |

Use Raven or Hush as the prefix for all three files. The approved capture runs at 24 fps. Intro is frames 99 to 266. Exit is frames 320 to 677, with a 112.5 ms fade at the end. The wait uses an equal-power 450 ms overlap before the loop point. The keyboard and confirmation are live controls. The wardrobe and the painted wall keep their own audio.

Source recordings are the approved Cinema study. ElevenLabs Sound Effects V3 supplied camera, rain against glass, room, cotton, board, foot pivot and separate breaths, sighs, startle and amused exhalations for each character. The officer uses George, Eleven Multilingual v2, speaking the English captions. The street is PlacesPhone PP_04. The switches and page are from the menu basement library. No music is included.

Unreal packages live under /Game/Pryors/Audio/BookingCinema. Each is a stereo 48 kHz PCM16 SoundWave, force inline, unity pitch and volume. Only Wait loops. Verify with a fresh commandlet by exporting every saved SoundWave, comparing each sample to its WAV within one PCM16 unit and checking the loop flags, compression, loading behaviour, volume and pitch. Package hashes are in Docs/Identity/Audio-Inventory.csv.
