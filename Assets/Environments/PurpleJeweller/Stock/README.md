# Individually removable jeweller stock

These five meshes extend the [original shop goods](../Goods/HANDOFF.md). They use the existing inventory kinds. The item and its support share an origin at the base, front facing −Y and up +Z. Apply the same transform to both meshes. Remove the item only after a successful transfer. A glass case, a bench or a shelf owns the collision. No item or support in this set blocks the interaction ray.

Use `/Game/Pryors/Environments/PurpleJeweller/` before the names below. The bar sits directly on its shelf. The coordinates are local centimetres at scale one. Aim positions are examples on the visible object.

| Mesh | Kind | Permanent support | Aim point |
| --- | --- | --- | --- |
| Stock/SM_PJ_Ring | 117 | Stock/SM_PJ_RingStand | (0, 0, 5) |
| Stock/SM_PJ_SteelWatch | 65 | Goods/SM_PJ_WatchStand | (0, −5, 12) |
| Stock/SM_PJ_PearlNecklace | 120 | Goods/SM_PJ_NecklaceStand | (0, −8, 11) |
| Stock/SM_PJ_GoldBar | 130 | None | (0, 0, 2.25) |
| Goods/SM_PJ_Watch | 65 | Goods/SM_PJ_WatchStand | (0, −5, 12) |
| Goods/SM_PJ_Necklace | 120 | Goods/SM_PJ_NecklaceStand | (0, −8, 11) |
| Goods/SM_PJ_Diamonds | 125 | Goods/SM_PJ_DiamondsStand | (0, 0, 6) |

Use the original `/Game/Pryors/Equipment/Cash/SM_CashStack` or `SM_CashBrick` for notes. Ignore the collision on the stack when placing it inside a fixture. The original LeftTray, RightTray and Dressing assemblies include fixed merchandise. Do not mix them with the independent stock.

## Sources and review

The player kept the shop's visual direction and asked to take each exposed valuable. The [original study](../Goods/Concept.png), [control sheet](../Goods/CONTROL.md) and [V3 gold bar](../../../Interface/Inventory/V3/Originals/Gold%20bar.png) remain the references. The jewellery uses the same 1024 px atlas and `Goods/M_JewellerGoods`. There is no new material or texture, branding, painted text, emission, inventory entry or paid operation.

| Component | Surface and assembly check | Comparison |
| --- | --- | --- |
| Watch | Preserve the blue dial, hands, crown and cream roll. The new bracelet has paired steel shoulders with individually beveled links around a gilt centre. Keep the centre line visible at a distance. | Watch, Player, Rear |
| Pendant | Follow the original chain around its velvet collar. A tapered gold cap supports the ivory drop. Keep the rounded lower silhouette clear of the walnut foot. The pearl is opaque. | Pendant, Player, Rear |
| Ring | Split the original ring from its walnut box. Keep the four claws, gilt edge, dark gap between velvet pads and pale lid lining. | Ring, Empty |
| Ingot | Reuse the brushed gold region, with a lightly rounded lower edge, bevels and sloping sides. No stamp, serial or logo. | Bar, Front |

The Blender file and GLBs place pieces side by side for inspection. Each FBX carries a single piece at the local pivot. [Bounds and triangle counts](fbx/geometry.json) cover every level. The shared Blender helper reflects Y before FBX export. The importer checks all three levels, triangle counts, bounds, material and instancing support in Unreal. The original assets stay untouched.

## Reproduction

Run in the project root with Blender 4.5. The checks use the same camera and light as the original Goods set. Compare the close views and all three Player images under `output/PurpleJewellerXL/Stock/Checked` with `output/PurpleJeweller/Goods/Checked`. Readback and engine reports are written under `output/PurpleJewellerXL/Stock`. Player interaction and the enlarged gallery have separate in-game tests.

```powershell
$D='Assets/Environments/PurpleJeweller/Stock'
$O='output/PurpleJewellerXL/Stock'
$T='.agents/skills/pryors-3d-assets/scripts'
blender -b --factory-startup --python-exit-code 1 -P "$D/Build.py"
blender -b "$D/Stock.blend" --python-exit-code 1 -P "$D/Inspect.py" -- Checked
blender -b --factory-startup --python-exit-code 1 -P "$D/Verify.py"
python -B .agents/skills/pryors-decor/scripts/check_prop.py $D
python -B "$T/verify.py" "$D/SM_PJStock_LOD0.glb"
python -B "$T/validate-materials.py" "$D/SM_PJStock_LOD0.glb" "$D/SM_PJStock_LOD1.glb" "$D/SM_PJStock_LOD2.glb"
python -B "$T/detail.py" "$D/SM_PJStock_LOD0.glb"
$R=(Get-Location).Path
python -B Tools/RunTest.py -n 1 -- E:/EpicGames/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe "$R/Pryors.uproject" "-ExecutePythonScript=$R/$D/Import.py" -RenderOffscreen "-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384" -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics -multiprocess "-abslog=$R/$O/UnrealOffscreen.log"
```
