# Open wall of the plots

Low wall with bars, pillars and coping. Model approved by the player on 25 December 2026. Imported the same day as `Environments/Neighbourhood/SM_PlotWall_*`, placed by `OpenWall` in [PryorsNeighbourhood.cpp](../../../../Source/Pryors/Visuals/PryorsNeighbourhood.cpp).

- One bay is 5.32 m. Every run takes a whole number of bays, so its length changes at most 5 %.
- Two materials with the same sheet: `M_PlotWallProps` for bars and posts, `M_PlotWallRender` for base, pillars and corners. Their names choose the sound of a bullet.
- Bullets and sight pass between the bars. People, the camera and thrown objects do not: `Openwork`, and the channel `PryorsThrown`.
- The same render in every phase of the house. The player closed this on 25 December 2026: no tint by phase.
- Rebuild in `final/`, with its [checks](final/QUALITY.md). Frame time not measured in Unreal.
