# Engine of the Adler Blitz

Sports saloon, 3.0 turbo straight six: smooth, one clear note that rises with grip. Main note 235 Hz at full rate, the highest of the three. The user approved the sound on 2026-12-30 from the demo; not yet heard in the game.

## Requests

ElevenLabs `eleven_text_to_sound_v3`, 2026-12-30: two prompts, four takes each, 8 s, loop off, prompt influence 0.35 (start) and 0.30 (load). 13.3 credits per take, about 107 for this car. All eight takes are in `Originals/`.

- Start: "Sporty executive saloon, 3.0 litre turbocharged straight six. Short electric starter whirr, engine catches with one crisp bark, then settles into a smooth silky idle for six seconds. Authentic close exhaust microphone recording, dry isolated car engine only."
- Load: "Sports saloon, 3.0 litre turbocharged straight six, smooth tightly spaced pulses, clear metallic singing exhaust tone with grip. Stationary engine already running held at constant 5000 rpm under steady heavy load, fixed pitch throughout. Authentic close exhaust microphone recording, dry isolated car only."

## Editing

`python -B Assets/Vehicles/Audio/Engines/Sources/police.py [out folder] Adler_Blitz` from the project root rebuilds the seven mono layers. The same script serves the three police cars; the values of each one are in its table.

- Torque and Exhaust: `load1`, pulse held at 67.1 Hz, its single loud order lowered so the others come up, 1.75 times faster.
- Intake: `load1`, 700 to 4600 Hz. Idle and the engine of KeyStart: `start1`, 1.2 times faster (65 Hz). The starter comes from `start4`.
- Bass is synthesised with sines at 59, 118 and 177 Hz. Shift is the file every car shares.
- KeyStart: the engine catches at **0.90 s**, which `IgnitionSeconds` in `PryorsCar.cpp` must match.
- The rider's stereo of Idle, Torque, Exhaust and Intake is in `Assets/Shared/Audio/Stereo/Engines_Adler_Blitz_<Layer>_Own.wav`. Its sides come from other takes of the same car, at the same levels as the approved engines, and the mono sum is the mono layer at 0.51.

## Levels

Mono PCM16 48 kHz, the same as the approved cars: Idle -22.4 dB RMS, Torque -16.6, Exhaust -15.4, Bass -13.7, Intake -15.9, KeyStart about -20.2, Shift -9.0.
