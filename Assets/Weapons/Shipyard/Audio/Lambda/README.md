# PRY · Lambda

## Impacts 02 · Rutura

[Sound bank](../../../../../Docs/Identity/Impacts02/bank.js) · [Credits](../../../../../Docs/Identity/Impacts02/credits.txt)

Five pairs of head and body impacts were compared. Polpa was approved. The listening gallery was removed on 28 December 2026.

| Pair | Head | Body |
| --- | --- | --- |
| Rutura | Snap and short projection | Compression and fabric |
| Pressão | Longer low burst | Deep thump |
| Rasgo | Quick break with fibres | Fabric tearing |
| Polpa | Splashes and longer drops | Wet, muffled impact |
| Bruto | Two snaps close together | Heavy thump with a tear |

## Integration and sources

The game uses Estalo for the shots of the seven weapons and for the four materials. Polpa was approved for head and body. The reloads use the nine approved WAVs of Direto 06, with mechanical recordings and occasional Polpa texture. The reload keeps the original speed of the WAV and adjusts the start to the duration of the animation. The [sound identity of the weapons](../../../../../Docs/Identity/Weapon-Sound.md) holds the complete selection and the sources.

Run `import_pulp.py` with the Unreal `pythonscript` commandlet to import the reloads from the identity archive. The importer confirms the SHA-256 of the WAVs, imports in PCM and compares the samples exported by Unreal. Use `-PryVerifyWeaponAudio` to verify the saved assets. The option `-PryIncludePolpaImpacts` adds the four impact WAVs from `Docs/Identity/Impacts02/bank.js`. The script `pulp_reload.py` produces the historical version that serves as a reference in the selection.

The practice bank and the gallery bank have different formats. The practice imports 200 assets through `Assets/Weapons/Shipyard/Audio/Lambda/import_ue.py` from the bank created by `Assets/Weapons/Shipyard/Audio/Lambda/studio.py`. The gallery shares the Estalo tracks between the five proposals and changes only the two takes of each zone. The files in `Assets/Weapons/Shipyard/Audio/Lambda/Gallery/` are production templates.

## Verification

From the Pryors root, use Python 3.11 or later with NumPy and SciPy.

```powershell
python -B Tests/test_lambda_audio.py
```

## Mastered (13 December 2026)

`Mastered/` holds the shots (`Lambda0_shot*`), the surface impacts (`Lambda0_wall/metal/glass/wood`) and the Polpa impacts (`Pulp_body/head`) that are imported in `/Game/Pryors/Audio`. They were exported from Unreal and mastered with `Tools/Audio/master_loudness.py`: gain, limiter with look-ahead at -1 dBFS and at most 12 dB of peak reduction. The momentary loudness targets (BS.1770, mono in the centre, unity gain) are -13.5 LUFS for the shots, -21.5 LUFS for the surface impacts and -19.5 LUFS for the Polpa impacts. The playback gain depends on the sound and the distance. In Unreal, the fixed input gain is ×2. The compressor and the limiter at −1.5 dBFS act before the **Master volume** control.
