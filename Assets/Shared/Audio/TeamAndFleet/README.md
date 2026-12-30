# Team and fleet audio

The player approved the fifteen preselected proposals in the 0.7.5 listening study. The WAV masters are byte-for-byte copies. The recordings are original ElevenLabs Sound Effects V3 takes. No reference game audio is in the bank. See recipes.json for the selected takes, generation identifiers, prompts, hashes and playback gains. Recipe numbers follow the listening study (1 Direct, 2 Cinema, 3 Short, 4 Soft, 5 Firm).

Use python -B Assets/Shared/Audio/TeamAndFleet/verify.py to rebuild the approved sample arrays in memory from the selected raw takes and compare them to the masters. The spanner uses its own repeated hammer attack. The motorcycle fall combines simultaneous latch, metal and switch contacts because the original fall takes were almost silent.

Import with Tools/Audio/import_support.py -PryorsTeamFleet. Run again with -PryorsVerifySupport for an independent readback. All 16 waves are inline mono PCM16, 48 kHz, unity pitch and volume. Only the two horns, the engine fire and the police siren loop. Their seams use the sustained part of the recording.

| Events | Source and trigger |
|---|---|
| 01–02 | Only the author and allies receive a directional mark. The server confirms a visible opponent for danger. Neither mark follows the target. Removing a mark is silent. |
| 03–04 | A fresh dressing and a successful assisted rise at the patient's chest. No completion for interruption or self-recovery. |
| 05–06 | Hold the rebindable horn key (default L) at the wheel. The horn moves with the front of the vehicle. Leave the ferry cue alone. |
| 07–08 | Paint at the panel and wrench at the wheel after the server accepts a changed build. Draft changes are silent. |
| 09 | Burning car, attached at the engine. Keep the existing initial wreck burst. |
| 10–11 | Stationary motorcycle dismount and lateral ground contact. |
| 12–15 | The Hauler doors and Goliath tailgate use the existing motion boundaries, including automatic closure. The other cars retain the original pair. |

## Police siren

`TF_PoliceSiren.wav` was made for the three police cars and approved by the player on 30 December 2026. Do not change it. Two electronic notes alternate, 435 and 581 Hz, 0.7 s each, 2.8 s per loop. It is lower and slower than the house siren. The source is take `raw/16_3.mp3`, ElevenLabs Sound Effects V3, generation `jamzHIDrdUVOzBjJxEBh`, 8 s, influence 0.6: "European police patrol car electronic siren, two steady alternating tones, low then slightly higher, slow hi-lo, constant level, close-mic, dry". Run `python -B Assets/Shared/Audio/TeamAndFleet/siren.py` to rebuild the loop from the take and compare it to the master.

Tests/lot_four_squad.py and Tests/lot_four_vehicles.py exercise replication. Tests/team_fleet_stereo.py records the mixer while the source changes side, goes out of range, returns and stops. Run each with Tools/RunTest.py.
