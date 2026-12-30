# PRYORS · Sound identity of the weapons

**Approved and closed by the player on 29 December 2026, on all thirteen firearms.** This is also the direction for every firearm made from now on. It replaces the earlier banks, Direto 06 included. Do not change these sounds unasked and do not go back to the older ones.

The reference is what is in the game: `Assets/Equipment/Weapons/<ID>/Audio/Bank`. Listen to the weapon of the same class there before making or judging a new one.

## What a weapon sounds like

1. **The shot hits at once.** The boom leaves with the trigger, with no click before it. It starts within 8 ms and peaks within 60 ms, over a low punch that falls in pitch, with a short mechanical click just behind.
2. **The low end carries it.** Below 150 Hz sits 35 to 60% of the energy, from 150 Hz to 1 kHz most of the rest. The highs give the edge and are never shrill.
3. **It opens into the air.** Behind the hit comes a wide tail that only falls. It drops 40 dB in 1 to 2.5 s, and takes up to 3.7 s on the heaviest weapons. A shot never stops dead and never has a second hit in its tail.
4. **Stereo for whoever fires.** The hit is centred and the tail spreads to both sides. The sum in mono loses no punch.
5. **Each weapon is itself.** Its own pitch, low punch, click, timbre and length of tail. Heavy weapons are lower and longer, small ones shorter and drier.
6. **The silencer is another recording.** It is never the open shot turned down. The boom goes, a tight body between 150 Hz and 1 kHz stays, with the action of the weapon audible, about 5 to 6 dB below the open shot.
7. **A reload is many small pieces of metal.** Three phases: magazine out, magazine in, bolt. Each has several separate ticks about 25 to 35 ms apart, mostly above 1 kHz, with the ring of real metal and silence between phases. Never one blurred thud per phase.
8. **The last round speaks.** The shot that empties the magazine carries a light metal layer. The trigger on an empty chamber is a small dry click.
9. **The case lands.** Each empty case rings once, from its first contact with the ground, light and small. The R-38 drops its six in the reload. The player asked for it on 29 December 2026, and it replaces the older rule of silent cases. On 30 December the player found them far too loud and turning around the head: a case is a background sound from below. It plays at the place where it fell, from a single point, dull above 4.5 kHz, and never follows the player: full within 4 m of the camera, where it is while the player stands, then almost 3 dB less for every metre walked away, silent at 18 m. The falling cases inside the reload take of the R-38 follow the same rule.
10. **No take repeats.** Five shots, five silenced shots and three of each handling sound. The same take never plays twice in a row.

No cloth, breath, voice, hiss or synthetic tone.

## Timing

A take starts with the reload cycle and plays at its own speed. The main contact of each phase lands on the gesture. Its tail may outlast the gesture. The durations are in `PryorsFps::ReloadTimes`, and `PryorsFps::ReloadContacts` holds the contacts as shares of the cycle. The longer reloads were asked by the player on 29 December 2026.

A Masterwork reloads faster. Its take is never sped up: each contact is a piece of the same take that starts earlier, on its place in the gesture (`PryorsFps::ReloadPiece`).

| Weapon | Cycle (s) | Contacts from the start of the cycle (s) |
| --- | --- | --- |
| MK4-A, VX-9 | 2.3 | 0.53 out, 1.63 in |
| MX7 | 2.6 | 0.60 out, 1.85 in |
| T-45, LB-6 | 2.4 | 0.55 out, 1.70 in |
| KA-47 | 2.4 | 0.55 out, 1.75 in |
| PX9-S | 2.2 | 0.51 out, 1.61 in |
| Desert Hawk | 2.3 | 0.53 out, 1.68 in |
| GR-12 | 2.3 | 0.67 out, 1.63 in. From empty 0.61 out, 1.45 in and the handle closed at 1.93 |
| AWX | 2.8 | 0.672 out, 1.960 in, 2.450 bolt back, 2.688 closed |
| G-200 | 5.0 | 2.95 and 3.6 for the two main contacts of the belt, 3.9 for the bolt |
| R-38 | 2.5 | cases from 0.31, cylinder closed at 1.825 |
| R-880 | 0.55 | 0.407 for each shell |

The magazine weapons sound the bolt at the end of every reload. The hand shows it: it seats the magazine, pulls the charging handle on the first tick and lets it go on the last (`PryorsPullReload.h`). The MK4-A was approved on 29 December 2026, and the VX-9, MX7, KA-47, PX9-S and Desert Hawk on 30 December. On the pistols the hand works the slide while the weapon waits low. The T-45, LB-6 and G-200 have no handle in the model and keep only the sound. The R-880 pump knocks at 0.167 and 0.375 s of its own take and the AWX bolt between shots at 0.29 and 0.53 s, on the hand.

## Levels

Loudest 100 ms after the game compressor. The table is in [PryorsWeaponBank.inl](../../Source/Pryors/Audio/PryorsWeaponBank.inl). The files are peak normalised and never carry a level of their own.

| Sound | Level |
| --- | --- |
| Shot | −9 to −12 LUFS, the level each weapon already had |
| Silenced shot | −14 to −19 |
| Pump and bolt between shots | −18 |
| Reload | −20 |
| Dry fire | −22 |
| Case on the ground | −40, dulled |

- The player's own shot never drops when it hits or kills. If a confirmation gets covered, adjust the confirmation.
- A reload gives way to a hit or kill confirmation, as before.
- Up to two cases ring at once.
- Up to ten shot tails of one player overlap. The oldest leaves in 150 ms, which changes a burst by less than 0.2 dB.

## What the others hear

Mono takes at the weapon's owner, never the stereo ones. Shots reach 150 m, or 75 m with a silencer (135 m on a Masterwork that brings one), and reloads 20 m, with the levels and curves the game already had. Others hear the standard reload, so the round count stays private. The empty click, the last round, the cases and the AWX bolt between shots are heard only by the owner.

## A new weapon

1. Pick the approved weapon of the same class and measure it: energy per band, fall of the tail, width, ticks of the reload.
2. Generate in ElevenLabs (`eleven_text_to_sound_v3`), one physical event per prompt: close shot, body, open tail, silenced shot, magazine out, magazine in, bolt back, bolt forward, dry click. Ask for several takes of each. Every sound in the bank comes from these recordings.
3. Build the shot in layers: hit, low punch, click, tail. Give it a pitch, a click and a tail that no other weapon has.
4. Build the reload tick by tick on the contacts of its own animation.
5. Match the levels above through the game compressor, compare it side by side with the approved weapon of its class and wait for the player's approval.
6. Save lossless FLAC, PCM16 at 48 kHz, in `Audio/Bank`: `<ID>_<Cue>_<n>.flac` in stereo and `<ID>_<Cue>World_<n>.flac` in mono. Add its row to the table and import it.

## Import and check

```powershell
python Tools/Audio/unpack_weapon_bank.py
```

Then run [import_weapon_bank.py](../../Tools/Audio/import_weapon_bank.py) through the Python commandlet. `-only=KA47` limits it to one weapon, `-cue=Case` to one kind of sound, and `-BankVerify` only compares the saved packages with the sources, sample by sample. `python Tests/test_weapon_bank.py` checks the files, the table, the packages and the timing.

## Impacts

The contacts with wall, metal, wood and glass and the impacts on the body are separate from the weapons. **Polpa**, from the [Impacts 02 bank](Impacts02/bank.js), stays for head and body ([credits](Impacts02/credits.txt)).
