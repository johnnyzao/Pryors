# Heist sounds

The player approved these fourteen cues. Play the mono 48 kHz PCM16 masters at pitch 1 and gain 0.14 in the world. Stop the looping cues as soon as the corresponding state ends. Only the alarm bell includes silence between cycles.

| File | Action | Mix | Seconds | Loop |
| --- | --- | --- | ---: | --- |
| Heist_A1 | Mount drill | Cinema | 0.7 | No |
| Heist_A2 | Drill steel | Direto | 18 | Yes |
| Heist_A3 | Drill jam | Curto | 0.6 | No |
| Heist_A4 | Drill restart | Direto | 0.5 | No |
| Heist_A5 | Bolt release | Cinema | 0.7 | No |
| Heist_B1 | Vault opening | Cinema | 2.4 | No |
| Heist_B2 | Grille opening | Direto | 0.8 | No |
| Heist_B3 | Grille closing | Direto | 0.6 | No |
| Heist_C1 | Alarm bell | Curto | 0.8 | Yes |
| Heist_C2 | Alarm switch | Direto | 0.5 | No |
| Heist_C3 | Camera breaker | Cinema | 0.5 | No |
| Heist_D1 | Register drawer | Firme | 0.7 | No |
| Heist_D2 | Steel lid opening | Direto | 0.95 | No |
| Heist_D3 | Steel lid closing | Direto | 0.8 | No |

## Contacts and sources

- The bracket seats at 0.20 and 0.50 s. The drill uses overlapping strips of the same motor with small speed and pressure changes. Five complete cycles take 90 s.
- The vault releases at 0.09 s, rolls from 0.43 s and hits its stop at 2.06 s. The register drawer stops at 0.30 s.
- The steel lid comes free at 0.06 s and hits the backstop at 0.52 s. The closing impact lands at 0.12 s.
- [Manifest](manifest.json) records the approved master hashes and the selected [ElevenLabs takes](https://elevenlabs.io/app/flows/BT5097nIrqoqvlZ65bvU). The other steel recordings come from the [locker](../Locker/README.md) and [garage](../GarageDoors/README.md) sessions. Check the plan rights before commercial release.

Run `python -B Assets/Shared/Audio/Heists/rebuild.py output/heists-check` from the project root to reconstruct the selection and check the master hashes. The approved WAV files are the import sources. Use `Tools/Audio/import_support.py` in Unreal with `-PryorsHeists`. Add `-PryorsVerifySupport` to re-export the saved assets and compare samples, loop flags, volume and pitch.
