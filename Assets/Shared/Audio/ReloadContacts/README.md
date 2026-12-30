# Weapon reload contacts

Withdrawn on 29 December 2026. The game uses the [weapon bank](../../../../Docs/Identity/Weapon-Sound.md). This page only documents the older files. Mono PCM16 at 48 kHz. Keep pitch and asset volume at unity. The R-880 uses the same shell seating contact in both states. Its pump after firing has a separate pair of contacts. AWX reads the original Direto 06 master from Assets/Equipment/Weapons/AWX/Audio/Approved/AWX_Reload.wav. Only the spacing changes. The two cuts in the decay are at low-amplitude sample boundaries.

## Approved replacements

PX9-S Cinema, R-38 Soft, T-45 Cinema, KA-47 round two Direct and MK4-A round two Latch replace the previous edits. The T-45 retains its original seating from 0.5 s onward. Each weapon stores the approved PCM master, selected ElevenLabs V2 source takes, prompts, credits and sample timing in `Audio/Approved/Reload`. Run align.py to copy these five without processing. The original trial builder still reproduces the older trial sources. Import with Tools/Audio/import_support.py -PryorsReloadContacts.

## Archived 0.7.5 selections

| Master | Mix | Preview contact seconds |
|---|---|---|
| Reload_MK4A | Direto 06 | 0.25, 0.83333 |
| Reload_KA47 | Direto 06 | 0.29167, 0.95833 |
| Reload_PX9S | Macio | 0.20833, 0.66667 |
| Reload_MX7 | Direto | 0.16667, 0.58333 |
| Reload_R880 | Direto | 0.16667, 0.375 |
| Reload_R880_Empty | Direto | 0.04167, 0.16667, 0.375 |
| Reload_R880_Pump | Cinema | 0.16667, 0.375 |

MK4-A and KA-47 use the archived Direto 06 sources with only the silence between contacts adjusted. For the other five use clean_sound.py mix with the recipes in recipes.json, fade the final 1200 samples with a squared cosine and restore the target loudness. See recipes.json for the selected ElevenLabs V3 takes. The retention contact comes from the end of 09_4. Import with Tools/Audio/import_support.py -PryorsReloadContacts.

T-45, LB-6 and G-200 were approved on 27 December 2026. Their files are exact copies of `Assets/Equipment/Weapons/<ID>/Audio/Chosen/<ID>_Reload.wav`, already on the game clock, so the original trial workflow left them alone. Rebuild them with Tools/Audio/build_trial_sounds.py. The R-38 follows the same rule: Redondo in three parts, with the hit Duro for the six cases, approved on 28 December 2026.

## Game timing

The masters folder preserves the earlier seven listening choices. Run align.py to reproduce the runtime WAV files beside it. The pump keeps the approved timing. The other files place the existing attacks on the animated contacts without changing pitch or gain. The shell insertion tail fades over its final 8 ms to leave a silent gap before the catch.

| Weapon | Contacts from cycle start (s) |
|---|---|
| AWX | 0.672, 1.960, 2.450, 2.688 |
| MK4-A, MX7, T-45 and LB-6 | 0.3036, 0.9372 |
| KA-47 and G-200 | 0.3036, 0.9636 |
| PX9-S | 0.2415, 0.7665 |
| R-38 | 0.1755, 0.310, 0.567, 0.766 |
| R-880 | 0.407, 0.506, plus 0.04167 at empty entry |

Use -PryorsVerifySupport with -PryorsReloadContacts for a read-only PCM comparison.
