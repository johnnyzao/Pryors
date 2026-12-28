# Purple-key jewellery shop

TestZone study, 27 December 2026. Compare at 1–3 m inside and 6–15 m at the street. Concept.png was generated with GPT Image at the player's request. Reference for the workbench, useful fittings and believable wear in service is the identity image of the Basement, with the approved JewelleryCounter and DrawerChest for their brass, walnut and moving clearances. For construction, [the University of Porto's survey of Rua das Flores](https://artsandculture.google.com/story/rua-das-flores-materials-and-shapes/LQXBrQF-fLrFFA) documents the use of wood, iron, glass, tile and stone. No external images or meshes are embedded.

## Controls and imperfection map

Coordinates refer to the concept from upper left. Both views use a different camera. Back, side walls, location of the till, top and roof pitch are inferred. Dimensions in the handoff take precedence over perspective. The design is under review.

| Area | Construction and control | Surface and signs of use |
|---|---|---|
| Cornice and roof 45–865, 8–119 | Hipped tiled roof with projecting ridge caps, rolled edge and dark rain gutter. Profile and elevated rear. | Existing Town RoofTile repeated 2 m. Small variation on cap ends. Colour shifts with clay firing and exposed edges. No repeated large chips. |
| Upper facade 119–800, 119–425 | Twin stone lintels, framed casement pairs, parted interiors, shallow cast-iron balconies with rings. Full front and 3/4. | Glaze with blue-grey floral transfer, 150 mm baked chamfered tiles. Irregular fading with crisp grout. No large damage. |
| Granite cheeks 52–127, 92–812 | Separate ashlar courses, narrow joints, heavy plinth and projecting caps. Check the right rain pipe at 850. | Reuse Dock07/stone. Foot course darkened in the splash zone, about 9 cm above the pavement. Joints recessed. |
| Sign and glazing 126–790, 442–710 | Empty black fascia with brass perimeter and return. Recessed track, working sliding leaf and clear views into two cases. | SteelProps walnut, oriented stiles, polished brass with subdued edge wear, no generic chips. Lower door panel inset and a brass cylinder under the pull. No baked letters or false reflections. |
| Shopfront base 126–790, 704–812 | Timber panels with narrow wood mouldings and a heavy granite base. Sight from each end. | Grain upright on posts and across each lower panel. Darkened kick plate. The largest visible wear is at the threshold. |
| Shop floor 1150–1550, 543–887 | Two triangles with a physically scaled checkerboard. Inspect from the doorway and at ground level. | Grey and buff limestone squares with small edge loss in clusters and lighter aggregate. New pattern needed because OldTile has diamond inserts, the street paving has curved seams. Small chips in bevels, not black marks on the centres. |
| Ceiling 900–1760, 0–221 | Moulded perimeter, pendant chain and turned brass sockets, flared diffusers. Inspect looking up. | Shared plaster with soft variation at 3 m. Lamp emission only in the diffuser. Daylight enters through the facade. Lighting by the native scene. |
| Interior walls 920–1750, 204–542 | Raised dado, glazed hanging cases, cedar boxes, framed prints, service panels, crown. Inspect to rear and back to the door. | Restrained plaster, walnut trim, steel and glass. Preserve smooth panels away from moving contacts. |
| Workbench 1170–1490, 310–553 | Stacked side drawers, brass pulls, articulated task light, tools and stock on wall shelves. Leave all three loot pads clear. | SteelProps with directional grain and handled metal. Worn leading lip, quiet drawer surfaces. Safe and two glazed counters spawn separately. |

Existing alternatives were the fixed city Jeweller assembled for another plot, the 96 × 210 plain door, and ShopShelf at 110 × 48 × 182. None fits a 136 cm sliding clearance or the two 304 cm sealed window displays. SimReady had no matching jeweller showcase. Reuse the counter proportions and atlas, the tested shop glass, Town tiles, render and Dock07 granite. New maps stay local pending approval. No Tripo or bought assets.

## Checks and revisions

The neutral and PBR captures are under `output/PurpleJeweller/Building`. The open doorway, front, handle, ceiling, rear and approach were inspected in Blender. In the first pass, the back of two lower stiles was coplanar with the adjoining wood. Splitting the panels also raised the median sampling of SteelProps from 129 to over 260 texels/metre. Wood now runs along the boards. The rack for the bench tools meets the bench and wall, and the low stretcher joins both drawer banks.

The second inspection used the actual LargeSafe, both JewelleryCounter sets and all nine LOD0 goods meshes. The wall frames and four identical cups read as repeated placeholders at door distance. The final model uses a walnut clock with a brass bezel, mounted jewellery samples, wheel settings and a small tool rail. Two dissimilar tool cups share the work area with a vice and a parts tray. The shared collision bounds did not change.

`verify.py` in the run folder reopens all three GLBs. It checks slot presence and triangles, raycasts the stands, counter and safe locations, and checks for intersections at eight stations across the door travel. The sweep excludes floor and header contact. There is a continuous 80 cm test corridor to just short of the worktop. Native movement tests are separate.

The shared SteelProps atlas has low relief and a constant occlusion channel. Painted fittings, polished trim and interior walnut retain the same response as the approved counter. The shared granite relies on the joints between courses for its deepest shade. The existing Town plaster is intentionally quiet under broad lighting. Limestone occlusion spread was 0.11 against the 0.12 guide, with the remaining shade supplied by stone relief and contact. The two constant materials are clear glass and a luminous diffuser. The unused UV and tangent notices for these two simple surfaces in Khronos are expected.
