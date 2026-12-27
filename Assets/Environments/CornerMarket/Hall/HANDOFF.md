# Market Hall handoff

The player asked for ten times the first store's area and more room to move around exposed stock. This source revises the architectural envelope only. [The original 12 × 9 m shop](../Architecture/README.md) remains available. The [generated concept](../Concept.png), the original in-game façade and the [approved home](../../../../Docs/Identity/Reference/home.jpg) set the reference for the same materials, wear and scale. The full retail scene, lighting, inventory and interactions belong to the TestZone integration.

## Interfaces

Dimensions are centimetres in local Unreal axes, +Y towards the street, X increasing to the right as seen from outside. The pivot stays in the middle of the building at street grade.

| Part | Geometry |
|---|---|
| Outer walls | X ±1800, Y ±1500, 20 cm shell. 1080 m² gross, ten times 108 m². |
| Interior | X ±1780, Y ±1480. Gross internal floor 1053.76 m² before trims, furniture and goods. No playable interior pillars or partitions. |
| Floor | Top +4 throughout including the level pavement. Trim projects at most 2 cm at skirting height. |
| Ceiling | Underside +420, services and shallow longitudinal rails above +374. Distribution board starts above +303 against the right wall. |
| Entry | X ±220 entirely free and +4 to +316 clear at the wall. 440 × 312 opening. Two telescoping leaves parked against either display wall. Avoid fixtures within X ±340 and Y 1457..1500. |
| Windows | On each side at abs(X) 268..716, 776..1224, 1284..1732. Sill +63, top +329, glass at Y 1491. Keep stock behind the glass or entirely outside. |
| Pavement | X ±1800, Y 1500..1660. The awnings extend to Y 1633 with at least +299 under the hem. Downspouts at X ±1772. |
| Lettering | Put the translated name just in front of the centre panel at X 0, Y 1517.5, Z 430. Usable span 1040 × 72. No rendered text in the mesh. |
| Lights | 25 paired fixtures. The 5 × 5 grid in lights_cm records the underside of the diffusers at +406. The light sources belong below them. |
| Upper floor | Three separate 12 m tiled façades, each with a balcony, ornamental ironwork, four full size shutters and fixed planters. Closed, matching the first model. |

## Source and import

From the repository root, use `blender --background --factory-startup --threads 4 --python-exit-code 1 --python Assets/Environments/CornerMarket/Hall/build.py`. This uses the shared metric projection and Blender export functions from the original architecture. Market.blend is the packed editable result. SM_MarketHall.glb is self-contained for inspection. Use the single combined SM_MarketHall.fbx for Unreal, with scene conversion on and no front-X override. The authored coordinates are metres in Blender (X,−Y,Z). The 16 slots and three-map recipes are the same as the small shop. They use relative paths back to the existing maps. [Source provenance](../Architecture/README.md) and [input hashes](../Architecture/sources.json) apply unchanged. No new texture or paid generation.

The mesh has 60,836 triangles and 23 UCX volumes (22 boxes and one sloped roof prism) and manifest.json includes its vertices. The boxes array is the upright subset in centre and size format. Do not duplicate those volumes on import. The triangular roof prism is in the convex array only. Glazing is fixed. The game places the stock, movable objects, retail interactions and labels. The optional upper dressing remains out of reach.

## Inspection

Internal controls go under output/corner-market-10/hall. They test map identity, UV density, 25 light points, the wall and entry volumes, centre paths, ceiling clearance, and the round trip of both mesh formats. Blender images isolate the geometry from the stock and are not gameplay captures. The game review must still confirm occupancy, both camera shoulders, native light and materials, loot access and frame cost with the fully stocked hall.

The same reasons for the flat-surface flags on the ornamental metal, plaster, granite, glazed floor and dyed canvas apply as in [the first source audit](../Architecture/README.md). Their approved material maps keep the original physical scale. Clear glass and small emissive tubes intentionally use constants.
