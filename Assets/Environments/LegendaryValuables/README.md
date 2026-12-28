# Watchmaker's jewellery case

Approved with the house on 27 December 2026. One open case on the side table, centred on its bottom at block-relative (3660, 965, 90) cm with yaw 180°. The watch is on the visitor's left. The fitted pads, rim, hinges, ribbon and lock stay behind when the three pieces leave. The house places this once through PryorsValuables::Build, with the regular shelf interaction, item kinds 65, 117 and 120 and the existing inventory artwork. No new sale prices, rarity rolls or audio.

| Mesh suffix | Near | Mid | Far | Purpose |
|---|---:|---:|---:|---|
| Case | 580 | 316 | 188 | Support and single base collision box |
| Watch | 434 | 206 | 88 | Brown leather, dark dial and gold hour markers |
| Ring | 172 | 104 | 92 | Set into the centre seam |
| Necklace | 214 | 70 | 58 | Cut emerald with a narrow gold bezel |
| Total | 1400 | 696 | 426 | Four independent meshes with the same pivot |

The study is in the Development project at `/Game/Pryors/Environments/Interiors/LegendaryValuables`. It is separate from the released content. The existing Interiors cook rule covers this path. No package has been tested.

## Rebuild

From the project root in PowerShell, with Blender 4.5.15, NumPy, Pillow, SciPy and VibeTextureDesigner 0.1.0 (MIT). Set VTD_DIR to the local VTD root that contains tools/layer_composite.py. The project copy used for this study was in output/pharmacy-gaia-01/surfaces/vtd. The shared originals remain intact.

```powershell
$d = 'Assets/Environments/LegendaryValuables'
blender -b --factory-startup --python-exit-code 1 -P "$d/panels.py" -P .agents/skills/pryors-3d-assets/scripts/height.py -- "$d/dial" .036 .036 512
python -B "$d/finish.py"
blender -b --factory-startup --python-exit-code 1 -P "$d/build.py"
blender -b "$d/Valuables.blend" --python-exit-code 1 -P .agents/skills/pryors-decor/scripts/export_prop.py
```

The standard import_prop.py reads prop.json and the FBX manifests. Pass PRYORS_PROP as the absolute folder through the Unreal test queue. The sheet importer skips an existing material. Reimport changed textures explicitly on later revisions. Normals are OpenGL in source, with one green flip at Unreal import. The three 1024 maps use sRGB colour, tangent normal and linear AO/roughness/metal. The single VTD composition uses the whole fitted sheet, with relief from height, calibrated UV masks and explicit ORM packing in Python. All four meshes share the same material. Dielectric crystal and emerald are approximated with opaque, gloss-controlled facets to avoid translucent sorting over the velvet.

Concept by built-in GPT Image, archived with prompt.txt. The geometry is original to the project. SteelProps and the internal trophy shelf provide material and dimensional references. See CONTROL.md for provenance, feature locations and the initial imperfection map. No third-party meshes or textures were imported.

## Checks

All three GLBs pass verify.py, validate-materials.py, detail.py and Khronos with no errors or warnings. The first export lacked tangents on the large caps. The final mesh is triangulated before tangent generation. The second pass reduced the pink cast of the velvet and restored the full lid to the camera frame. The final pass aligned the wristband segments with the support at all levels. At range the chain links are represented by relief. The small crown and the stay drop out at the last level.

For the in-game check run `python -B Tools/RunTest.py -n 1 -- python -B Tests/testzone_valuables.py --watchmaker --development --capture output/legendary-house-01/Valuables/qa`. It places the player on either side of the wall, aims from the shoulder and exercises the ordinary use key twice. This is separate from the key and stair route. The evidence folder also holds the Blender comparisons in v1, v2 and v3.

On 27 December 2026 the Development standalone TestZone check passed. The wall blocked access from outside. Inside, E removed the three meshes and added one item of each kind to the backpack. Repeating E left those counts unchanged. The empty case remained on the table. The original game captures are in `output/legendary-house-01/Valuables/unreal`. Use the decoration importer's `-RenderOffscreen` launch when rebuilding the assets. The material requires a renderer during compilation.
