# Pipas lobby scenery

## Review status

The player approved the Miradouro background layout on 26 December 2026. That approval covers the hill terrain, the cut-out scenery cards and the composition of Porto/Gaia and the bridge. It does not approve the remaining ground finish or the wider visual direction of the lobby. Keep the approved background confined to Pipas. See [Miradouro](Miradouro/README.md) for its source and integration record.

## Source

The three horizon layers and five ground pictures in `Textures/` were generated for Pryors with GPT Image through Codex on 25 December 2026. They contain no third-party source material. They are project artwork with no external licence. Keep the 8K panorama files and the original-size ground pictures here as the source files.

| File | Dimensions | Use and projection |
|---|---:|---|
| `panorama_far_v2_8k.png` | 8192 × 546 | Transparent far hills, full 360° ring |
| `panorama_city_v2_8k.png` | 8192 × 546 | Transparent Porto/Gaia skyline, full 360° ring |
| `panorama_near_v2_8k.png` | 8192 × 546 | Transparent foreground vegetation, full 360° ring |
| `ground_earth.png` | 2048 × 2048 | Worn gravel inside the cinema yard |
| `ground_grass.png` | 2048 × 2048 | Grass across the surrounding field |
| `ground_tire_tracks.png` | 2048 × 2048 | Tire-worn parking bays |
| `ground_transition.png` | 2048 × 683 | Grass-to-earth transition around the yard |
| `ground_edge.png` | 2048 × 683 | Concrete-to-earth approach road |

The images are Base Color only. The ground materials use roughness 0.92 and metallic 0. The closest approved local material sets were checked in `Assets/Shared/Materials/` and `Assets/Environments/Street/Ground/`. These provisional pictures define the current Pipas colour and transition study, but do not include matching normal and ORM maps, so the ground uses the documented flat rough surface until the player reviews the study and an in-game comparison shows whether extra maps are needed.

## Earlier panorama and ground study

`Tools/import_pipas.py` imports these earlier textures with BC7 compression. The panorama material is unlit, two-sided and masked, with adjustable U and V scales. Its mask cutoff is 0.08 and the material supports instanced static meshes. The ground master material also exposes U and V scale parameters.

The three panorama layers remain as a fallback while the Miradouro meshes are unavailable. They sit at 400 m, 520 m and 660 m. The existing ground pictures remain in the asset library for the earlier surface study. The runtime Pipas apron continues to use shared ground materials. The previous projection values are authored scales, not a scan of real-world measurements.

The 54 × 62 m apron uses `M_Pipas_Apron`. Rebuild it with `Tools/pipas_apron.py` in the Unreal Python commandlet with `-AllowCommandletRendering -RenderOffscreen`. It reuses the neighbourhood's `M_Ground_Pad` grass projection, noise and earth maps, with the original 4.37 × 4.385 m road projection in the centre. The irregular verge blends colour, normals, roughness and occlusion inside the level slab. Its two openings follow the access lanes. The same material follows the two Miradouro road centre lines on the valley mesh. The minimum distance to the segments blends earth and turf continuously across the bends and yard boundary. The elevated road ribbon and thin access blocks are only used if the material is unavailable. Driving colliders, map trigger and lighting stay unchanged. Check rim14 through rim17 with Pryors.TestLobbyRim for both approaches and returns.

The SnackBar roof name is runtime text from `PryorsMatine::Name()`, including when the imported SnackBar mesh is present. The baked `MATINÉ` mesh letters were removed from all three LODs; the current `PIPAS` lettering remains provisional with the rest of this study.

The hashes below identify the source images used by the earlier importer.

| File | SHA-256 |
|---|---|
| `ground_earth.png` | `40aa8edbe0cc51f13648381c278c5fdb735ec1915912d5565530d6b1ffe8a1b9` |
| `ground_edge.png` | `44a65b1b7da9330fa1ab55270be2f15121d76d1dd21ad2211875f7ca51fed37b` |
| `ground_grass.png` | `358cad5832e734fadd429eb896b32528b38f07c3c919d0747f2deba9346d6076` |
| `ground_tire_tracks.png` | `ba4c9d97af2e1d85bc7b9bfa804013226c7ed99955b9a7729d74fb6ad422e962` |
| `ground_transition.png` | `6a55d0417f2aaec19ff0079753d4c49e7c0e72c8061e8a8f01f389d4367f79d8` |
| `panorama_city_v2_8k.png` | `f6942fb9f08d4a1064d4a7a7cf403469f2ec44f98ab64f046cb2f7a0098316a0` |
| `panorama_far_v2_8k.png` | `42feb87b939945fd295ee32b916e02b20472b95f7925bdab1eae8fcba3ae6f2d` |
| `panorama_near_v2_8k.png` | `9e00b6e10719124864e832f63f9bcc3ed0249d0655cb49345f512f57f17f1deb` |
