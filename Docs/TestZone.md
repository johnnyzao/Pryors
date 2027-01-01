# TestZone town

The TestZone is a small town in the space it always had. Everything that can be tried in the cities can be tried here, and its furniture and street pieces are made to be reused there.

## What is where

Coordinates are centimetres from `FPryorsBlock::Origin`; +X points at the new city, and in the shooting range at the targets.

| Area | Contents |
|---|---|
| Electronics | Closed by the player on 27 December 2026. Beyond the south guard wall, centred at (0, -12100), with steps from the ring road. The 600 m2 shop opens onto the avenue and the rear alley. Aim at any product on open display and press E to take that one. The two tall glass cases and the till use the usual search. The upper floors and separate residential entrance are exterior scenery. See [the review source](../Assets/Environments/Electronics/README.md). |
| Entrance | GUN SHOP, CAR DEALER with a car on a turntable, and the drive-in WORKSHOP beside it, with the lift, benches and tools of the neighbourhood garage. The workshop is only decoration |
| Shooting range | Beside the GUN SHOP and walled on three sides: two covered benches, ground lines at 10, 25 and 40 m, the twelve bots between them and the seven boards in front of the wall at the end. The key that goes to the targets lands at its benches |
| [Purple key jeweller](../Assets/Environments/PurpleJeweller/README.md) (under review) | Cross the steps at (0, 9750) and face +Y. The gallery is centred at (0, 13200). Press **E** at the double door with the purple key. Hold **E** at glass cases and storage furniture. Aim and press **E** at each loose piece on the window plinths, wall shelves and benches. |
| [Legendary key jeweller](../Assets/Environments/LegendaryJeweller/README.md) | East of the driving ring, centred at (18000, -5500). Closed by the player on 27 December 2026. Cross the steps at (14950, -3340). Take the legendary key from the stand to the left of the door and press **E** at the door. Press **E** on any of the 190 loose pieces. Hold **E** at the 22 glass cases and the eight safes. Everything returns after the last visitor leaves. |
| Fight ring | West cobbled apron at (-17000, -2800), opening east. From the entrance walk west along the village street past the crossroads. Cross the driving loop, take the steps over the guard at (-14950, 0) and turn right. The watchmaker occupies the inner square and stays in place. Both staircases and the ring share a single fixed actor. If the plot is blocked the server logs the reason and omits the ring. |
| Village | Four houses, a flat with a roof terrace and outside stairs, the market and the drive-in warehouse. At the back wall of the warehouse, facing the entrance, is the loot test corner: the cash table and the chest of drawers |
| [Market Hall](../Assets/Environments/CornerMarket/README.md) | Closed by the player on 27 December 2026. North-west of the ring at (−10600, 13200). Cross the stairs at (−9000, 9750) and turn left. Point at individual products and press **E**. Hold **E** for tills and cash machines. Use `Live -TestZone -CornerMarket` for a direct arrival. |
| [Village market](../Assets/Environments/CornerMarket/README.md#village-market) | At (−7500, −1100). Enter between the two awnings. Press **E** at either rear shelf. Hold **E** at the till, fridge or cash machine. |
| [Pharmacy](../Assets/Environments/Pharmacy/README.md) | North-east plot beyond the ring, at (10000, 12800). Closed by the player on 27 December 2026. Cross the steps in the low wall at X = 9000. The 810 m² hall has 88 pieces of furniture with loot. Hold **E** at shelves, countertops, glass cases, cabinets, tills, drawers and carts. Use `Live -TestZone -Pharmacy` for a direct arrival. |
| [Collector House](../Assets/Environments/CollectorHouse/README.md) | East of the driving ring, centred at (18800, 3500). Closed by the player on 27 December 2026. Cross the steps at (14950, 600). Take the legendary key from the granite stand to the right of the entrance and press **E** at the door. Press **E** on any of the 228 loose items. Hold **E** at the 30 pieces of furniture. Use `Live -TestZone -CollectorHouse` for a direct arrival. |
| [Purple key house](../Assets/Environments/HouseY/README.md) | North of the driving ring, centred at (5000, 13200). Closed by the player on 27 December 2026. Take the purple key from the letterbox to the left of the door and press **E** at the door. Hold **E** at the 32 pieces of furniture. Use `Live -TestZone -HouseY` for a direct arrival. |
| New city | In front of the delivery bays. An avenue with blocks on both sides and two streets that cross it, JEWELRY (open, with loot) and a square with a garden |
| Homes | East end of the avenue, two copies of the first neighbourhood house and two villas. The player approved whole wall modules on 2026-12-26 (option A). Both front openings are 7.48 m wide and the north plot has a 2.16 m rear opening. |
| Containers | Yard behind the homes, with containers, crates and barriers for close fights |
| North avenue, west block | Closed buildings of both cities along a street with cover, behind the south ramps, with the tower near the village |
| South row | Second street of closed buildings, from the west corner to the link road |
| East quarter | A row of buildings and the long east street |
| North-east street | Three buildings beside the impact walls and one at the corner |

Use `Tools/Pryors.ps1 Live -TestZone -Electronics` to arrive on the avenue facing the shop in a local Development session. Its console command is `Pryors.Electronics`. The usual TestZone entry stays unchanged.

### Selling at the armoured truck

Beside the car dealer, just outside the first delivery bay, walk up to the open side window of the black truck. The receiver and the cargo buyer use the same two public cash tables. No money enters the profile.

| Stop | Local position (cm) | Action |
|---|---|---|
| Service window approach | -2010, -2110 | Sell loot and any carried gear. Electronic and medical valuables pay 50% extra |
| Cargo crate in the village | -7390, 2260 | Pick up special cargo. A new crate appears after 30 seconds |
| Two tables to the right of the window | -2070, -2316 and -1962, -2424 | Deliver special cargo and gold. Pick up banknotes separately |

Press **E** to trade. Click to move one unit. **Ctrl + left click** moves the whole stack to the offer or returns it from the offer. **Esc** cancels the offer. Confirm with **E** or **Enter** to sell immediately. The server checks your position, the items, quantities, prices and the shared tables before taking anything. The payment appears on the tables in the same transaction.

The window accepts the starting kit, equipped weapons, vest, backpack, quick slots, pouch and contents, tools, gold and special cargo. Cash is the payment currency. A shortcut never counts as a second item. If the offer grid fills up, the selected quantity of any extra equipment stays marked in its slot. Unsold pouch contents move into the backpack when you sell the pouch. Make room there first if needed.

Gear generally pays half shop value. Weapons use their fixed model grade. Trial medical supplies use the medic kit rate. Items with no listing or face value use the lockpick rate. This only applies to the TestZone truck, including hosted rooms.

The two tables show a single public payment. A visible bundle represents up to $500 for the first $50,000, then up to $5,000 per additional bundle. The display caps at 420 bundles without changing the amount owed. Press **E** next to the notes to collect up to $50,000 per action. If only one bundle is present, collect it from the table nearest the window. Anyone nearby can take the payment. The table must be clear before another sale completes. If the backpack lacks space, the cash stays on the table. Move cargo into the backpack before delivering it.

Death leaves loose money in a bag. Arrest confiscates loose money. In a room, teams 2 and 4 can arrest a wanted thief from team 1 or 3 with **E**, on foot, in sight and within 2.1 m. Carrying notes makes a thief wanted.

The [seller](../Assets/Shared/Audio/Seller/README.md) has three English lines each for opening the shop, leaving without selling and completing a sale. The server chooses a line for nearby listeners. Opening the inventory alone stays silent. Closing after a successful sale never triggers a farewell. A sale plays the cash sound immediately, even during a greeting. A second payout within 2.5 seconds still pays and plays the cash sound without starting another sale reply.

Run the full kit test with `python Tools/RunTest.py -n 1 -- Tests/field_inventory.py --fence`. Run the room scenarios separately through the Unreal test queue with `python Tools/RunTest.py -n 2 -- Tests/AlphaNet.ps1 -Sales -SellerAudio -KeepShots` and `python Tools/RunTest.py -n 2 -- Tests/AlphaNet.ps1 -Cargo -KeepShots`.

GUN SHOP sells the nine weapons at their fixed rarities and selectable levels, the five calibres and the four grenades, with unlimited balance. **Tab** changes section. The nine weapons also lie on a table, and hang on three wall boards.

The shops exist only in the TestZone. The streets make one circuit around the test areas, and the ramps, run-over lanes, slalom and impact walls keep their open ground, landing included.

The rooms that open wear the upper floors, roof and windows of a city house (`OVER` in the tool). The closed buildings are the real ones of Porto/Gaia and Marina: 16 types, with the same blocks, colours, facade modules and viewing distances. Nobody enters them.

Each type also has a [model with real depth](../Assets/Environments/TownBuildings/README.md): recessed windows, stone, balconies, tiled roofs. It replaces the blocks of its type, collision included, once `Tools/import_town_buildings.py` has made it in Unreal. Until then the blocks stand in, and the relief of the flat with the terrace is absent.

The rooms that open are [dressed](../Assets/Environments/TownInteriors/README.md): wall finishes, floors, kitchens, rugs, stock and warm lamps without shadows, one mesh per room. `Tools/import_town_interiors.py` makes them in Unreal. Streets only have benches, litter bins, dumpsters and lamps. Barriers stay in the yard, as cover, and trees in the square and the plots.

At the kiosk of the car dealer the use key looks at the turntable: the pointer turns the car, the arrows and the bar change car and colour, and the delivered car comes in that colour. A car with skins shows their names over the bar, and picking a colour takes the skin off. Until one is picked there, each car wears the skin chosen in the Collection, the drawn car of a TestZone room included. The shortcut of the car catalogue still works from anywhere. `APryorsTurntable` is local to each machine, so two players can look at different cars.

Walls, roofs, roads and pavements use the shared surfaces of [Town](../Assets/Environments/Shared/Town/README.md) once `Tools/import_town_surfaces.py` has brought them into Unreal, and the plain city colours until then.

## Where it lives

- [PryorsTestTownPlan.inl](../Source/Pryors/Visuals/PryorsTestTownPlan.inl) is the whole layout: ground, rooms, solids, furniture and props, one per line.
- [PryorsTestTownBuildings.inl](../Source/Pryors/Visuals/PryorsTestTownBuildings.inl) holds the building types. `python Tools/build_testzone_buildings.py` takes them out of the city plans. To add one, name it in `TYPES`, run the tool and place it with `TOWN_BUILDING`.
- [PryorsTestTown.cpp](../Source/Pryors/Visuals/PryorsTestTown.cpp) builds it, on the server and on every client.
- `FPryorsBlock::TendTown` spawns the furniture, one piece per frame. Pieces that open ask for the key held down, without tools ([times](Heists.md#opening-times)). An opened piece closes and refills when the player is more than 6 m away, and all of them hold loot, the fridge included. Shelves show five or ten small things, taken all at once ([rules](Heists.md#shelves)). Alpha-Tester rooms get the buildings without this furniture.
- The furniture that opens gives the sets of `PryorsTownLootRules.h`, one after the other on each refill, so every rarity turns up without luck. See [TestZone loot](Heists.md#testzone-loot). `python Tests/town_loot.py` checks the sets and reads the pieces from `PryorsTestTownPlan.inl`: run it after adding or removing a `TOWN_PIECE`.
- `TOWN_MODEL`, `TOWN_WALL` and `TOWN_HOME` place approved models of the neighbourhood as they are: plants and garage pieces, the open wall in whole bays, and the first house. The house reads its walls, roofs, solids and lamps from the plan of the neighbourhood, so a change there reaches both. Its front door stays open and nothing in it can be taken.
- The bots stand on the posts of `FPryorsBlock::Spawn`, repeated in `Tests/TestZone.py`. The boards and the wall behind them are in `PryorsBlockScene.cpp`.
- `TOWN_CASH` places the cash table, which `APryorsPlayerController::CashTick` builds for an administrator playing alone. One press of **E**, standing still, takes everything within reach that fits in the backpack. While the player can take money, the furniture beside it shows no caption, because the key belongs to the table.

`TOWN_PROP` uses `/Game/Pryors/Environments/Interiors/SM_<Asset>` when it has been imported and a plain block of the same size until then, so a finished prop appears without a code change. `TOWN_PIECE` draws a model of the furniture block kit; its final meshes take over once imported, through `PryorsFurnitureMeshes.h`. The seven targets at the end of the range do the same with `SM_RangeTarget`.

To bring in the final look, run `Tools/import_town_surfaces.py` then `Tools/import_town_buildings.py` and `Tools/import_town_interiors.py`, each in a separate editor with `-ExecutePythonScript`. All were run on 2026-12-22. Run them again after changing a surface, `houses.py` or `rooms.py`. On 2026-12-26 a Development run traversed the avenue on foot from the entrance to the homes and used the target shortcut to reach the new range.

## After changing the plan

```
python Tests/testzone_town.py
python Tests/town_loot.py
python Tests/furniture_meshes.py
python Tests/languages.py
python Tools/RunTest.py -n 1 -- Tests/TestZone.py --development
python Tools/RunTest.py -n 1 -- Tests/field_inventory.py --shop
python Tools/RunTest.py -n 1 -- Tests/testzone_furniture.py --development
```

The first checks that nothing overlaps or blocks a door, a street, a desk or a spawn point, with the blocks, the models and the dressing of the rooms. `--draw plan.png` also draws the floor plan. The language check covers the signs. The three Unreal tests cover the menu and range, shop purchases and the warehouse drawer refill respectively.
