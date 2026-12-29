# Ponte Maria Pia

Original Blender 4.5.15 LTS scenery for one crossing in Porto. The
[photograph](https://commons.wikimedia.org/wiki/File:Ponte_Maria_Pia_-_Porto.JPG)
and [railway inventory](https://servicos.infraestruturasdeportugal.pt/a-descobrir/obras-de-arte/ponte-maria-pia)
are references only. No external geometry or photographs ship in the model.
The existing double road deck of Ponte Luís I cannot supply this single
railway deck or its two splayed, crescent-shaped trusses.

## Fit

The origin is on the centreline at sleeper height. Local X runs towards
Gaia, Z points up. The nominal site is (555, 0, 45) m. The 354 m reference
deck becomes 310 m, retaining the 4.5 m width and 160 m span. Rise is
37 m instead of 42.6 m to keep the bearings clear of the water. Six battered
piers, two frames on the arch and two closed stone ends support the deck.
The dead ends and buffer stops are a map adaptation. No traffic connection.
The largest footprint is 310 × 15.4 m. Foundations reach local Z −49 m.

## Surfaces

The editable scene references the project's existing maps by relative path.
The first three materials reuse the [Dock 07 VTD sets](../../../Shared/Materials/README.md)
at 1024². The last uses the [cash table](../../../Equipment/CashTable/README.md)
at 2048². No new texture memory is bundled in the FBX. Colour is sRGB,
normal and ORM linear. Use the existing Unreal materials with DirectX normals.
Blender uses OpenGL normals and the roughness and metal channels of ORM.

| Slot | Surface | UV repeat | Detail |
|---|---|---|---|
| Iron | lamp | 0.99 m | Painted chords, ties, post collars and bracing |
| Granite | stone | 0.8 m | Footings, projecting courses and end caps |
| Rail | steel | 1 m | Running heads, webs and feet |
| Sleeper | CashTable Wood | 1.8 m | Cross ties, walk boards and buffer beams |

These are repeating material UVs. There is no unique lightmap or new
mesh-specific weathering bake. Use full precision UVs on the long runs.

## Rebuild and check

Run from the root with Blender on PATH.

```powershell
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/MariaPia/build.py
blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/MariaPia/check.py
```

The generator takes metre values after `--` via `--half-length`, `--span`,
`--rise` and `--foundation`. Use `--output` for studies or `--blend-only`
to relink the authoring scene. The checker targets the delivered dimensions.

Independent FBX round trips passed at 31,000 × 1,540 × 5,040 cm, with
42,120 / 26,100 / 10,188 triangles, coherent face winding, positive volume,
four slots and non-degenerate UVs. The main file contains 207 convex boxes
for the deck, parapets, stops, piers, foundations and both chords. The smaller
braces have no individual hulls. Import the other two FBX files as LODs.
All twelve linked images loaded on reopening the Blender scene.

The source checks do not cover Unreal collision cooking, material assignment,
camera views at arm's length and across the river, circulation or frame cost.
Verify those in the native map before delivery.
