# Market displays and loose groceries

The larger TestZone shop uses four empty modules and fifteen separate grocery meshes. A product occupying a slot is a gameplay object. Both the FBX fixture and its fallback geometry must stay empty. The smaller [assembled shop](../Stock/README.md) is preserved.

## Coordinates and use

Read [manifest.json](manifest.json) for the actual files. Each key in pieces is a standalone FBX and an exact mesh name. All positions are in Unreal centimetres with the local origin on the floor, +X towards the customer and Y across the display. For the products, the same origin is the centre of the base. Labels face +X. Keep the product's rotation aligned to the fixture and transform its local slot by the fixture transform. Do not offset the mesh again in Z.

| Fixture | Depth × width × height (cm) | Deck heights (cm) | Local rows X (cm) | Slots |
| --- | --- | --- | --- | ---: |
| SM_MarketBay | 55 × 200 × 170 | 14, 54, 94, 134 | 14, −9 | 64 |
| SM_MarketCooler | 80 × 200 × 210 | 33, 73, 113, 153 | 23, −5 | 64 |
| SM_MarketFruit | 80 × 200 × 80 | 69 | 22, 0, −22 | 27 |
| SM_MarketWindow | 45 × 200 × 100 | 60, 100 | 11, −10 | 32 |

The slot list runs bottom to top, front to back and then along increasing Y. Dry goods, refrigerated stock and window displays use eight equally spaced lanes from −84 cm to +84 cm at 24 cm pitch. Produce lanes are centred on the three bins at −66, 0 and +66, with 20 cm between adjacent fruit in a bin. Use one supplied collision box for the fixture only. Each entry is [centre X,Y,Z, full size X,Y,Z]. No product comes with permanent collision. The game controls targeting, availability, removal and replication.

## Construction and export

The [original control](CONTROL.md) follows the approved shop image, powder coat, display wood and packaging work. No additional textures are generated. Bind the exact CornerStock material from the original shop. The source paths point to [the existing family sheet](../Stock/regions.json). Keep the source OpenGL normal separate from its once-converted Unreal version.

The 57 FBX files each contain one mesh. For each of the 19 assets the plain filename holds its near level and the _LOD1 and _LOD2 suffixes identify reduced levels. All three have matching dimensions and origins. Three combined GLBs contain the corresponding meshes at each detail level, arranged as an inspection sheet in the packed scene. Their offsets in that scene are for inspection only. They are never whole-room meshes. The source scripts use the established conversion of Unreal (X,Y,Z) cm to Blender (X,−Y,Z) metres. All components are static. The cooler uses the room light and adds no transparent pane. No additional audio, brand or interface is included.

~~~powershell
blender -b --factory-startup --threads 2 --python-exit-code 1 -P build.py
python -B check.py
~~~

The layout check uses a conservative envelope containing the largest depth, width and height in the entire set. It checks clearance against fixture triangles and adjacent slots, level support, footprint centres, mesh normals, non-zero area, UV coverage, tangents and shared material. It cannot certify the gameplay trace, inventory capacity or the behaviour of the server. These are native tests owned by the integrating session.
