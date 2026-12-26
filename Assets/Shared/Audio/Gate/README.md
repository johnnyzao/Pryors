# Gate of a plot and its box

Approved by the player on 25 December 2026. WAV mono, 48 kHz, 16 bit.

| File | When |
|---|---|
| `Gate_Run` | with the leaf, 3.20 s; cut when the leaf stops early |
| `Gate_Stop` | the leaf arrives |
| `Gate_Lock` | closing only, 0.18 s after the stop |
| `Box_Hit_A/B/C`, `Box_Miss_A/B/C` | each press while hacking the box |
| `Box_Block` | third miss: the box locks for a minute |

- Played by PryorsHomeAudio.cpp and PryorsHackAudio.cpp, both with gain 0.14 in the world.
- Origin: ElevenLabs. Confirm the rights of the plan before commercial distribution.
- Import: Tools/Audio/import_support.py with `-PryorsGate`.
