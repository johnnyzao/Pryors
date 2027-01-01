# Porto hillside links

The plan follows the eight designated public stair streets in Porto and Gaia.
The approved Caminho Novo layout sets the proportions for a long flight.
Where the grade runs across the street, shorter oblique stairs follow the rise
or a broken parapet marks the lower side while preserving the original walk.
Existing roads, facade thresholds, the Guindais wall approach, public routes,
plazas, terrace tables and shopfronts take priority.

The candidate plan contains nine staircases and five hillside guards. The nine
staircases have 163 risers in total. Individual contact tests in the editor
determine which complete groups fit. Keep installed totals separate from
the source counts.

## Bake and check

Run desktop Python with NumPy and Shapely 2.2 from the project root.

    python -B Assets/Maps/PortoGaia/HillLinks/plan_hills.py --check

Omit the flag to rewrite the compressed plan after editing the layout. The
offline check replays the street exclusions and the seven samples across each
tread. Both commands export one line per group to
`output/porto-hill-links/poses.txt` and the corresponding IDs to `ids.json`.
World positions in the plan are in metres, except for the review poses which
use centimetres.

## Editor

After street furniture, service scenes, shops and terraces, load
`install_hills.py` and call `place(world)`. It replaces only the batches tagged
`PortoHillLinks`. The caller owns the level save. Reopen the world and compare
`verify(world)` with the original report. The verification checks instance
counts and transforms, materials, contacts along the central walk and capsule
clearance overhead. Review the same camera positions before and after the
change, then test character movement and frame times in the combined build.

The masonry, granite coping, painted iron, planter soil, two shrubs and
lamp are existing project assets. Materials use the established world-scale
projections of the V3 granite and Dock 07 library. No textures are imported.
