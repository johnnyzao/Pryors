# Porto F1 · Rua da Reboleira

Parcel 1 measures 809.9824 m² in plan. This is the lot area, including walls. The retail floor is at 23.439922 m above the city datum. The 5.38 m relief is taken up around the perimeter by a retained cut and a fitted base. The 3.60 m opening faces the existing pavement. Do not flatten the street or move the adjoining lots.

The approved pharmacy supplies the shell streams, finishes, fixtures and stock. The F1 importer adapts the shell and installs the collision boxes in centimetres. The placement file holds the Unreal origin, yaw and fixture transforms. The Porto subsystem uses the tagged actor to populate the shop during play.

The ground patch refers to 128 original layer-zero faces. Compose it with the other enabled patches after coastal shaping and before material batching. Preserve road and pavement triangles. Reserve parcel 1 only with the replacement mesh available. Remove the old body, two roof parts and 32 windows together.

Run Tests/porto_f1.py for both terrain paths. Use the project test queue for Tools/porto_installations.py with -PortoCheckOnly to inspect the saved level, then run Tests/porto_f1_network.py with two reserved processes to check movement and camera clearance. An import alone does not establish that the map was saved.
