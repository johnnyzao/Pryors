# Engine of the Stahl Vektor

High-power estate, 4.0 twin-turbo V8: the deepest and strongest of the three, with uneven pulses. Main note 102 Hz at full rate, under the Stern (119 Hz) and the Koloss (144 Hz). The user approved the sound on 2026-12-30 from the demo; not yet heard in the game.

## Requests

ElevenLabs `eleven_text_to_sound_v3`, 2026-12-30: two prompts, four takes each, 8 s, loop off, prompt influence 0.35 (start) and 0.30 (load). 13.3 credits per take, about 107 for this car. All eight takes are in `Originals/`.

- Start: "High performance estate car, 4.0 litre twin-turbo V8, deep strong open exhaust. Short electric starter whirr, engine fires with one heavy bark, then idles with a slow deep burble for six seconds. Authentic close exhaust microphone recording, dry isolated car engine only."
- Load: "High performance 4.0 litre twin-turbo V8, deep powerful throaty exhaust with clear uneven V8 pulses and strong bass. Stationary engine already running held at constant 3500 rpm under steady heavy load, fixed pitch throughout. Authentic close exhaust microphone recording, dry isolated car only."

## Editing

`python -B Assets/Vehicles/Audio/Engines/Sources/police.py [out folder] Stahl_Vektor` from the project root rebuilds the seven mono layers. The same script serves the three police cars; the values of each one are in its table.

- Torque and Exhaust: `load1`, pulse held at 42.6 Hz, half orders kept, 1.2 times faster.
- Intake: `load4`, 480 to 2800 Hz. Idle and KeyStart: `start2`, slowed to 0.86 (36 Hz), with a stronger catch.
- Bass is synthesised with sines at 41, 82 and 123 Hz. Shift is the file every car shares.
- KeyStart: the engine catches at **0.85 s**, which `IgnitionSeconds` in `PryorsCar.cpp` must match.
- The rider's stereo of Idle, Torque, Exhaust and Intake is in `Assets/Shared/Audio/Stereo/Engines_Stahl_Vektor_<Layer>_Own.wav`. Its sides come from other takes of the same car, at the same levels as the approved engines, and the mono sum is the mono layer at 0.51.

## Levels

Mono PCM16 48 kHz, the same as the approved cars: Idle -22.4 dB RMS, Torque -16.6, Exhaust -15.4, Bass -13.7, Intake -15.9, KeyStart about -20.2, Shift -9.0.
