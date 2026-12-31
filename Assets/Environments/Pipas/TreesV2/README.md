# Pipas vegetation V2

Selected across worlds for matching species. The original Street sets and the Pipas Trees V1 folder remain separate. The five trees and two shrubs use the existing Street LandPlants and LotPlants atlases. The birch keeps its local material. Bark coordinates stay clear of both tint masks after the importer flips V. The Blender builds share wood.py with V1 and Street. Roots flare from the base rings and the forks share edges with the stem. Bark follows the length of the wood. Each shared vertex carries a single UV through the roots and fork. The grain starts at different heights around the trunk so that neighbouring panels do not repeat the same marks in rows. Distant crowns retain a simplified closed stem. Run Tests/tree_trunks.py in background Blender to check all tree levels. See report.json for bounds and triangle counts, import_trees.py for slots, screen sizes and trunk boxes. Neither shrub blocks movement.

Rebuild from the project root using Blender 4.5 in background mode with build.py. Use Tools/RunTest.py to run UnrealEditor-Cmd with -AllowCommandletRendering and -ExecutePythonScript pointing at import_trees.py. Check PIPAS_TREES_IMPORT PASS and the seven per-mesh records.

## Development comparison

Open the Menu map with game=/Script/Pryors.PryorsLobbyMode and -PipasTreeReview. F6 selects the original, F7 selects V1 and F8 selects V2. Only this review mode loads all three sets. The normal Pipas uses V2. -PipasOriginalTrees and -PipasV1Trees select standalone controls in Editor Development.

For a queued comparison add -PipasTreeBench -PipasTreesShots=<absolute output directory> -ExecCmds="t.MaxFPS 0,Pryors.TestPipasTrees" -NoVSync -NoPipasFilm. The benchmark rotates the first version by view and reverses the order on the second pass. At each position it waits 180 frames including the screenshot and measures 360. The 10,800 frames.csv rows contain version, pass, view, elapsed ms, game ms, render ms, GPU ms, draw calls and primitives. Compare equal positions on the same adapter. Hidden controls still occupy memory, so the review is unsuitable for estimating standalone memory use.
