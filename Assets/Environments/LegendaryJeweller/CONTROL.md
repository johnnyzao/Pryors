# Legendary jeweller · study 02

The player requested ten times the first floor area, wider interior spaces and pickup of all exposed goods. Reuse the initial family and preserve the original sources. The current [gallery layout](README.md) occupies 36 × 25 m, with 4.52 m of clear height, eight 2.8 m arched windows and three openings of 3.56 m leading to separate rear rooms. A stepped walkway crosses the east kerb. Keep the existing ramp lanes clear.

The hip caps and stone base continue the roof and sill of study 01. Use the same granite, ironwork, walnut stands and muted green velvet. The freestanding islands flank a clear central aisle. Each island has two usable glass cases, a stepped centre deck and two end boards. Leave side shelves open to the room for direct pickup. All eight window fronts stay sealed. The rear workbenches have accessible velvet pads. Remove the old fixed drawer fronts and simulated tools so there are no false containers.

The Blender contact check uses the original five designs, all 22 counters and the eight safes. Additional loose variants, the entrance panel, the key and sign belong to the game. The 79 solid boxes agree at all three levels. Check the viewing ray from the street, reach, disappearance, backpack increase and refill at the window, wall, island and bench. Check the cleared route to each safe and the glass on interior and exterior views.

## Retained study 01

Player review in TestZone only. The first control is [the GPT Image sheet](concept.png) with the [prompt](prompt.txt). Design comparisons use the [approved walnut counter](../Interiors/JewelryCounter/final/concept.png) and the [lived-in first house](../../../Docs/Identity/Reference/home.jpg). The existing town shell is closed. It has no ground-floor circulation to preserve. Keep it as a module for other plots.

| Component | Construction, surface and contacts | Check |
|---|---|---|
| Front | 900 cm wide, central 160 × 236 clear opening, sealed arched displays. Block joints and projecting granite quoins, light render, stone plinth, dark iron frames, curled fanlights, fascia and brass pins. Live sign in both languages. | Straight and grazing views from the street, key stand clear of the door |
| Roof | Hipped clay tile roof and ridge, boxed eaves, gutter and strapped rainwater pipes. Shared town tile at 2 m. | Sides and high angle |
| Windows | Glazed front and stepped walnut display decks with linen stands. Support for the test key has a lipped tray, separate from the stock. | Sealed glass and base contact |
| Sales floor | Narrow stone inlay and pale tiled aggregate, walnut fittings and brass hardware from SteelProps, mouldings in plaster. Open clear central aisle. | Door to safe, back to door, view along cases |
| Vitrines | Four instances of approved model 12 with the stock on the velvet. Glass, inventory and refill use the town rules. | Two objects per case, empty and restocked |
| Workshop | Scalloped bench, pin, tool bar, lamp, stool, drawers and metal cups. Safe model 8 opposite. | Back wall and tool contacts at arm's length |
| Lighting | Daylight through the display windows. Opal pendants and local lights with the town's falloff. | Look up and compare light on both sides of counter glass |

## Imperfections and inference

Granite has fine mottling, broken joints at the corners and darker footing along the kerb. Preserve the clean main wall and shadow gaps rather than painting dirt across it. At normal scale the threshold is scuffed along its length, the rainwater pipe has rings at its joints and the fascia has a pin at each end of its rails. The bench lip is lighter along the concave hand contact and the handle rails show worn brass. The display cases keep their approved small wood marks. Case hinge wear, strap creases and the metalwork of the valuables belong to Goods. No cracks or graffiti. No baked light. The outer sides, back, rear of counters, hip slopes and the key stand are inferred. Daylight rules out the sealed-room light bake. No paid third-party operation.

The surface library already covers render, stone, metal and wood. Use the existing Town plaster, roof tile and stone instances at their source scales, the interior SteelProps atlas and the actual ShopGlass. Granite detail can reuse the Dock07 VTD stone if the town slab is too even in game. No changes to global materials.

## Revision checks

The first inspection showed a dark strip across the entrance and a shallow roof. Separate the stone sill from the underlying tile by 3.5 mm, recess the vertical stone faces by 2.5 mm and lift the ridge from 525 to 566 cm. Reopen the packed scene and check again at street height. The movable door, key, bilingual fascia lettering, cases and safe only appear once assembled in the engine.

The density and contrast report flags deliberately quiet surfaces in the architectural GLBs. These are comparison materials from the shared library. Inspect the installed town instances with daylight in the engine.

| Surface | Measured detail | Reason to retain |
|---|---|---|
| Granite | 1,280 texels/m, relief 7.83, low shade variation | Continuous slab. Joints and edge shadows come from the geometry. |
| Render | 341 texels/m, relief 2.18, shade 0.02, gloss 0.06, colour 0.05 | Fine lime finish across a clean wall. Coarse marks would repeat through the arches. |
| Floor and mouldings | 341 texels/m, relief 2.88, low shade variation, gloss 0.05, colour 0.08 | Narrow geometric joints and restrained tonal change in the tiled field. |
| SteelProps | Median 174 texels/m, tenth percentile 83, relief 0.76, low shade variation | The low readings are on long satin rails and thin edging. Retain the shared fittings sheet and geometric detail on the bench. |
| Glass and opal | Parameter materials | The town uses clear shop glass and a constant warm emitter. The emitted colour is supplied by the mesh UVs in Unreal. |

## In-engine review

The first Development visit on 27 December 2026 confirmed the stand, the key, two rejected attempts, the opening, both blocked shopfront windows, four cases with eight displayed goods, the safe stock, one ring transferred to the backpack and the next refill. The inventory uses the established item pictures. In particular the watch dial and ring stone in those pictures differ from these models.

The first street and interior captures exposed a checker pattern across the glass of the building. The regular counter glass lacks an instanced shader. The revised shell uses the town's single static component path.

The 19:51 Development visit to study 02 confirmed transparent street glazing, 118 reachable loose items, 88 goods in 22 working counters and eight stocked safes. A simulated Use press collected items from the window, wall, island and workshop. A duplicate request awarded nothing. A long press at the glass and a normal inventory transfer moved one ring. The stock stayed depleted until leaving. The test rejected the wrong key, distant entry and a pickup attempt through the closed street window. This was a standalone run.

The first gallery pass showed a generic container name, dark joinery and jewellery visible chiefly to the street. Use the actual furniture title already supplied by the town. Aim the lower side displays into the room and keep the high centre bust facing the street. The current lighting uses nine 16 cd pendants, eight 5 cd window lights and eight short-range 2.4 cd island lights. Keep the existing counter, glass and shared daylight unchanged. The placement check found a supporting surface at the centre and four corners of all 118 loose goods at all three levels, with no overlapping pairs.

## Floor and walls

The player asked for the floor light to be corrected and the walls filled. The floor used the pale trim of the mouldings, which reflects about 95% of the light. It now uses the town granite, close to 50%, with 120 cm slab joints up close. The nine pendants drop from 16 to 8 cd and the window lamps from 5 to 2.4 cd. Eleven 3 cd lamps light the wall cabinets and four 4.5 cd lamps the long walls.

The walls carry a walnut dado, plaster bays in double walnut mouldings, opal sconces and green cloth above the cabinets. Large green panels were tried first and looked like blackboards. Everything that looks like merchandise can be taken. The placement check found support for all 190 loose goods at the three levels, with no overlaps.
