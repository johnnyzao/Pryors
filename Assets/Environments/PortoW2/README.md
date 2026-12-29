# Porto W2 | Rua de General Torres

The exterior, central ramp, two stock rooms, office, counters and display stock belong to building 509 in Gaia. The single public entrance is on the long north facade. Only the ground floor is playable. The upstairs mass preserves the four-storey frontage.

## Placement

UPryorsPortoW2 runs only on PortoGaia. It matches the original body, both roof slabs and 88 panes by transform on every machine. Keep index 509 in the river scenery, out of the reserved list. The runtime replacement requires all 91 originals. The shop is not a second map save. It does not own the river ground or a layer-zero cut. Do not execute the obsolete isolated placement hook in output.

The shell pivot is the front centre at (-23000.65, 44001.1, 4450) cm, yaw +0.556184394 degrees. Local Unreal +X goes east, +Y goes inside. The Blender obstacle survey is in metres with X mirrored. The footprint is 41 by 27 m. The existing surface ranges from 42.992 to 43.909 m across the front and 43.956 to 44.460 m at the back. The internal slab is 44.50 m. Side and rear skirts close the perimeter. The entrance spans 6 m. Its lower edge samples the grade at 12.5 cm intervals and starts 8 mm below the terrain inside the footprint. The two sides of the entry rise at different rates for 6 m and finish flush with the shop floor. The front canopy projects over the pavement above head height. There is no rear street opening.

## Rebuild and validation

The graded FBX is the source shell. With Blender 4.5 in factory background mode run export.py to produce geometry.json.gz. It mirrors X once and converts metres to centimetres, and records the existing UVs per corner. Tools/import_porto_w2.py runs through Tools/RunTest.py in an Unreal Development Python commandlet. It writes only /Game/Pryors/Environments/Interiors/PortoW2/SM_W2_Shell under the existing Interiors cook path. Eight local surface slots reuse Electronics and Pharmacy. The triangles supply walking collision, including the varying grade. No generated full-building convex hull. Repeated pieces use existing shop, furniture and equipment packages. The sign uses the existing localized GUN SHOP key.

Run python -B Tests/porto_w2.py for the saved map positions, terrain, ramp and centred path widths. The bounds in obstacles.json describe the approved furniture footprint. After the shared Development build run python -B Tools/RunTest.py -n 2 -- Tests/porto_w2_network.py to check installation on host and client, opposite travel on the ramp and through all three inner openings, walking and running and camera collision for both shoulders. Keep gameplay validation separate from the shell import. The fixtures and weapons are static displays. This integration does not define a new shop economy, purchase trigger or loot table.
