# Goods control sheet

V1 · [GPT Image study](Concept.png) with [prompt](Prompt.txt), based on approved V3 originals Watch, Necklace, Diamonds, Ring, the approved JewelryCounter concept and the precision reference in the syringe study. The player requested direct production for TestZone review. This concept has no previous approved version. The first neutral build serves as the control.

## Construction plan and imperfection map

Padded stands for a neighbourhood shop. Front −Y, Z up, dimensions in centimetres. The underside, rear clasp, backs of the plinths, hinge and cases are inferred. Inspect at roughly 2 m and in macro. All surface detail uses a single sheet. The SteelProps walnut and velvet swatches cover areas of the plinths and pads. No existing sheet combines the matching dark watch face, indexed hands, strap stitches, rope, emerald, diamonds, ring pad and radial stone seats. Keep the existing atlas intact. Adapt the walnut, steel and velvet regions in a separate sheet with object-specific relief for the new parts.

| Mark | Reference and size | Technique | Check |
| --- | --- | --- | --- |
| W1 | Watch round blue face, twelve slim gold indices, two gilt hands, clean centre pin and knurled crown | Chamfered case and crown, indexed relief in dial texture | Front macro |
| W2 | Brown strap, both rows of warm stitches and transverse creases concentrated at the 12 and 6 o'clock shoulders | Embossed leather texture and stitched edges mapped around the pad | Front and rear |
| W3 | Cream nap and soft rings at both outer edges of roll | Curved profile, ivory nap, brass post and small foot | Side |
| N1 | Truncated dark velvet collar, narrow waist, soft shoulders, no tears | Elliptical sections and short pile | Front and rear |
| N2 | Substantial two-strand rope turning round back of collar | Tube in mesh and spiral groove in surface | Back contact and shoulders |
| N3 | Vertical octagon, beveled green facets, thin dotted gold border, bail | Separate panelled cuts, bead texture and solid bail | Front macro |
| D1 | Five diamond seats, 3 above 2, larger centre, clean soft depressions | Angled velvet insert with five recessed seats and radial occlusion | Full and empty |
| D2 | Five bright clear stones with contrasting facets | Radial facets with crown and small table, no glow | Full |
| R1 | Rounded dark wood box with fine gilt lip and ivory interior | Recessed insert and split cushion | Three-quarter |
| R2 | Gilt band and single round stone | Raised half band and claw mount | Front |
| B1 | Dark walnut fronts with visible grain, light rubbing along lower and outer corners, intact continuous brass thread near top | Shared grain, bevel UVs and modeled brass | Side lighting |
| Clean | No deep chips, scoring, missing fabric, rust, lettering or trademarks on any item | Preserve | All views |

Near-view target for individual stands below 600 triangles each. Hero pieces detach at a common counter pivot. All 3 LODs must keep each contact, silhouettes, body colours and count. The window goods are simplified models assembled in a single batch. Temporary comparison captures belong in output/PurpleJeweller/Goods.

## Review

The initial, intermediate and current Blender captures are in `First`, `Final` and `Checked` respectively in that test folder. Inspect.py uses the same camera and light across revisions, except for Profile, the grazing light view. Front puts the independent pieces side by side for the concept comparison. Player is a distance simulation. The actual counter layout stays in the three GLBs.

| Marks | Correction and remaining difference | Evidence under Checked |
| --- | --- | --- |
| W1–W3 | Increased case segments and retained the dial relief, seam stitches and cylindrical cushion. Reduced shoulder hardware and simplified the small crown at game distance. The post occupies a small gap in the underside of the strap. | Watch.png, Rear.png |
| N1–N3 | The silhouette keeps the neck, shoulders and seat. More contrast between angled cuts gives the emerald a clearer edge. The twisted rope uses a solid core with relief. The repeated showroom copies simplify the chain. | Pendant.png, Profile.png, Empty.png |
| D1–D2 | Strengthened the five occlusion wells. Enlarged the individual cuts slightly and replaced a regular star texture with differently absorbing facets. The five recesses remain when the loot is removed. | Gems.png, Empty.png |
| R1–R2 | Narrowed the lid to prevent coincident faces at reduced levels. Added gilt trim below both cushion halves and four claws on the solitaire. No text. | Ring.png |
| B1 | Preserved continuous walnut grain and gilt lines. The first low-detail junction of two necklace strips overlapped in the glass cabinets. Separated their ends behind the pendant. | Front.png, Clay.png and the assembly captures under ../Building |

The three GLBs passed Khronos validation without errors or warnings, the two material checkers and the decoration geometry, size, triangle budget and coincident face checks. Near, middle and far contain 11,484, 6,030 and 3,482 triangles in total. Surface check at the closest level measured 1,231 texels per metre at the median, relief 3.95 degrees, shade 0.19, gloss 0.65 and colour 0.64. Readback.json records reimporting all three GLBs and all 27 FBX files into clean Blender sessions. Verify.py checks the planned contacts and clearances under the glass in all levels. The right counter has the smallest overhead gap at 3.95 cm.

The in-engine importer checks authored local coordinates, materials and triangles separately. Player approval, performance and game actions are outside this model check.
