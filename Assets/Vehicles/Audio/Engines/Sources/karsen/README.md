# Engine of the Karsen Scout

Patrol saloon, 2.0 turbo inline four: even, clean and restrained. Main note 158 Hz at full rate, under the 180 Hz of the Tartan and with less treble. The user approved the sound on 2026-12-30 from the demo; not yet heard in the game.

## Requests

ElevenLabs `eleven_text_to_sound_v3`, 2026-12-30: two prompts, four takes each, 8 s, loop off, prompt influence 0.35 (start) and 0.30 (load). 13.3 credits per take, about 107 for this car. All eight takes are in `Originals/`.

- Start: "Mid-size patrol saloon, 2.0 litre turbocharged inline four, restrained clean exhaust. Short electric starter whirr, engine catches cleanly, then idles steadily for six seconds. Authentic close exhaust microphone recording, dry isolated car engine only."
- Load: "Clean mid-size saloon, 2.0 litre turbocharged inline four, smooth even firing pulses, tidy hollow exhaust note. Stationary engine already running held at constant 4000 rpm under steady load, fixed pitch throughout. Authentic close exhaust microphone recording, dry isolated car only."

## Editing

`python -B Assets/Vehicles/Audio/Engines/Sources/police.py [out folder] Karsen_Scout` from the project root rebuilds the seven mono layers. The same script serves the three police cars; the values of each one are in its table.

- Torque and Exhaust: `load4`, pulse held at 54.6 Hz, the even firing reinforced, 1.45 times faster.
- Intake: `load1`, 620 to 3600 Hz. Idle and KeyStart: `start1`, pulse 52 Hz.
- Bass is synthesised with sines at 48, 96 and 144 Hz. Shift is the file every car shares.
- KeyStart: the engine catches at **1.00 s**, which `IgnitionSeconds` in `PryorsCar.cpp` must match.
- The rider's stereo of Idle, Torque, Exhaust and Intake is in `Assets/Shared/Audio/Stereo/Engines_Karsen_Scout_<Layer>_Own.wav`. Its sides come from other takes of the same car, at the same levels as the approved engines, and the mono sum is the mono layer at 0.51.

## Levels

Mono PCM16 48 kHz, the same as the approved cars: Idle -22.4 dB RMS, Torque -16.6, Exhaust -15.4, Bass -13.7, Intake -15.9, KeyStart about -20.2, Shift -9.0.
