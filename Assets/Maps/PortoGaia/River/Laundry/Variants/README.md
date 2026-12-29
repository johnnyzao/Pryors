# Porto clothesline variants

Six original fixed extensions of the existing V3 facade laundry. These are scenery only. They are separate from the three detailed sources in ../Models and reuse the exact same M_Laundry material and atlas. No new texture, licence, map edit or external asset. The visible designs follow the Estiva, Miragaia and Mouzinho family, with muted fabric, shared stitched borders and dark iron brackets. Clothing here is fixed scenery and has no connection to character equipment.

| Name | Mount | Contents | Triangles | Minimum Z | Maximum Y |
|---|---|---|---:|---:|---:|
| LaundryDenim | Balcony | Two pairs of jeans with raised waistbands and a pale shirt | 708 | -0.064106 | 1.219878 |
| LaundryBath | Balcony | Three striped bath towels in descending sizes | 596 | -0.146852 | 1.214766 |
| LaundryBriefs | Wall | Two briefs, boxers, two socks and a spare peg | 828 | -0.080000 | 0.660548 |
| LaundrySparse | Wall | A shirt, a small towel and three unused pegs | 600 | -0.368588 | 0.676427 |
| LaundryPegs | Wall | Bare line and nine grouped wooden pegs | 524 | -0.080000 | 0.650000 |
| LaundryLinen | Wall | A wide sheet, small towel and one spare peg | 560 | -0.727458 | 0.694160 |

## Placement and cost

All bounds and coordinates use metres. Each module spans X from -1.331 to +1.331 with two attachments at X ±1.30. +Y faces outside. Use the same V3 opening transforms as ../laundry.py. For balconies use Estiva's local pivot with grade centre Y 0.8004 and Z 1.03. Do not copy the detailed balcony overlay into these variants. Both sit on the existing V3 railing. For wall variants use the Mouzinho wall centre at sill height, with a 30.5 mm bracket embed and line at Y 0.62. Check the actual host, shutters and minimum street clearance per placement.

The six source meshes total 3,816 triangles, one section per mesh, sharing the existing atlas, not six new materials. Render opaque and two-sided with no collision or navigation influence. Use instancing, the parent's distance policy and the same material as the original assemblies. Normal axes and winding are already prepared for the kit importer. Import kit.json and normals.json together, scaling positions to centimetres. Do not apply a second UV conversion. The .blend offsets are for inspection only.

For the repeated set, the jaw profile and steel hinge use simplified solids, with no helical wire. The rope has eight segments, with sag ranging from 22 mm to 123 mm according to the load. Small details share the 2K atlas. The jeans use the existing slate cloth region with a separate waist trim to avoid a new texture. No additional stone cladding, game physics or wind animation. Triangle counts do not measure frame cost.

## Reproduction and checks

Run from this directory with Blender 4.5.15 LTS and Python with NumPy and Pillow.

    blender -b --factory-startup --python-exit-code 1 -P build.py
    python -B verify.py
    blender -b Variants.blend --python-exit-code 1 -P check.py

The first command reads only the existing BaseColor, Normal and ORM images of the original Models folder. It packs these in Variants.blend and writes the two local JSON files. The second verifies atlas region margins, triangle and UV area, winding, corner normals, DirectX conversion, attachment locations and bounds. The third reopens the packed file and checks the shared material, embedded images and colour spaces, then produces two inspection renders in output/porto29-city. Both faces were inspected in Blender. Native Unreal placement, circulation, performance and game captures are separate coordinator checks.
