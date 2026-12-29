# Porto facade laundry

Original PRYORS scenery by the project, 29 December 2026. These are fixed extensions of the V3 facade kit. The V3 Street and Cellar views set the architectural context. The three photographic references were used for observation only. No external geometry, photograph pixels, branded lettering, paid generation or character wardrobe assets are included.

## Local space and imports

Use kit.json with normals.json, keyed by the names below. For each triangle the two arrays in kit.json contain three XYZ points in metres and three corresponding Unreal UV pairs. Each matching normals.json entry holds the three smooth or hard corner normals. Winding is reversed from Blender as in the V3 installation. Scale position by 100 for Unreal centimetres. Keep +Y outward, +Z up, one opaque two-sided material, no Nanite, no collision, no navigation influence and no cloth simulation. Do not apply a second UV flip. The FBX exports have local pivots. Laundry.blend contains spaced copies for inspection, with three embedded textures.

| Module | Intended fit | Triangles | Local bounds XYZ in metres |
|---|---|---:|---|
| LaundryEstiva | Lot 271, centre of V3 balcony, long white sheet and two smaller items | 4938 | (-1.572, -0.024, -0.400196) to (1.572, 1.24472, 1.140112) |
| LaundryMouzinho | Lot 270, wall at sill height, trousers, dark shirt and towel | 2390 | (-1.331, -0.0305, -0.753751) to (1.331, 0.713468, 0.335) |
| LaundryMiragaia | Lot 279, wall at sill height, two lines with pegs | 4576 | (-1.331, -0.0305, -0.716811) to (1.331, 0.910153, 0.343368) |

The two brackets sit at X ±1.30 m. The rail attachments straddle Y 0.8004 m at Z 1.03 m. Wall brackets embed 30.5 mm. The V3 Window1 sill ends at 0.46 m before scaling. With its 0.53 depth scale and 25 mm wall offset it ends at Y 0.269 m. The nearest wall line is 0.60 m out. The modelled line droops 87 mm at centre and the pegs grip at the upper edge. Keep line depth independent of width. Check clearances at the actual selected bays in the game.

## Local detail pass

Only LaundryEstiva wraps the V3 balcony. The V3 kit is unchanged. The local Balcony in Facades/kit.json, transformed by the lot 271 opening scale (0.82, 0.92, 1), measures 3.116 m across. Its front is Y 0.8234 m, Z 0 to 0.14 m. The outer trim runs at Y 0.831 m with a chamfer, underside groove and side returns. The new rail covers the 19 V3 strips at 0.164 m spacing, centred on Y 0.8004 m. Lower and upper bars centre on Z 0.235 and 1.055 m. Iron collars, bolt heads, bases, end plates and mounting screws belong to this assembly only. The slab remains solid in the underlying game geometry. Do not instance this skin on balconies with other dimensions.

All three versions have contoured wooden peg halves, a two-turn metal spring and two pressure arms. The reference peg on the sheet sits at local X 0.2684 m. Additional cloth edges turn outward slightly above the bottom seam. The first macro check showed stretched textures on the long rails and the slab returns. The final pass splits horizontal rail UVs under the collars, narrows the projection across tall bars and maps the side and top faces separately. Repeated islands share a map. Small rust patterns can repeat on consecutive fittings.

## Surface sources

Dock07/ochre supplies the canvas seed, Dock07/lamp the dark paint, Dock07/stone the granite and Dock07/steel the hardware. All four are project sources in Assets/Shared/Materials. The medical cotton did not supply the sewn edges or hanging weave. These versions reuse the existing maps with local masks for wood grain, frayed paint, iron oxide, socket runoff and the folded and stitched hems. The former 1K sheet had no space for the stone fascia and fittings. The new packed 2K atlas has six textile islands with 648 usable pixels each, five fitting islands and a 2024 pixel granite strip. Each island has 12 pixels of padding. One material per model, shared trim UV, no separate lightmap UV. The 1.54 m sheet receives 421 texels per metre. Granite runoff follows the 19 sockets. There is no mesh-specific bake.

BaseColor.png is sRGB. ORM.png stores linear occlusion, roughness and metallic. DX.png is linear DirectX normal, already converted once from Normal.png (OpenGL). The three Unreal input PNGs are each 2048 square and total 12,259,437 bytes on disk. This is not VRAM or frame time. No new standalone library family is required for this layout-specific atlas.

## Reproduction

From this directory with Python, Pillow, NumPy, SciPy and Blender 4.5.15 LTS installed, run the following. Preserve the Dock07 tree and the local VibeTextureDesigner 0.1.0 tools. The environment used the checkout in output/pharmacy-gaia-01/surfaces/vtd. Set VTD_ROOT to override the checkout. Working maps and check renders go to output/porto29-detail. The Rust executable was absent. The Python layer compositor processes the maps and pack.py uses Pillow for the final ORM packing only, retaining the supplied occlusion map. flat.py prepares planar lookup coordinates. The recipe and source masks are reproducible from atlas.py.

    python -B atlas.py
    blender -b --factory-startup --python-exit-code 1 -P build.py
    python -B verify.py
    blender -b Laundry.blend --python-exit-code 1 -P check.py

Visual checks found an inverted fold below the shirt sleeves. The second pass corrected the sleeve profile and increased the drape. Numerical checks then found three inverted neckline triangles. The final pass deepened the upper panel and reduced the neck drop. verify.py passed on 11,904 triangles after the detail pass including winding versus normals, nonzero geometry and UV area, unit normals, atlas bounds and the DirectX channel conversion. The working inspection renders are not native game captures.

Run verify.py in Models. Set VTD_ROOT to the VibeTextureDesigner checkout if the default local path is unavailable. Use the rendered editor to run ../import_laundry.py before placement. The shared material requires a renderer for compilation.

The central map coordinator calls install_laundry.place() on the loaded current map after V3 and before saving. It checks the wall and opening instances, replaces only actors tagged Porto29 and returns the surviving anchors. Expect lots 270, 271 and 279, in that order. On reopening, call install_laundry.verify(install_laundry.supports()) and confirm three surviving lots. The assemblies have one material section each, no interaction or collision and an 85 m draw limit. Run Tests/porto_laundry.py for layout and replacement checks.
