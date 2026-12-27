# Team and fleet audio

The player approved the fifteen preselected proposals in the 0.7.5 listening study. The WAV masters are byte-for-byte copies. The recordings are original ElevenLabs Sound Effects V3 takes. No reference game audio is in the bank. See recipes.json for the selected takes, generation identifiers, prompts, hashes and playback gains. Recipe numbers follow the listening study (1 Direct, 2 Cinema, 3 Short, 4 Soft, 5 Firm).

Use python -B Assets/Shared/Audio/TeamAndFleet/verify.py to rebuild the approved sample arrays in memory from the selected raw takes and compare them to the masters. The spanner uses its own repeated hammer attack. The motorcycle fall combines simultaneous latch, metal and switch contacts because the original fall takes were almost silent.

Import with Tools/Audio/import_support.py -PryorsTeamFleet. Run again with -PryorsVerifySupport for an independent readback. All 15 waves are inline mono PCM16, 48 kHz, unity pitch and volume. Only the two horns and the engine fire loop. Their seams use the sustained part of the recording.

| Events | Source and trigger |
|---|---|
| 01–02 | Only the author and allies receive a directional mark. The server confirms a visible opponent for danger. Neither mark follows the target. Removing a mark is silent. |
| 03–04 | A fresh dressing and a successful assisted rise at the patient's chest. No completion for interruption or self-recovery. |
| 05–06 | Hold the rebindable horn key (default L) at the wheel. The horn moves with the front of the vehicle. Leave the ferry cue alone. |
| 07–08 | Paint at the panel and wrench at the wheel after the server accepts a changed build. Draft changes are silent. |
| 09 | Burning car, attached at the engine. Keep the existing initial wreck burst. |
| 10–11 | Stationary motorcycle dismount and lateral ground contact. |
| 12–15 | The Hauler doors and Goliath tailgate use the existing motion boundaries, including automatic closure. The other cars retain the original pair. |

Tests/lot_four_squad.py and Tests/lot_four_vehicles.py exercise replication. Tests/team_fleet_stereo.py records the mixer while the source changes side, goes out of range, returns and stops. Run each with Tools/RunTest.py.
