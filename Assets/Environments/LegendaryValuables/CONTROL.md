# Watchmaker's case · TestZone
Source concept.png via built-in GPT Image, 2026-12-27. See prompt.txt. The approved home.jpg governs wear, daylight and the quiet palette. Existing inventory Watch, Ring and Necklace govern the contents. Precision control is the syringe. No graphic or name from another game. First study, no earlier model of this box. The underside and rear, hinge depth, unseen half of the chain and the fit of the watch on the cushion are inferred. Camera 1–3 m away. One station, four independent meshes at a single pivot, 30 × 19 cm footprint, tray 5 cm tall, lid leans back 11°. Front +X in Unreal, bottom centre. All measurements in cm unless specified.

## Controls before construction

| Part | Geometry | Detail on shared Valuables sheet | Check |
|---|---|---|---|
| Walnut case | continuous rounded rim and base, open lid, edge relief | SteelProps walnut adapted, broken finish on front only, satin pores | front/back |
| Velvet | fabric tray lining, two dividers, four rolls, raised watch pad, necklace pad, fitted lid insert | recoloured SteelProps velvet, dark piping, pale worn seam | empty / close |
| Fittings | two brass hinge plates and knuckles, lock, folded ribbon on viewer's left | keyhole and four rivets, brass speckle and grooves, woven warp | grazing |
| Timepiece | 4.2 cm bezel, lugs, crown, strap fitted to cushion | twelve batons, two hands on navy face, edge stitches and crazing | macro |
| Solitaire | gold band sunk between centre rolls, setting and facets | faceted clear stone, subdued warm gold | macro |
| Pendant | tucked chain, bail, clipped corners and bezel | alternating link highlights, green step-cut face | macro |

## Imperfection map

Coordinates relative to the visible surface, top left origin. Keep these masks separate from general wear.

| ID | Region and scale | Channels |
|---|---|---|
| W1 | front x .86–.91 and .956–.99, along top edge, separate sloped chips and pale dot, length 9–13 mm | colour, height and roughness |
| W2 | front x .17, .24, .30 and .34, near bottom edge, scattered 1–5 mm chips | exposed fibre, roughness and normal |
| W3 | lid upper arris and front edges, fine intermittent pressure shine, sides intact | grain and lacquer |
| V1 | lid thread inset about 7 mm, softer along top, a little rubbed in the lower left | nap, relief, AO |
| L1 | lock perimeter, four dimples and rubbed keyway centre, no rust bloom | height, brass and roughness |
| S1 | creased strap, bright thread at both margins, watch crystal intact | height, colour and roughness |
| P1 | clean stone, watch, gold and velvet rolls | no chipped paint or rust |

Checked shared material catalogue, Dock07 and Unreal instances. SteelProps has 300 × 150 walnut, 116 × 116 green velvet and a 300 × 24 brass strip. No fitted burgundy stitched panel, dial, clasp, strap, emerald or unique edge damage is available. Use those shared sources as bases on one 1024 atlas. Menu Shelf objects.py provides dimensions and construction for the turned watch and stepped stone. Its trophy props include an easel or enlarged cushion, so they cannot be removed individually from this tray. Adapt the profiles at physical scale. NVIDIA SimReady local index had no watch, necklace or jewellery result. All new geometry is authored here. No Tripo.
