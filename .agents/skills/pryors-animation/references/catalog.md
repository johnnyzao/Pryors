# Offline motion catalogue

Run from the PRYORS root. Search names with English keywords, exact identifiers or common Portuguese action words. Multiple terms must all match. Results are grouped by source, with five examples each by default.

```powershell
python -B .agents/skills/pryors-animation/scripts/catalog.py jump land
python -B .agents/skills/pryors-animation/scripts/catalog.py pistol reload --local
python -B .agents/skills/pryors-animation/scripts/catalog.py --source Quaternius --limit 0
```

- GASP scans the local GameAnimationSample project on each run. Set GASP_ROOT to override the project directory.
- Lyra combines a [pinned path inventory](https://github.com/johnlogostini/Lyra/tree/7e87d760560a05cd61069f725471d948f4ddb190) with a local scan. Set LYRA_ROOT to the licensed project directory containing Content. The default is E:/EpicGames/Samples/LyraStarterGame. Obtain Epic assets through Fab under the applicable terms. The inventory includes MM and MF candidates only. No Epic files are downloaded.
- Quaternius uses the [86 Standard entries](https://github.com/IAFahim/humanoid-clips/blob/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24/docs/phase3-retarget-parity.md) in two [CC0 FBX files](https://github.com/IAFahim/humanoid-clips/blob/c7623d3a27ae8fd0e0f89b4b7b123bfc68850c24/LICENSE.md). Record the model and take together. Run `python -B .agents/skills/pryors-animation/scripts/refresh_catalog.py --fetch` to rebuild both pinned lists and cache the verified FBX files under ~/.cache/pryors/quaternius. Omit --fetch to refresh metadata alone. Only refresh requires network access.

Local means the source file is present beyond pointer size. Reference means the file is unconfirmed locally. Name-based scans include montages (AM), poses and variants. Counts are candidates, not unique playable actions. Check the asset type, skeleton, root motion and contacts before use. A miss can reflect naming or coverage. Try a shorter English keyword and inspect the source before concluding the action is absent.
