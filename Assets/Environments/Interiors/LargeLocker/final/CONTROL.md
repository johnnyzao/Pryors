# Large locker control sheet

26 December 2026. Approved dimensions and form from the large locker study, based on the original Locker/final/concept.png. The back, left side, inner leaf and floor follow the original inferred surfaces. Use distance 2–6 m plus close interaction.

| Part | Construction and control | Result |
|---|---|---|
| Shell and leaf | Folded lip, 4 mm case bevel, 3 mm leaf bevel, 20 mm thick leaf. Inspect in profile and half open. | Shape retained. No shelf or rail. Cavity survives all levels. |
| Pull | Black 27 cm bar centred at 105.5 cm, plates and rivets. | Original fittings preserved in close view. |
| Door | Two groups of six slots, blank holder, fasteners. | Rebuilt relief in normal, occlusion and colour. No extra triangles. |
| Inside | Quiet olive steel with dark edges. | Interior and reverse of leaf now have their own 264 × 680 region. |

## Imperfection map

S1 and S2 are the pale diagonal scratches at 53% across / 42.5% down and 43% / 70% down. They rise to the right, approximately 13 and 23 cm on the larger panel. Both are visible in colour, roughness and normal. C1 is the broken paint on the foot and lower corners, in metal, colour, roughness and normal. Upper areas retain clean paint around each vent. The wear and slots use analytic masks in textures.py.

## Surface and provenance

The YardProps trial left a 120 × 536 door region and only 50 × 44 for the whole interior. Its median density of 50.65 texels/m failed close inspection. Changing tint or gloss could not restore the missing resolution. The final dedicated 1024 atlas packs a 432 × 984 door, outer sheet, lining and existing YardProps pull, plate and edge strip. Painted steel uses the project's procedural [Dock 07 gate](../../../../Shared/Materials/Dock07/gate/recipe.json) by VibeTextureDesigner, resampled for the 2.1 m panels and tinted to the original olive. No third-party model or new external material. BaseColor sRGB, normal OpenGL with green flipped once on UE import, linear ORM for ambient occlusion, roughness and metal.

## Checks

Three packed GLBs pass Khronos without warnings, map checks, geometry, travel, floor and size. LOD0 median density 318 texels/m, relief 5.05°, shade spread 0.21, gloss 0.33, colour 0.15. The final closed and open Blender renders show the scratches, separated slots, darker lining and worn sill. Local evidence is under output/large-locker/ (final-pair.png, final-wide.png, final-check.log and import.log). PROP_IMPORT PASS LargeLocker and LOCKER_PBR PASS in UE 5.9. No material substitution reported during import.
