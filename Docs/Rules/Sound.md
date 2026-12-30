## Clean sounds by default

- Any sound in the game has only the main actions, with silence between them. Noise, clothing, room or extra layers only come in at the player's request. Follow the skill [pryors-sound](../../.agents/skills/pryors-sound/SKILL.md).

## Mandatory sound identity of the weapons

- Read and apply the [sound identity of the weapons](../../Docs/Identity/Weapon-Sound.md) before creating, reviewing or integrating any weapon sound in the game. The bank approved on 29 December 2026 is the mandatory standard for timbre, dynamics, stereo and synchronisation, for the thirteen firearms and for every new one.
- Import the approved takes from the FLAC files of each weapon and check the sample-by-sample match before integrating them into the game.

## Sounds in the world

- Every sound with a place in the world passes `PryorsSfx::Direction()` as its attenuation. Without one Unreal plays it centred, with no direction on stereo or surround.
- Another player's shot is heard up to 150 m, or 75 m with a silencer (`PryorsWeaponAudio::ShotReach`). The silencer of a Masterwork is lighter, 135 m, chosen by the player on 29 December 2026 (`PryorsWeaponLevels::SilencerReach`, TestZone only). The weapons that have one are in `PryorsWeaponLevels.h`. The visual sound option uses the same reach.
- Crouched footsteps are heard only by the player who makes them, and the visual sound option does not show them to others (asked by the player on 25 December 2026). Walking reaches 12 m and running 18 m (`FPryorsFootAudio::Reach`).
- Sounds built in code from raw samples, like the car doors, hood and boot, also pass `PryorsSfx::Route`. Without it they ignore the category volumes in Settings.
- Output follows the speaker layout set in Windows: stereo, 5.1 or 7.1. The game has no layout option of its own.
