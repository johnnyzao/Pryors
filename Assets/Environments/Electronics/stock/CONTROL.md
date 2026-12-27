# Electronics stock, study 01

Independent display pieces in metres for static shelves, approximately 0.6 to 4 m. Base centre pivot and front along Blender -Y. Sizes and three levels in stock.py. Refer to the approved ShelfGoods and DrawerChest concepts for the method. Keep the clean boxed stock separate from the silver used equipment. No logos or promotional copy.

| Component | Silhouette and contact | Atlas detail and imperfection map |
|---|---|---|
| Film camera | Angled prism, dark shoe in silver frame, lens, shutter dial | Knurling and markings on the barrel, black pebbled wrap, clean coated glass |
| Speaker | Walnut enclosure, fabric baffle, woofer and tweeter | Weave, black rubber surrounds, turned metal, rim and mounting screw positions |
| Receiver | Silver fascia, dark shell, tuning and balance knobs, feet | Recessed scale with a red tuning needle, warm dial marks, sockets, rear terminals, cooling slots and brushing |
| Earphones | Cushioned arch and two shells resting on a post | Pad grain, seams, anodised and polished inserts |
| Laptop | Lid, hinge and base | Keyboard and touchpad inset, camera, ports, display unlit |
| Phone and handheld | Inclined screen and table cradle, physical sticks | Buttons, glass, sensor, grip and clean casings |
| Cartons | Three box sizes | Single-colour drawings, bar codes and flap seams on muted card |

The rear, sides and undersides are inferred. All surfaces are indoors, with light polishing and no weather damage. No previous electronics set. The phone in Revision-01 has a six-centimetre case profile and multiple high-density meshes. Neither the installed security camera nor the tripod camera is a handheld SLR. The Pipas loudspeaker is a drive-in fixture. The SimReady catalogue thumbnails in references/ show a stage cabinet and folded headphones, both different from the required silhouettes. No external geometry or texture was imported.

The SteelProps and Dock07 VTD sheets cover wood, steel, rubber and glass. They lack the instrument scales, turned cones, keyed laptop, barrel engravings and product packaging. The new family atlas reuses local material regions and adds purpose-specific surface details. Normal maps are OpenGL, with linear occlusion, roughness and metallic channels. Flip green once for Unreal. No animated or player-controlled parts.

## Checks

The street reference shows a three-driver walnut tower, a cassette deck and a separate amplifier below the receiver. They were added in addition to the two-driver shelf speaker in the room. All 13 products share one material. Compare check.png with ../street.png and ../room.png, macro.png for the lens and back.png for the rear panels. The reference omits the rear, so connection layouts, supports and underside detailing are inferred. Packaging uses unbranded printed product shapes and a small barcode. Glazing and switched-off screens use opaque dark coats. The displays, cradles and stands form a single static mesh for each SKU.

Run atlas.py in system Python then use Blender 4.5 in factory background mode with check.py. All 39 meshes passed geometry, base, size and tangent checks after triangulating end caps. See checks.json for costs. Some detailed front display units exceed the small prop proposal of 400 triangles due to ring profiles and bezels. The largest uses 920. The second levels stay under 330. Stock.glb passes verify.py, validate-materials.py and Khronos with 0 errors and 0 warnings. The Blender exporter mentioned sampler reuse on packed channels. All three images use the same linear filtering. detail.py found 659 texels/m, colour 0.65 and gloss range 0.39. Mean relief 2.52 degrees and shade spread 0.12 are below the generic thresholds. The broad blank glass screens, satin steel and unbroken carton faces need a smooth response. Preserved these quiet faces and inspected the contact detail on check.png and macro.png. Unmeasured here are Unreal appearance, collision, player actions and performance. A BLEND for this stock-only rig is not part of the assembly. stock.py is the source and build interface.
