# Ponte da Arrábida

Original scenery for Porto 19. Rebuild from the project root with
`blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Arrabida/build.py`.
Blender 4.5.15 LTS. The packed scene holds the full mesh and hidden convex collision objects.
The source recipe creates the two lower levels independently.

## Placement

Use the water datum as pivot at (-480, 0, 0) m. The bridge runs along local Y, with the
road surface at 45 m and landings at ±171.42 m. The road and footways span 20 m.
The four external lift housings bring the maximum width to 23.95 m. Springings at
±150 m sit on submerged bases ending at ±156 m. Approaches belong to the street pass.
Use the longer horizontal axis of the imported bounds to check orientation.

The centre divider is 44 cm wide. Lane centres are at ±2 and ±5.5 m.
The two footways start at |X| = 7.5 m and rise 15 cm above the road.
The 162 convex parts in the first FBX include continuous road, footway and rail
collision, segmented ribs, piers and tower bases. Thin cross bracing, lamps above
the bases, fascia and paint are visual detail. The towers have no interactive lifts.

## Construction and surfaces

The [photographic gallery](https://commons.wikimedia.org/wiki/Ponte_da_Arr%C3%A1bida)
informed the double concrete arch, crossed bracing, vertical supports and paired
lift towers. Proportions and traffic layout follow the reserved game footprint.
The tower ornament is simplified to geometric relief. No photographs are embedded.
Local bridge candidates were materials and images, with no matching concrete span.

| FBX | Triangles | Convex parts |
|---|---:|---:|
| SM_Arrabida | 21,920 | 162 |
| SM_Arrabida_LOD1 | 8,744 | 0 |
| SM_Arrabida_LOD2 | 5,264 | 0 |

All levels share six slots and metric repeating UVs. Reuse the existing 1K maps.
The packed scene uses OpenGL normals and linear ARM/ORM data. The game uses the
existing Unreal materials with their own mapping and normal conventions.

| Slot | Source | Tile width in Blender |
|---|---|---:|
| Concrete | [Poly Haven brushed concrete](https://polyhaven.com/a/brushed_concrete), CC0, local KnollPolyHaven study | 3 m |
| Road | Dock07/road, Poly Haven asphalt_02, CC0 | 3 m |
| White | Dock07/white, project VTD | 1 m |
| Iron | Dock07/lamp, project VTD | 1 m |
| Walk | Dock07/sidewalk, Poly Haven cobblestone_floor_04, CC0 | 2 m |
| Granite | Dock07/stone, project VTD | 0.8 m |

The [shared library](../../../Shared/Materials/README.md) records the VTD 0.1.0 recipes.
No new texture sets. Keep the aggregate in the material and expansion joints,
drain openings, rail feet, cross beams and tower recesses in the close model.
Distance levels reduce posts and rib subdivisions, then remove grilles and trim.

## Checks

The three reimported FBXs retained their six slots, finite UVs and identical
2395 × 34284 × 5587.5 cm bounds. The source reopened with 18 packed maps.
Use the separate Unreal installation and test pass to check collision, draw cost,
crossing, close and distant views. These source checks do not certify live placement.

## Unreal handoff

Run Tools/porto_19_arrabida.py with the queued Development editor and
`-ExecutePythonScript` so StaticMeshEditorSubsystem is available. The standalone
entry point builds a trial level only. Call import_bridge() explicitly to refresh
an existing mesh after a source revision. The installed package is
`/Game/Pryors/Environments/Arrabida/SM_Arrabida`.

The central installer calls place() after river geometry and verify(world)
after reopening the level. Both default to temporary end stops tagged Porto19EndStop.
Only after both approaches are continuous and safe should the coordinator pass
protected=False to both calls. No exit triggers, terrain, roads or lots are changed.

The first isolated Development reload retained 21,920 / 8,744 / 5,264 triangles,
162 convex hulls and one bridge after two placements. Before end stops, 690 deck
samples, four vehicle box sweeps, both pedestrian routes, side rails, quay crossings
and channel clearance passed. These checks do not simulate driving onto the bridge.

The second isolated reload passed with 20 removable SM_Barrier modules at
Y ±170.80 m. The existing 2 m modules use a 1.4 vertical scale. All 36 capsule
and eight vehicle sweeps against the ends were blocked. Clear travel was checked
between Y ±168 m. Evidence: output/porto19-native/safe.log. The shared map save
and street connections belong to the central Porto session.

Initial 1920 × 1080 offscreen scene timings in ms, prior to end stops, with other
sessions active. These are whole frames, not the incremental cost of this asset.

| View | Frames | Median | P95 | GPU median | Draws median |
|---|---:|---:|---:|---:|---:|
| Full | 1446 | 5.75 | 8.84 | 5.25 | 296 |
| Near | 988 | 8.43 | 10.59 | 7.68 | 741 |
| Far | 1146 | 6.99 | 13.06 | 6.31 | 424 |
| Under | 993 | 7.80 | 15.50 | 7.03 | 492 |
