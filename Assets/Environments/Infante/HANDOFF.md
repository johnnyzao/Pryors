# Ponte do Infante · Porto 20

Original scenery for the X 400 m corridor. Reference photographs only, no pixels or third-party geometry in the model. The [2021 profile](https://commons.wikimedia.org/wiki/File:Ponte-Infante-Dom-Henrique-2021.jpg) informs the shallow arch, central merge, projecting slab, uncluttered horizon and spacing of paired banks of supports. [Visit Porto](https://visitporto.travel/pt-PT/poi/5cd04b49f979e0000169b549) supplies location context. The river fit and carriageway dimensions are gameplay adaptations.

## Geometry

Run Blender 4.5 in background with factory startup and `-P Assets/Environments/Infante/build.py`. Add `-- --low` for the alternative approach and append `--lod1` or `--lod2` after the separator for each distance mesh. Each principal FBX contains a single visual mesh with UCX convex collision. The two lighter FBX files contain only the visual mesh. Editable Blender files embed all 18 source maps. No new texture imports.

The origin is on the centreline at the level of the ends. Longitudinal Y runs from −148.13 to +148.13 m. Width is 20 m, including two raised 3 m pavements at +0.15 m. Four lanes share 14 m. Outer guardrails stand at ±9.80 m. Supports and footings stay inside ±134.8 m. The installer owns removable closures and connections beyond the span.

| Variant | Origin Z | Surface above origin | LOD0 / LOD1 / LOD2 triangles | UCX |
|---|---:|---|---:|---:|
| Infante | 45 m | Flat | 10,540 / 2,988 / 1,812 | 54 |
| InfanteLow | 4 m | 7 × (1 − (Y / 148.13)²)² m at 65 uniformly spaced stations, linear between them | 24,736 / 14,068 / 10,860 | 448 |

The low variant prioritises quay access, with the same roadway and footway cross sections. The maximum analytical grade is 7.28%. Its transverse joints, paint and kerbs use the same longitudinal samples as the collision surface. The two far levels remove drain grilles, base plates and intermediate rails, reduce post frequency and simplify the arch while preserving the crown and outer span. No real-time lights.

The first low profile submerged its springings. The revised low arch is set out independently from the deck at world elevation 9.36 − 7.94 × |Y / 116|^1.68 m along the upper face. Its thickness grows from 0.60 m to 0.85 m at exposed concrete caps over granite foundations. The lower face ends at Z 0.57 m, with water at −0.05 m. The reimported low FBX and simple collision have at least 7.72 m headroom across the central 70 m. Roadway and footway collision were compared against the first export and remain unchanged. The high alternative was not re-exported.

## Materials

Metric UV0 repeats with intentional overlap for tileable materials. Concrete uses [Poly Haven brushed concrete](https://polyhaven.com/a/brushed_concrete), CC0, from the existing Knoll set, 3 m projection, sRGB diffuse, linear ARM and OpenGL normal in Blender. In Unreal reuse `M_Knoll_Concrete_PH`, which already flips the green channel. Five other slots reuse the [Dock 07 library](../../Shared/Materials/README.md) with its existing VTD recipes and Unreal world projection.

| FBX slot | Shared source | Projection | Unreal |
|---|---|---:|---|
| Road | road, Poly Haven asphalt_02 CC0 | 3 m | M_Bridge_Road |
| Walk | sidewalk, Poly Haven cobblestone_floor_04 CC0 | 2 m | M_Bridge_Walk |
| Granite | stone, project VTD | 0.8 m | M_Bridge_Granite |
| Iron | lamp, project VTD | 1 m | M_Bridge_Iron |
| White | white, project VTD | 1 m | M_Bridge_White |

The Blender sources show the underlying scans. The Unreal materials additionally desaturate metal and paving and vary granite near water. The shared road shader's optional track mask uses absolute world X near the earlier crossing and does not add tyre darkening here. Preserve shared materials. Native import, visibility, contacts, performance and access validation belong to the coordinated Porto installer.
