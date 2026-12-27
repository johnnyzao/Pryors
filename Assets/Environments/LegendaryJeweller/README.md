# Legendary key jeweller

## Visit the 900 m² gallery

The current TestZone gallery is on the east side of the driving ring. The sales hall opens into three wide rooms for the workbenches, safe deposits and smaller displays. The player closed it on 27 December 2026, after the floor light and the walls were corrected. The [first concept](concept.png) and the [prompt](prompt.txt) establish the materials, ironwork and jewellery for both scales. The first 90 m² building was a study and is not kept here. The [surface and construction checks](CONTROL.md) record the work on both versions. See the [goods sheet](Goods/HANDOFF.md) for the four jewellery designs and the upholstered bust.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Pryors.ps1 Live -TestZone -LegendaryJeweller
```

This private launch puts the player on the paved approach. The default start stays where it was. A stair across the existing perimeter at (14950, −3340) cm also leads from the driving ring. All coordinates here are relative to the test block. The shop centre is (18000, −5500) and the front faces +Y. Take key 142 from the stand to the left of the door and use it at the centre entrance. The key stays with the player. The purple key cannot open this door.

| Location | Action | Stock |
|---|---|---|
| Eight street windows | Reach the merchandise from inside | 24 individual pickups |
| Eight wall cabinets | Aim at the object on either shelf and press Use | 48 individual pickups |
| Eight freestanding islands | Lift the five pieces from the central risers and end boards | 40 individual pickups |
| Two workbenches | Pick up the contents of the three pads | 6 individual pickups |
| Eleven open wall cabinets | Aim at the object on either shelf and press Use | 66 individual pickups |
| Shelf over each workbench | Reach over the bench and press Use | 6 individual pickups |
| Sixteen hall cases and six private cases | Hold Use on the glass, then transfer the contents | 88 displayed items in sets of four |
| Six large and two small safes | Use the regular safe interaction | Gold, old coins, rings, diamonds and cash |

Each open display item has a server-owned pickup. Its mesh disappears only on success. With the glass cases, the visible set gives way to the normal inventory reveal when opened. Existing item icons represent each inventory kind. The dial, stone and mount can differ from the physical variant. The wooden fittings, supports and lighting stay fixed. Empty displays and safes stay empty during the visit. To reset the display, all players need to leave the building and move over 20 metres away from the piece.

## Sources and layout

The shop is original PRYORS work. The old Porto and Gaia shopfront vocabulary is carried by arched granite surrounds, wrought iron fanlights, a tiled hip roof and a dark letter board. The enlarged site retains the walnut, brass and green velvet of the approved [counter](../Interiors/JewelryCounter/final/concept.png). The drawing serves as a modelling reference only.

`hall.py` calls the primitives in `shop.py` to build the 36 × 25 m shell in centimetres. The entrance is 200 × 288 cm, each rear opening 356 cm wide and the ceiling 456 cm above the site datum. The 79 solid boxes cover the building, side shelves, wall cabinets, columns, benches, plinths and sealed window fronts. `CABINETS` in `hall.py` and `Cabinets` in `PryorsLegendaryJeweller.inl` hold the same eleven rows. The test compares them. Cases, safes, displays, signs and the door are added in the game. The gallery mesh uses a regular static component for the glass. The layout has 30,986, 28,586 and 16,582 triangles in the three detail levels.

Use the packed Blender 4.5 scene `LegendaryGallery.blend` for inspection. Run `build.py` in background Blender to regenerate the three `SM_LegendaryGallery` GLBs. The geometry is shared with the UE 5.9 importer. The Blender comparison uses the Dock 07 stone and Town concrete. Unreal uses the existing town granite, plaster, trim and tile instances with SteelProps, shop glass and warm opal lamp materials. See the [shared library](../../Shared/Materials/README.md).

## Reproduction

Run `import_shop.py` in the shared RunTest queue with the UE 5.9 editor's ExecutePythonScript option and `-NullRHI`. It writes only `SM_LegendaryHall` under `/Game/Pryors/Environments/LegendaryJeweller`. Confirm seven material slots, three levels and 79 collision boxes. Use the [goods procedure](Goods/HANDOFF.md) with `-RenderOffscreen` for the shared jewellery material, then verify the five mesh packages and the three texture maps. The additional stock uses existing project models listed in `PryorsJewellerStock.h`. The real cases and safes are listed in `LegendaryGalleryPlan.inl`.

```powershell
python -B Tests/testzone_legendary_jeweller.py
python -B Tests/testzone_town.py
python -B Tests/town_loot.py
python -B Tests/languages.py
python Tools/RunTest.py -n 1 -- Tests/testzone_legendary_jeweller.py --game
```

The last test needs a matching Development build and both imports. It saves the street, hall, nearest case, reverse angle, workbench, window and inventory under `output/legendary-jeweller`. Only the test supplies a wrong key, moves between checkpoints and exits on its own. It checks a clear standing position and server reach for each exposed item. Four input and transfer checks cover the windows, shelves, islands and benches. One additional transfer uses the regular glass interaction and loot grid. The test checks the number and stock of the eight safes.
