# Sand study Full4

The 23 approved designs use the original Shore atlas for 14 unchanged models and the new Tide atlas for nine revised models. Two additional non-interactive ground details use Tide. The previous study is preserved. These are isolated trial variants for review. No production placement is authorised.

## Materials

The first sheet carried the same borrowed grain through dissimilar surfaces, including rubber, steel, plastic and cloth. Colour alone left the linear pattern in the normals. The new sheet uses source-generated height, wear, albedo and surface response with independent spatial frequencies for those materials. It retains only the original oak, timber and rope strips derived from the project Rabelo sheet. The generator is surface.py. Its inputs are the three Shore PNGs one directory up. All three Tide maps are 2048 square, with OpenGL normals and packed occlusion, roughness and metallic masks. Import flips green once. Use M_Tide with a single material slot. Long strips wrap horizontally.

| Row | Surface | Row | Surface |
|---|---|---|---|
| 0 | Black moulding or liner | 8 | Scuffed grey rubber |
| 1 | Muted red pigment | 9 | Zinc |
| 2 | Exposed oak | 10 | Pitted rust |
| 3 | Salted timber | 11 | Faded pennant cloth |
| 4 | Chalky ivory | 12 | Green leaf |
| 5 | Dented painted steel | 13 | Woven striped towel |
| 6 | Hemp | 14 | Muted teal plastic |
| 7 | Hemmed canvas | 15 | Sand and dried weed |

## Models

Use the original instructions with Full4/build.py and Full4/<piece>. Each entry has three mesh exports, source, Blender file and prop.json. The importer targets /Game/Pryors/Environments/Beach/Full4. The aggregate for the 23 models excludes Strand and Footpath. These two groups break up the dry sand with curled weed, shell fragments and boot marks. They have no collision or shadows. They follow the surface and never edit it.

| Piece | LOD0 | LOD1 | LOD2 | Ceiling | Boxes | Rows |
|---|---:|---:|---:|---:|---:|---|
| Dinghy | 1494 | 614 | 198 | 1500 | 24 | 0, 3, 5, 6, 8, 9 |
| Windbreak | 376 | 160 | 72 | 400 | 7 | 3, 6, 7 |
| Parasol | 396 | 164 | 64 | 400 | 5 | 2, 3, 5, 7 |
| OpenLounger | 340 | 112 | 78 | 360 | 15 | 2, 5, 7 |
| FoldedLounger | 192 | 72 | 58 | 200 | 5 | 2, 5, 7 |
| WasteDrum | 198 | 112 | 58 | 200 | 1 | 0, 5, 10 |
| Flag | 194 | 72 | 42 | 200 | 1 | 5, 6, 7, 9, 10, 11 |
| SeaFig | 180 | 90 | 36 | 180 | 0 | 1, 12 |
| Belongings | 550 | 294 | 164 | 550 | 7 | 1, 4, 8, 13, 14 |
| Strand | 197 | 78 | 28 | 210 | 0 | 4, 12, 15 |
| Footpath | 100 | 48 | 16 | 100 | 0 | 15 |

Combined triangles for one of each approved piece are 13872 / 6040 / 3090.

## Readback

The logical Succulent in the layout uses SM_SeaFig. The first candidate SM_Succulent inside Full4 was rejected after close camera inspection and is not placed. The previous Shore models outside Full4 remain available for the Full3 control. Use the asset path stored on each row of Full4-layout.json. Use pivot_cm, rotation in pitch, yaw and roll order, and scale3 to replay. All contacts and test captures are in output/praias-objetos. The six Street tie modules include the last slat at the paving. Do not duplicate them.

For the study, the reference sheets define the silhouettes and materials. The identity reference PortoFozApproach.png defines natural daylight, muted weathering and readable contrast. All decisions about finished appearance and installation remain open.
