# Hacking screen

Relé proposal, chosen by the user on 25 December 2026. One dry electrical action for each result, two takes that alternate. WAV mono, 48 kHz, 16 bit.

| File | When | Volume of the file |
|---|---|---|
| `Hack_Hit_1`, `_2` | a hit, light and short | −24 dB |
| `Hack_Miss_1`, `_2` | a mistake, a low hum | −23 dB |
| `Hack_Break_1`, `_2` | a firewall is destroyed, the strongest | −18 dB |

- The third hit on a firewall plays only `Hack_Break`. On a door or a sensor it is a normal `Hack_Hit`.
- In the game: PryorsHackAudio.cpp, gain 0.14, only for the player who hacks. After the calculated game mix they sit at −25, −24 and −19 dB. A reload sits at −13 dB.
- Hit and mistake are the ones made for the gate device, so both sound like the same equipment. The device does not play them for the same press.
- Origin: ElevenLabs `eleven_text_to_sound_v3`, `prompt_influence` 0.5, generated on the user's account. Prompt of the firewall: «Industrial circuit breaker tripping once, short powerful heavy snap, close-mic, dry». The takes used are in `raw/`.
- Edit: `Hack_Break` is `break1` and `break2` cut 12 ms before and 240 ms after the peak, 5 semitones down, the second 0.35 lower. `Hack_Hit` is `hit` 5 and 5.7 semitones up. `Hack_Miss` is `miss` at its pitch and 0.7 up.
- Import: Tools/Audio/import_support.py with `-PryorsHack`. Add `-PryorsVerifySupport` to only verify.
