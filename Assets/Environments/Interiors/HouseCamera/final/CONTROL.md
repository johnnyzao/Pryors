# House camera | model control

PRYORS, 27 December 2026. A digital camera, existing inventory kind 116. For the purple house bookcase, one at 0.6–18 m. Floor origin, forward −X Blender and +X Unreal. W × D × H 13 × 8 × 7.8 cm including metal lugs and hot shoe. No separate animation, emissive or transparency. The input is concept.png, a GPT Image study guided by Assets/Interface/Inventory/V3/Originals/Digital camera.png. The approved home.jpg governs wear and restraint. Keep the two dials, right shutter button and lens position of the large view. Infer the bottom, rear right controls and unseen joints from the smaller views. The small rear view implies an additional dial which is omitted.

## Sourcing and surface choice

- The security camera, industrial inspection cameras in the SimReady catalogue and cinema camera have the wrong silhouette. No third-party geometry or textures from those sources. The basement trophy uses a 13 cm body and 6.2 cm lens, but its surrounding strap exceeds the 17 cm board slot, has a high vertex count and reads poorly dropped on a board. Reuse its body, lens proportion and revolving sections as a starting point for the low-polygon construction, reduce the body width by the lug span, and keep the rim stops prominent.
- Dock07/steel and Dock07/rubber supply the texture grain of the grip and body. The sheet metal, blackened steel, and existing MI_glass_dark and MI_rubber alone cannot encode the ribbed focus ring, stepped rear controls, coated optical element or the patterned leather. A single 512 square UV atlas combines these in material regions with guard bands. All maps are original project materials. The lens is a glossy coated opaque insert for a single draw at shelf distance.
- LOD0 limit 400 triangles, one static object. Retain the rounded corners, plinth, top shoulder, strap lugs, three controls, focus ring, mounting ring and glass recess in construction. Keep screws, small cuts, seams, grip grain, viewfinder, LCD and arrow marks, rear dial, concentric brushing and coating in the atlas. Change only geometry at LOD1 and LOD2.

## Imperfection map

| ID | Location in main concept | Size and concentration | Surface response | View |
|---|---|---|---|---|
| A | Shoulder above grip and left of viewfinder | Small interrupted ochre-grey pits 0.3 to 1 mm, strongest along upper lip | Duller offset chips, small negative height | Quarter |
| B | Left base edge, under the outside shoulder | Faint short angled drag lines, a few distinct rubs on otherwise clean metal | Brighter metal at a grazing angle, interrupted colour | Quarter, front |
| C | Focus rim before black front flange | Nicks along the metal lip, spaced with a cluster high at left | Partly stripped paint, exposed metal, changed roughness | Lens macro |
| D | Front grip under left dial, corners | Black intact pebbled skin, slight pressure polish | Light roughness variation and local height grain | Quarter, side |
| E | Side slit behind first eyelet | One narrow straight line between metal bands | Dark recessed grain without chips | Side |
| F | Rotating dials and top shoe | Silver crest, dark tooth valleys and seat | Machined grooves, no rust | Top |
| G | Front lens and back display | Clean glass. No scratches or chips | Convex lens response and deep coated tint, switched-off screen | Front, back |
| H | Upper shoulder under inner dial | Small black circular focus aid in silver surround | Recess in normal and AO | Front |

The concept and stock icon are permanent input references. The previous technical mesh is for proportion only. The neutral construction is the same framing as the first finish for a separate silhouette check.

## Revision two

The v1 quarter and profile showed the finder standing just past its shoulder bevel, a wide rear eyepiece and the wrong alignment of the strap loops. Bring the finder inside both body radii and seat the lens tube into the shoulder. Narrow the eyepiece, open the strap loops sideways and cap their roots. Darken the steel and damp the reflected tint of the glass, preserving the cyan-violet coating and opening a seven-sided iris. Preserve the angle, spacing and sequence of the two left dials and right release. The underside socket is inferred. The lower levels simplify the lugs to blocks then remove them, holding the measured full width at all levels.

396, 198, 66 triangles. All three Khronos checks report zero errors and zero warnings. Blender export warns about shared samples. The exported material uses one sampler (9729 and 9987) for three images, with occlusion and metallic-roughness correctly sharing texture index 1. The source normal is OpenGL. The Unreal importer inverts its green channel once.

The run in output/PurpleHouse/Camera keeps v1/ and views/ for review. front.png, back.png, profile.png and top.png share the first pass framing. clay.png is the shape control, grip.png, tooth.png and lens.png show the enlarged details. lod0 to lod2 show the silhouettes, shelf0 to shelf2 simulate shelf size. raking-1 and raking1 move the softbox across the housing on a dark background.
