# TestZone town

The TestZone is a small town in the space it always had. Everything that can be tried in the cities can be tried here, and its furniture and street pieces are made to be reused there.

## What is where

Coordinates are centimetres from `FPryorsBlock::Origin`; +X points at the new city, and in the shooting range at the targets.

| Area | Contents |
|---|---|
| Entrance | GUN SHOP, CAR DEALER with a car on a turntable, and the drive-in WORKSHOP beside it, with the lift, benches and tools of the neighbourhood garage. The workshop is only decoration |
| Shooting range | Beside the GUN SHOP and walled on three sides: two covered benches, ground lines at 10, 25 and 40 m, the twelve bots between them and the seven boards in front of the wall at the end. The key that goes to the targets lands at its benches |
| Village | Four houses, a flat with a roof terrace and outside stairs, the market and the drive-in warehouse. At the back wall of the warehouse, facing the entrance, is the loot test corner: the cash table and the chest of drawers |
| New city | In front of the delivery bays. An avenue with blocks on both sides and two streets that cross it, PHARMACY and JEWELRY (both open, with loot), and a square with a garden |
| Homes | East end of the avenue, two copies of the first neighbourhood house and two villas. The player approved whole wall modules on 2026-12-26 (option A). Both front openings are 7.48 m wide and the north plot has a 2.16 m rear opening. |
| Containers | Yard behind the homes, with containers, crates and barriers for close fights |
| North avenue, west block | Closed buildings of both cities along a street with cover, behind the south ramps, with the tower near the village |
| South row | Second street of closed buildings, from the west corner to the link road |
| East quarter | A row of buildings and the long east street |
| North-east street | Three buildings beside the impact walls and one at the corner |

GUN SHOP sells the nine weapons at every rarity each one allows, the five calibres and the four grenades, with unlimited balance. **Tab** changes section and **R** changes the rarity (**Shift+R** goes back). The nine weapons also lie on a table, and hang on three wall boards.

The shops exist only in the TestZone. The streets make one circuit around the test areas, and the ramps, run-over lanes, slalom and impact walls keep their open ground, landing included.

The rooms that open wear the upper floors, roof and windows of a city house (`OVER` in the tool). The closed buildings are the real ones of Porto/Gaia and Marina: 16 types, with the same blocks, colours, facade modules and viewing distances. Nobody enters them.

Each type also has a [model with real depth](../Assets/Environments/TownBuildings/README.md): recessed windows, stone, balconies, tiled roofs. It replaces the blocks of its type, collision included, once `Tools/import_town_buildings.py` has made it in Unreal. Until then the blocks stand in, and the relief of the flat with the terrace is absent.

The rooms that open are [dressed](../Assets/Environments/TownInteriors/README.md): wall finishes, floors, kitchens, rugs, stock and warm lamps without shadows, one mesh per room. `Tools/import_town_interiors.py` makes them in Unreal. Streets only have benches, litter bins, dumpsters and lamps. Barriers stay in the yard, as cover, and trees in the square and the plots.

At the kiosk of the car dealer the use key looks at the turntable: the pointer turns the car, the arrows and the bar change car and colour, and the delivered car comes in that colour. A car with skins shows their names over the bar, and picking a colour takes the skin off. Until one is picked there, each car comes with the skin it wears, the drawn car of a TestZone room included. The shortcut of the car catalogue still works from anywhere. `APryorsTurntable` is local to each machine, so two players can look at different cars.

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
