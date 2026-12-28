# Jeweller displays for the purple key shop

The player requested an in-game TestZone review. [Concept](Concept.png) generated with the built-in GPT Image tool from the [production prompt](Prompt.txt), after checking the inventory V3 originals, the PRYORS item reference and the approved [counter](../../Interiors/JewelryCounter/final/concept.png). The player will decide on the finished set in Unreal. [Control sheet](CONTROL.md).

## Use

Three movable lots sit on separate permanent supports. In local building centimetres place each pair with the same transform, yaw 0, facing −Y. Remove only the item when the server confirms the relevant award. The trays cover the stock in two sealed glass counters until opened. The dressing belongs in fixed exterior and wall displays. The furniture supplies collision, with reach and the sweep handled by gameplay. None of these meshes blocks an interaction ray or requires a new inventory entry.

| Mesh after SM_PJ_ | Kind | Local XYZ in cm | Matching stand |
| --- | --- | --- | --- |
| Watch | 65 | −60, 369, 99 | WatchStand |
| Necklace | 120 | 0, 378, 99 | NecklaceStand |
| Diamonds | 125 | 60, 369, 99 | DiamondsStand |
| LeftTray | 65 and 117 | Building origin | In the counter at −175, 45, 4 |
| RightTray | 120 and 125 | Building origin | In the counter at 175, 45, 4 |
| Dressing | Fixed | Building origin | Front shelves at ±247, −419, 76 and side shelves at ±401, −95, 84 |

The Unreal folder is `/Game/Pryors/Environments/PurpleJeweller/Goods`. The two tray bases contact Z=65.5 cm, the height of the velvet in JewelryCounter. Each glass top begins at about Z=98 cm. The FBX files include the Unreal Y reflection. The Blender and GLB versions retain working coordinates. Each GLB contains the whole set at the intended shop positions for one level. The packed Blender source keeps every object individually editable at all three levels.

## Sources and cost

Geometry from the project's Blender build script. The menu shelf models use a single combined mesh with a different pose and backing. They cannot leave empty stands. The project already owns the four V3 icons and the approved walnut counter. No matching jewellery in the local SimReady index. No third-party game content or Tripo operation.

One material and one 1024 × 1024 atlas for all nine meshes. Reuse the [SteelProps](../../Shared/SteelProps/README.md) walnut and velvet swatches and the [Dock 07 steel](../../../Shared/Materials/Dock07/steel/) finish. All three are in-house procedural recipes, the last composed with VibeTextureDesigner 0.1.0. The palette and roughness change for gold, and the original swatches stay unmodified. Raised indices, watch hands and stitched strap come from a Blender relief pass. The watch face spans 4.36 cm and its inset uses a 256 pixel swatch. Gold carries a reduced metallic response for the indoor light. The gemstones are opaque faceted cuts with gloss and internal colour variation for legibility in SM5. They do not simulate refraction. Base colour is sRGB, normal is tangent-space OpenGL, ORM uses linear red occlusion, green roughness, blue metallic. The Unreal import flips the green channel of the normal exactly once.

## Reproduction

Run from the root using Blender 4.5 in the background. The detail script writes its test scene under output. All other source artefacts are here.

```powershell
$D='Assets/Environments/PurpleJeweller/Goods'
$O='output/PurpleJeweller/Goods'
New-Item -ItemType Directory -Force $O
blender -b --factory-startup --python-exit-code 1 -P "$D/Relief.py"
blender -b "$O/Detail.blend" --python-exit-code 1 -P .agents/skills/pryors-3d-assets/scripts/height.py -- "$O"
python -B "$D/Atlas.py"
blender -b --factory-startup --python-exit-code 1 -P "$D/Build.py"
blender -b "$D/Goods.blend" --python-exit-code 1 -P "$D/Inspect.py" -- Checked
python -B "$D/Verify.py"
python -B .agents/skills/pryors-decor/scripts/check_prop.py "$D"
python -B .agents/skills/pryors-3d-assets/scripts/verify.py "$D/SM_PJ_LOD0.glb"
python -B .agents/skills/pryors-3d-assets/scripts/validate-materials.py "$D/SM_PJ_LOD0.glb" "$D/SM_PJ_LOD1.glb" "$D/SM_PJ_LOD2.glb"
python -B .agents/skills/pryors-3d-assets/scripts/detail.py "$D/SM_PJ_LOD0.glb"
$R=(Get-Location).Path
python Tools/RunTest.py -n 1 -- E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe "$R/Pryors.uproject" "-ExecutePythonScript=$R/$D/Import.py" -RenderOffscreen "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384" -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -multiprocess "-abslog=$R/$O/UnrealOffscreen.log"
```

The importer verifies LOD count, triangle count and local bounds against [the export](fbx/geometry.json) on each mesh. These checks cover asset import. The coordinator validates actual placement, interaction, network behaviour and TestZone screenshots separately. Packaging and frame time are outside this check.
