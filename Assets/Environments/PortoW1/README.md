# W1 • PortoGaia, River 210

The runtime entry point is UPryorsPortoW1::OnWorldBeginPlay. It installs the shop locally on PortoGaia only, including collision on a dedicated server. It changes no saved level. The source layout identifies a scenery block at 474.219, -461.067 m. The floor is 41.852 m, yaw -5.16083507°. The expected original is one block, two roof panels and 48 window pieces. No shared reservation or ground cut is needed. A fully cleared parcel is accepted. A partial set is rejected.

## Geometry

geometry.json.gz is the runtime import source. It contains centimetre positions, clockwise triangle streams, UVs, per-part transforms and simple collision. The fitted Blender master is output/porto-W1-build/StockV2/W1_Graded.blend beside graded.json. Use Tools/porto_w1_extract.py in Blender background mode on that file only for a geometry revision. It rebuilds the compressed streams and PryorsPortoW1Stock.inl. Preserve originals. Use the existing development queue for Tools/import_porto_w1.py in Unreal. The only output packages belong under /Game/Pryors/Environments/Interiors/PortoW1, already included by the Interiors cook rule.

The 21 × 20 m structure has a 4 m ground-floor ceiling and three scenery floors. The treatment reuses Pharmacy, CornerMarket, Interiors and the four local weapon material families. The fitted display meshes are from the project KA47, GR12, MX7 and R38 exports. The ammunition cases use a reduced copy of the approved EvidenceBox. No new item type or sale rules. Nothing on these displays is a replicated pickup. Repeated display pieces share 11 meshes. They have no navigation or collision. The 99 structure boxes include the fixtures. The 55 cm entrance strip uses separate triangle collision to meet the street. The former presentation pavement is absent.

## Checks

Run python -B Tests/porto_w1.py and python -B Tests/languages.py. Tests/porto_w1_editor.py opens the level transiently, matches source shapes, places the building and sill and records the terrain, 36 opposing sweeps and the landing in output/porto-W1-build/Integration/transient.json. The importer calls this check. Do not save the editor world. This check is separate from the C++ runtime.

After the combined Development build and successful asset import use `python -B Tools/RunTest.py -n 2 -- Tests/porto_w1_network.py`. It starts a hidden listen server and guest, checks both installations and drives the server pawns along nine two-way paths at 250 and 600 cm/s. Each leg starts with assisted placement. The guest observes its autonomous pawn without setting its position. Both sides sample PryorsPerspective::Place for each shoulder and aim state.

The local hall and sill are stationary movement bases with stable paths on both peers. Require matching paths, zero ignored corrections, no unresolved bases or unsupported static mesh references, all 36 guest traversals, walkable support and clear views. The server result alone is insufficient. Preserve the run directory with result.json and both logs. NullRHI does not verify rendered appearance, manual controls or transactions.
