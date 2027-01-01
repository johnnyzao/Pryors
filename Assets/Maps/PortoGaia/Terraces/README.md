# Porto cafe terraces

The city coordinator owns the map. On the loaded level, after the shops, call
`install_terraces.place(world)`. Repeat to check replacement of the
`PortoTerraces` batches. Save centrally, reopen and compare the returned
dictionary with `install_terraces.verify(world)`. The installer skips an
entire group if its path, furniture or ground probes encounter an obstacle.
It never opens or saves a level. The plan describes candidates only.

The [approved round tables and chairs](../../../Environments/Lobby/Matine/README.md)
use the original contact boxes. The [timber table](../../../Environments/Interiors/Table/README.md)
has a 135 by 80 cm top at 76 cm. It carries the two approved
[supper settings](../../../Environments/Homes/Kitchen/Supper/README.md)
meshes at the existing 90% fit. Only the table settings and tumblers are used.
The [water and wine bottles](../../../Environments/CornerMarket/Displays/README.md)
keep their original scale. These project meshes and materials are unchanged.
Small tableware has no collision, pickup or shadow and culls at 43 m.
Tables and seats block, cast shadows and cull at 150 m. There are at most
eight HISM batches per bank. No new material, light, interaction or text.

Use the [approved square views](../Squares/README.md), the Café Vilar direction
and [street study 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg)
as controls. Keep the Batalha centre and kiosk clear. Leave the São Domingos
diagonal, Gaia planting, Ribeira festival and both bridge approaches open.
The two steep waterfront squares retain their full slopes. Quay terraces
stand on the flatter landward pavements instead.

## Refit and check

Desktop Python needs NumPy and Shapely 2.2. Run from this directory.

    python -B plan_terraces.py
    python -B plan_terraces.py --check
    python -B check.py

The planner reads the saved [street reservations](../StreetLinks/README.md),
arrival points, doorway approaches, terrain triangles, square furniture,
sales areas and districts. It rejects height differences above 22 mm across
the feet of a piece. The installer uses only the compressed plan and the
standard library in addition to Unreal. All stored coordinates use centimetres
in the engine frame, with south along positive Y.

With the paired shop survey in `output/porto-shops/sites.json`, run
`python -B check.py --shops` to check shop polygons and clear paths as well.
The offline run writes table reservations to `output/porto-terraces/footprints.json`.
After placement use `poses.txt` and `names.json` there for the accepted sites.
Run the combined Development foot review at 94 degrees, check daylight
materials, chair contacts, both shoulders and the Vilar and tavern thresholds.
Measure draw calls, CPU/GPU time and memory in matched views, and repeat
traversal on both banks with two clients. Geometry checks alone cannot
confirm runtime appearance, performance or player approval.
