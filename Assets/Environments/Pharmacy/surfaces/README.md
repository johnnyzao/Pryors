# PRYORS pharmacy material handoff

This folder is the isolated PBR study for the pharmacy. It contains no engine import, storefront model, or player approval. The coordinator owns scene assembly and TestZone validation. The references and the separate wear decisions are in [CONTROL.md](CONTROL.md).

## Use

Import `mat(key)` and `span(key)` from [surfaces.py](surfaces.py). Assign the shared material and divide UV coordinates in metres by the two span values. The front or side surface needs a consistent physical projection across pieces. The name in Blender is `Pharmacy_<key>`. The final scene must have no `construction` materials. The controls only exist if the entire manifest is missing.

[manifest.json](manifest.json) has one entry per material, including PNG paths relative to this directory, tile spans in metres, SHA-256 digests, opacity and neutral tint. Use `python -B make.py manifest` only if a map has been replaced. All tints are applied at source. Base colour is sRGB. ORM is linear, with occlusion in R, roughness in G and metallic in B. Every normal in maps/ is tangent-space OpenGL. Flip green once on Unreal import, use normal-map compression and disable sRGB for both data maps. Do not flip the input PNG first. The source glass is translucent at 18%. The native shop uses 14% to keep the shelf stock legible. Reflection, lighting and occlusion from other geometry belong in the engine.

| Key | Metres per UV interval | Source and variation |
|---|---|---|
| granite, plinth | 0.8 × 0.8, 1.6 × 0.55 | Project Dock07/stone with physical quartz, mica and stained mineral masks. The lower strip adds splash and low damp only. |
| render, plaster | 3 × 3 | Dock07/wall from [Poly Haven plastered_wall](https://polyhaven.com/a/plastered_wall), CC0 1.0. Two limewash tones and roughness variation. |
| azulejo | 1.2 × 1.2 | Original 8 × 8 chamfered 15 cm ceramic bake. Glaze, radial flowers, ochre centres, corner leaves and mortar are separate in the recipe. |
| sidewalk | 1.667 × 1.386 | Local approved Street/Ground setts and the scale in tex/sizes.json, unchanged. Curved rows in the local library differ slightly from the straighter rows in the street concept. |
| asphalt | 3 × 3 | Optional Dock07/road from [Poly Haven asphalt_02](https://polyhaven.com/a/asphalt_02), CC0 1.0. The street can retain its current road. |
| roof | 2 × 2 | Shared/Town RoofTile, project procedural, muted clay tint. Source DirectX normal is converted to OpenGL in make.py. Blender +V points uphill. |
| wood, boards | 1.2 × 0.6, 1.2 × 0.8 | Original directional growth, pores and varnished grain. Wood follows U. The counter front follows V and includes low scuffing. |
| paint, green, fascia | 1 × 1, 1 × 1, 2.5 × 0.6 | Project Dock07/paint and navy, retinted to ivory or bottle enamel. The fascia alone carries top runoff, deposit and exposed bottom lip. |
| steel, iron, rubber | 1 × 1 | Project Dock07/steel, lamp and rubber. Metallic steel, blackened iron with paint and dark flexible seals. |
| floor | 2.4 × 2.4 | Original 6 × 6 chamfered 40 cm tile bake with buff aggregate, narrow joints and glaze. |
| glass | 1.6 × 1.6 | Project Dock07/glass grain, reduced contrast and unbaked reflections. |

Use plinth, fascia and boards as horizontal strips. U repeats and V runs from 0 at the lower edge to 1 at the upper edge. Keep these out of the side faces when their V coordinate crosses that interval. The glass alpha is in the material. The PNG has no transparency.

## Rebuild

On 2026-12-27 the original local VTD installation was absent. The isolated copy restored the Python tools and library of [VibeTextureDesigner 0.1.0 at cd2ed2f](https://github.com/ViniCortez/VibeTextureDesigner/tree/cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28) under the [MIT licence](vtd/LICENSE), Copyright 2026 Cortez Productions. The layer_composite.py digest matches the pinned local copy. The neutral flat projection in flat/ comes from the same project toolchain, via output/vegetacao-vtd-01/flat. No wardrobe images or external scans were introduced. Dock07 provenance and original recipes are in Assets/Shared/Materials. Preserve these source folders.

For a full recipe rebuild, restore the pinned VTD tools and library under `vtd/`. The maps, licence and flat inputs are included here. The scene and its engine importer can use the existing maps directly. Run in this directory with Blender 4.5.15 LTS and system Python with NumPy, OpenCV and Pillow. Use the actual project root for the height script.

```powershell
blender -b --factory-startup --threads 4 --python-exit-code 1 -P panels.py -P ../../../../.agents/skills/pryors-3d-assets/scripts/height.py -- heights
python -B make.py
python -B vtd/tools/layer_composite.py recipes/fascia/recipe.json --out checks/fascia --preview 512
blender -b --factory-startup --threads 4 --python-exit-code 1 -P check.py
python -B ../../../../.agents/skills/pryors-3d-assets/scripts/verify.py checks/test.glb
python -B ../../../../.agents/skills/pryors-3d-assets/scripts/validate-materials.py checks/test.glb
python -B ../../../../.agents/skills/pryors-3d-assets/scripts/detail.py checks/test.glb
```

The bake is the high-resolution ceramic relief only. No high-detail tiles enter the final scene. The script calls the VTD Python compositor directly for the five layered sets, uses its OpenGL height normals for new relief, and packs the three linear channels with NumPy. Its layer recipes, regenerated source masks and coverage reports are in recipes/. Minor variation in GPU lighting is expected between environments.

## Technical checks

The 54 delivery maps total 42,766,786 bytes on disk with optional asphalt. This is separate from runtime GPU memory. The isolated test has 18 quads and 36 triangles. Blender reopened the packed source with all 54 maps and imported the standalone GLB with all 18 surfaces. The GLB has 18 active occlusion links, one for each ORM. Both project map checkers passed. Khronos glTF Validator 2.0.0-dev.3.10 reported zero errors, warnings or informational issues. Original logs are in the local run at output/pharmacy-gaia-01/surfaces/.

Review the two lighting angles in [diffuse](checks/diffuse.png) and [grazing](checks/grazing.png). Each row follows manifest order. The three strips are shown at a common square height to expose the full wear gradient. The sheet is a technical check, not an engine capture. The grain and gloss respond to the light and the floor and facade joints remain visible.

The following low readings from detail.py were reviewed. The thresholds measure variation over a one-metre sample rather than the assembled shop.

* The plinth shade spread rounds to 0.12. The grain is already distinct and splash masks remain visible. Rendering and plaster use even limewash and the original wall's neutral occlusion, with no folds that warrant painted darkness. The optional asphalt retains the existing source occlusion.
* Wood has a shallow pore response. The varnished boards have 1.76° average relief and narrow pore occlusion. Deep panel joints and seams come from the counter mesh. The floor's 2.63° average is dominated by glazed faces and its narrow grout occupies less than 5% of the sample. Joint contrast is verified in both captures.
* The enamel of paint, green, fascia and iron is smooth with limited dye variation. The fascia retains the slight rain streaks at its upper edge. Steel has brushed, near-smooth highlights. Rubber remains a dark, low-contrast seal. No extra occlusion is introduced on intact sheet stock.
* Clear glass is a deliberately thin, 18% opaque tint with a 256² map at 160 texels per metre. It has no painted detail, glazing marks or baked reflections. Its low relief, shade, gloss and colour spread avoid hiding the stock behind it. Sorting and reflections need review on the assembled storefront.
