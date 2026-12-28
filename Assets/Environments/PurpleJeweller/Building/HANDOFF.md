# Purple-key jewellery shop

TestZone study for player approval. Source geometry in centimetres, Blender scene in metres. No changes to the street, collisions of the neighbouring plots, other jewellers or the city maps. No text is baked into the model. The client supplies the translated lettering on the fascia and the native lamps. The gameplay and goods owners supply two JewelleryCounter units, the safe and the display contents.

## Placement

Use these meshes from `/Game/Pryors/Environments/PurpleJeweller/Building`. Unit scale and yaw zero, storefront normal along −Y.

| Mesh | Local position, cm | Collision |
|---|---|---|
| SM_PurpleJeweller | (0, 0, 0) | 19 simple boxes from boxes.json. They include the floor, shop envelope, workbench, display bases, counter, balconies and a stepped approximation of the roof. |
| SM_PurpleJeweller_Door | (0, −460, 4) | One 136 × 6 × 240 box at Z 120 in the mesh. Slide +140 along X. Disable the collision when open. |

The door track allows 13.4 cm of depth for the panel and pulls. The approach is 136 cm wide and 240 cm high. Interior surface Z 4, ceiling Z 320. The transom and both shop windows stay sealed. Lettering centre (0, −479, 298). Main lamp locations (±175, 45, 270), (0, −237, 270) and (0, 322, 256). Display lamps (±247, −419, 209).

| Surface | Local centre XY, cm | Top Z | Useful area |
|---|---|---|---|
| Street displays | (±247, −419) | 76 | 290 × 56 |
| Built-in side cases | (±401, −95) | 84 | 36 × 400, headroom 57 |
| Tool bench | (0, 375) | 99 | 196 × 61 |
| Till cabinet | (−300, 395) | 100 | Register, ledger and payment terminal |

## Sources

The concept is the original GPT Image study. The template for the close details was the approved 150 × 62 × 95 cm jewellery counter. The illustrated cabinets, cast iron, pendants, till and task light were modelled for this shop. References, surface gaps and inferred faces are recorded in [the control sheet](CONTROL.md). Side service equipment and rear upper-storey windows continue the facade materials. The upper floor has no gameplay route. A rear safe is reserved at (330, 380) and remains the responsibility of the gameplay owner. No sound is supplied by the mesh.

| Material | Origin and use |
|---|---|
| SteelProps | Project atlas shared with the approved JewelleryCounter. Walnut, brass, painted steel, hardware and small fittings. Existing M_SteelProps. |
| Granite | [Dock07 stone](../../../Shared/Materials/Dock07/stone), procedural, 0.8 m. Original GL normal. |
| Plaster | [Town Plaster](../../Shared/Town), 3 m, ivory tint, original project set. |
| Clay | Town RoofTile, 2 m down the slope. Existing DirectX normal used as-is by Unreal. |
| Faience | Project-specific floral transfer on eight 15 cm chamfered tiles per repeat. Separate pigment, joint and patina masks. |
| Limestone | Project-specific buff and graphite stone, six 34 cm modules per repeat. Edge wear follows low spots. |
| ShopGlass | Existing two-sided translucent M_ShopGlass on one surface per pane to avoid doubled opacity. |
| MilkGlass | Small opaline light diffusers, constant warm emission. |

All maps are 1024², sRGB BaseColor and linear ORM (occlusion, roughness and metallic). The local surfaces use OpenGL normals and the importer flips green once. Town normal maps arrive in DirectX, converted only when building Blender sources. All eight material slots stay at every level. The door uses just SteelProps and ShopGlass. No new library entry until the study is approved.

## Reproduction

Run from the root with Blender 4.5, Python, OpenCV, NumPy, Pillow and [VibeTextureDesigner 0.1.0](https://github.com/ViniCortez/VibeTextureDesigner/tree/cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28) (MIT). `VTD_HOME` points to that checkout. The script generates a flat position map for each continuous tile. The textures are already archived. The generated FBXs can be imported without running Blender again.

```powershell
$f = "Assets/Environments/PurpleJeweller/Building"
$w = "output/PurpleJeweller/Building"
$s = ".agents/skills/pryors-3d-assets/scripts"
blender -b --factory-startup --python-exit-code 1 -P "$f/panels.py"
blender -b "$w/panels.blend" --python-exit-code 1 -P "$s/height.py" -- "$w/heights"
python -B "$f/textures.py"
blender -b --factory-startup --python-exit-code 1 -P "$f/build.py"
python -B "$s/verify.py" "$f/SM_PurpleJeweller_LOD0.glb"
python -B "$s/validate-materials.py" "$f/SM_PurpleJeweller_LOD0.glb"
python -B "$s/detail.py" "$f/SM_PurpleJeweller_LOD0.glb"
python -B Tools/RunTest.py -n 1 -- $engine "$PWD/Pryors.uproject" "-ExecutePythonScript=$PWD/$f/import_unreal.py" -RenderOffscreen -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics "-abslog=$PWD/$w/BuildingImport.log"
```

Set `$engine` to UnrealEditor-Cmd.exe. The final log line for a successful import is `PJ_BUILDING_IMPORT PASS`. The process checks bounds, material correspondence, triangles, LODs and box counts without rendering. Native play, visibility on both shoulders, live lights, collisions and draw cost require the lead's integrated run.
