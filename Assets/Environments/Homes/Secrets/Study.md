# Finish study 01 | control before construction

Approved shape controls are the three grey PNGs one directory above. No colour reference was approved. Compare both states at matching angles against those sheets and the lived-in, modest home in Docs/Identity/Reference/home.jpg. The grey controls show no intentional surface damage. All wear below is proposed. Rear faces, fine paper artwork, the covered jar interior and the reverse of the lid are inferred. Inspect at roughly 1–2 m for the board and safe and at close range for the jar.

| Element | Geometry and source | Proposed surface and local wear mask |
|---|---|---|
| Board | 150 × 6 × 100 cm. Preserve frame, four prints, two clips and folding cover. | HouseFurniture timber rail. Cork pinholes near upper corners, millimetre pits. Paper folds across cover at quarter intervals, edge yellowing and faint transfer ink. Keep centre legible. |
| Safe | 48 × 38 × 38 cm. Append approved LOD0 parts, right hinge, 90 degree swing, two bolts and shelf. | Preserve SteelProps atlas, UVs and existing edge wear. No additional damage on the approved safe. |
| Jar | 11.8 cm diameter, 18.6 cm closed. Preserve shoulder, threaded neck, lifted lid and packet. | Brown glaze with pale contact rub at foot, fine crazing and speckle. Faded cream paper with a stained edge, dark pressed steel rim with rubbed highlights. Retain blank label. |

The shared Dock07 steel and HouseFurniture rail have suitable physical functions. The 50 × 64 SteelProps cork patch would give only 34 horizontal texels/m over the panel. The existing paper and wood instances lack the four prints and folds. The market ceramic sheet is for architecture, with no foot contact or jar glaze. Study-only maps are generated locally from original procedural masks. No library changes. Reuse the approved safe without repainting.

## Review | Blender 4.5.15, CPU Cycles, four threads

All three final PNG pairs were opened and compared with the approved grey shapes and the first-home reference. Board paper marks and four monochrome architectural/vehicle illustrations are original placeholders for print content. Cork relief reduced after first-pass comparison (first/MissionBoard.png). The cap had a distracting white reflection in first/PantryJar.png. The revision softens its microrelief, increases roughness and reduces rim light. The safe retains its original textures. The lid is shown lifted for inspection only.

Reopened three packed BLEND scenes and six independent GLBs. See reopen.log for measured centimetres and triangle counts. Both states share a camera in each BLEND. GLBs use metres at the object origin. Triangulation fixed first-pass tangent warnings. See khronos.log (errors, warnings), verify.log and validate-materials.log. Each material includes embedded colour, tangent normal and roughness/metal data.

Detail flags in detail.log are retained for review. The smooth cap intentionally has reduced relief after the light test. The uniform glaze, ink and tape keep low colour spread. Rail, brushed steel and the approved safe use their existing low-relief sheets with little or no baked shade variation. Rail gloss and pin colour variation are limited by those source maps. Do not repaint shared assets based on aggregate thresholds.

Study limits: high-density comparison geometry, separate materials and static poses only. Not game LODs, animation, interaction, collision or Unreal validation. No approval of colour implied. No moving-light or in-engine distance test performed. Production would require consolidation, clearance checks and game validation after the player selects finishes.

