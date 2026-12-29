# Porto D1 equipment shop

Rua das Flores, Ribeira. The shop opens on the positive local Y side. PortoGaia loads it through UPryorsPortoD1 at world centimetres (-15571.05, -47996.25, 4413.709), yaw 33.30470244 degrees. The source is River/layout.json building 492, without a gameplay site ID. The subsystem checks all models before replacing the matching body, two roof panels and thirty windows in memory. An already cleared frontage needs no removal. No level or terrain write is required. Leave the slot unoccupied by other buildings.

## Sources

Equipment.blend contains the fitted five-storey shell and the stocked ground floor. Placements.json records local Blender XY, bottom height in metres and yaw. Equipment comes from Assets/Equipment/Revision-03/models. The six types of furniture use the existing Interiors packages and floor pivots. The sign uses the existing EQUIPMENT key through PryorsText::Sign. Stock is static scenery, without a new trade or loot table.

Run Blender 4.5 in the project root with -b Assets/Environments/PortoD1/Equipment.blend --python-exit-code 1 -P Tools/porto_d1_export.py to rebuild Geometry.json.gz. The stream mirrors Y and records Unreal centimetres, normals and UVs. Run python -B Tools/porto_d1_layout.py after changing the placement list. Import with Tools/import_porto_d1.py through the shared RunTest queue in Unreal Development. This only writes /Game/Pryors/Environments/Interiors/PortoD1, covered by the existing Interiors cook rule. Hall collision uses the original triangles, including the fitted ramp and its transverse slope. The stock uses thirteen instanced models with three levels and no collision. The thirty-six furnishings have blocking bounds. The Blender study uses Dock07 materials. The game uses existing Pharmacy surfaces and equipment palette materials. Check them in the native build.

## Site and verification

The 12 by 11 m plot has no rear opening. Front Z spans 43.89577 to 43.92211 m, rear 44.10451 to 44.11209 m. The floor is 25 mm above the highest sampled point. The 3.60 m wide threshold follows four terrain intersections. Its 2.50 m transition is wholly inside the lot. The free width between the front islands is 4.72 m, with 2.20 m on each side.

The host and client create the same static PortoD1Hall actor with a stable network path. The 36 static furniture blockers also have deterministic component names. Keep collision components independent of the order in which visual stock is created.

Run python -B Tests/porto_d1.py for source and paired clearance checks. After the joint Development build run python -B Tools/RunTest.py -n 2 -- python -B Tests/porto_d1_network.py. The listen server stages two players on five lanes in both directions at 250 and 600 cm/s. The autonomous client observes its own replicated movement, ground contacts, ramp, pavement, shoulder and aim checks. Require 20 legs on each peer, stable matching floor paths, no ignored corrections, no clipped views and unchanged inputs. Each run stores the two logs and input hashes in output/porto-d1-prep. Confirm materials, approach, sign, lighting and display contacts in a rendered PortoGaia session before recording visual acceptance. The isolated concept images do not certify the game.


