# Outside of the four homes

Quinta style, images and final models approved by the player on 25 December 2026. Do not change the look unasked.

- `fbx/`: walls, roof and trim of each home and two door leaves, three levels each. `tex/`: five texture sets. `plan/`: triangle counts and place of every door.
- `import_exterior.py`: into `/Game/Pryors/Environments/Homes/Exterior`. Run it through the test queue with `-ExecutePythonScript`.
- `homes.py`, `build.py`, `textures.py`, `doors.py`, `check.py`: sources, kept as made in the study.

The meshes sit on the origin of the plot, in the axes of `FHome`. `Shell` in `PryorsNeighbourhood.cpp` draws them and gives each home its colour. The boxes of the plan stay below, unseen, as the only collision, so movement, sight and shots did not change. `InnerCoat` draws what the rooms see of the outer walls. Without these files the street goes back to the plain boxes.

Vertex colour multiplies the base colour. On the trim, blue of the ORM is the paint mask, never metal. A mirrored leaf keeps its hinge on the side of smaller X or Y.
