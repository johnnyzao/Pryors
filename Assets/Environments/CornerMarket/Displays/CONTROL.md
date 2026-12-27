# Market displays · modular version

Scale and interaction change to the original accepted shop. Reference [original image](../Concept.png), [original stock checks](../Stock/CONTROL.md), the approved ShopShelf and ShelfGoods. Use the same CornerStock PBR atlas and preserve the original set. The combined mesh cannot lose an individual product and the early rows remove multiple products together. This family splits the four fixtures from all 15 standalone goods.

| Area of Concept.png | Dimensions and technique | Wear and detail |
| --- | --- | --- |
| M3, interior centre | Four pale steel boards, folded lips, slotted uprights, kick and tray edging. Two coordinating 100 cm spans. | Zinc and cream deck islands, light handling on returned edges, no corrosion. |
| M4, interior rear right | Full open cooler, four levels, 200 × 80 × 210 cm. Ventilated toe, internal returns, header and strip diffusers. | Vents and grooves remain in the sheet. No separate glass between hands and products. |
| M1, street | Three open wooden bins on a braced slatted stand. Flat base for stable fruit contacts. | Longitudinal timber grain and brighter handled edges. No fixed merchandise. |
| M2, glazing | Two street display levels above a closed cabinet. | Sage base, quiet wood, thin zinc shelf band. |
| M1, M3, M4 | Apples, pears, tangerines, cabbage, print sleeves, tins and bottles each stand independently. | Atlas print, stems, leaves, rolled lips, folds, softer rounded normals. No new names or marks baked into the sheet. |

The full fruit colour, carton backs and structural undersides are inferred. Viewing distance 0.6–5 m. No unique dents or rust beyond the original map. Every product sits on its footprint centre at Z=0, clear of the shelf above. Each display stands on the floor, right side at local −Y as seen from local +X. All collision centres and sizes use local UE coordinates in centimetres.

## Source checks for the 10× hall

- The final source makes 19 meshes at three levels, each using one CornerStock slot. The nearest fixtures use 240, 298, 390 and 148 triangles respectively. The tiny sealed packets may preserve the same triangle count between two levels when removing a face would expose the interior.
- The script in output/corner-market-10/displays/audit.py reopened all 57 FBXs and the packed Blender scene. Each FBX had one mesh, the expected triangle count, the selected material, a centred footprint, min Z of zero and dimensions matching the manifest within 0.01 cm. Normalised reduced-level bounds retain the top of each stem and carton.
- The 64 shelf, 64 cold cabinet, 27 fruit and 32 window positions pass the floor, tray-contact, overhead and lateral clearance tests at all three levels. The conservative 16.626 × 16.626 × 27.8 cm envelope covers all fifteen products. The check is geometric. Selecting the product in front of another is tested in the game.
- The three GLBs pass verify.py, validate-materials.py, detail.py and the Khronos validator with no errors or warnings. Near, intermediate and far medians are 371, 276 and 268 texels per metre. Sampled relief is 5.01°, 4.92° and 4.94°. The exporter shares one packed ORM sampler as in the original set.
- In output/corner-market-10/displays, empty.png and populated.png use matching cameras. loose.png is an inspection of all fifteen independent items. The inspection script instantiates goods in memory only. Neither display FBXs nor source shelves contain baked stock.
- The populated view keeps the counters, timber strips, four fridge levels and short handling wear from the concept. The fruit bins are intentionally flat and the solid products occupy distinct slots. This is a source review. No claims of native frame time, multiplayer, price, targeting or packaging are made here.
