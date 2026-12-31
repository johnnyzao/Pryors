# Flash confirmation · Fibra

The player selected 05 Fibra with the white cutout on 27 December 2026. The SoundWave path is `/Game/Pryors/Audio/FlashConfirmation/Fibra.Fibra`.

Play one local confirmation for the thrower when a flash affects another player. No confirmation for a miss or self-only exposure. Keep the spatial blast separate. The browser comparison used an experimental 170 ms offset after the start of the blast. That offset is not part of this WAV.

## Master

Fibra.wav is the unchanged preview master, mono PCM16, 48 kHz, 14,400 samples (300 ms), one contact, measured at −18.0 dB with the project 100 ms K-weighted meter. SHA-256 BB13F82994EE201F40B49371572CF4B1A63E8118E9E6C0AE8E43995EC921F9CE.

## Import and verify

Use the project test queue with Unreal 5.9. For import, omit `-PryorsVerifySupport` from the command below. Run the full command in a fresh process to check the saved package. It verifies inline PCM, no loop, unity volume and pitch, and all samples within one quantisation step of the master after Unreal's WAV export.

```powershell
python Tools/RunTest.py -n 1 -- "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$PWD/Pryors.uproject" -run=pythonscript "-script=$PWD/Tools/Audio/import_support.py" -NullRHI -NoSound -NoLiveCoding -unattended -nop4 -NoAnalytics '-ini:Engine:[AudioImporter]:EnableUEWavComp=False' -PryorsFlashConfirmation -PryorsVerifySupport "-abslog=$PWD/output/fibra-verify.log"
```

## Provenance and recipe

Original ElevenLabs sound effects, flow T1rlwyAHiIJ0wKBu2QFR, model eleven_text_to_sound_v2, 0.6 seconds with prompt influence 0.5 and looping off. Only the selected master is archived. The two simultaneous source components were generated from text. No external game recording is in the mix.

- e4, generation jGSD9ZX3UIzfnLBMz65z, source SHA-256 F4219D2870E0D8791CE88A9A69235E0243DC3F8FF8B3ABB4301DA601CD4E42F8. Prompt “A thick stack of stiff playing cards flicked hard against the palm once, crunchy papery slap with a short brushed decay, snappy impact confirmation, close mic dry”.
- c3, generation BVPCPB5EOUNMYTqiZ3IU, source SHA-256 CB74DA0D83847A6CA8B7DFA4A3B0074640B7D44475955DDF6C31E3C948DF2992. Prompt “Crisp physical hit feedback, a thick sheet of packed ice snaps under pressure once, sharp granular rip collapsing into a short low crack, close mic dry”.

To reproduce with the original MP3s in raw2 next to the recipe, use the mix command of .agents/skills/pryors-sound/scripts/clean_sound.py. The approved output is v2-5-flash-A.wav.

```json
{"name":"v2-5","raw":"raw2","seconds":0.3,"takes":1,"loudness":-18,"actions":[{"at":0.022,"files":["e4"],"pre":0.02,"post":0.125},{"at":0.022,"files":["c3"],"pre":0.018,"post":0.09,"db":-6}],"versions":{"flash":{"tone":2,"lowpass":7800}}}
```
