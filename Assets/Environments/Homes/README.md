# Home rooms

Kitchen and living room of the raidable house (residents, phases 1 to 3). Style and models approved by the player on 25 December 2026 on the pages of the interiors study; the look in the game is not approved yet. Game code: `Source/Pryors/Visuals/PryorsHomeRooms.cpp`. Content: `/Game/Pryors/Environments/Homes/`.

## Build

1. `python -B collect.py [blender.exe]` copies the models, sheets, light pictures and placement from `output/bairro/interiores/cozinha` (read only) and writes the FBX with `.agents/skills/pryors-decor/scripts/export_prop.py`.
2. `import_home.py` through `Tools/RunTest.py`, as its header says.
3. Test `Pryors.Home.Rooms`. With `-HomeShot -NoTextureStreaming` and without `-nullrhi` it writes pictures from the views of the pages to `output/home-rooms/`.

`placement.json` is the copy of `cena.json` and `cena_sala.json`. The table in `PryorsHomeRooms.cpp` was made from it: change both together.

## What the game does differently from the pages

- The room stands 2 cm inside the walls and 4.2 cm above the plot, because the house has its own coat and floor slab there.
- The fridge and the sofa are the approved models the house already draws.
- One weak lamp a room, shared by people and weapons. The baked light does not change between day and night, and the window always shows daylight.
- Only the furniture that blocked before blocks now: run, island, table, the larder in the place of the second fridge, cabinet, dining table and sideboard. The second larder, armchairs, chairs, stools and low table can be walked through.

## Not drawn

The house of the owner of the street: its kitchen and living room have other plans.
## Full residential layouts (December 2026)

The room-only pipeline above remains for legacy layouts. The new street uses First, Second, Third, Fourth, Ranch and Brick in this directory. The corresponding data lives in `Source/Pryors/Visuals/PryorsNeighbourhoodHomes.h` and its included layout files. The console variable `Pryors.NewHomes` is read when My Base is built. Set it to 0 for the previous layouts or 1 for the new set. Keep both sets of packages.

| Save ID | K selection | Building | Guard and security tier |
| --- | --- | --- | --- |
| 1 | 0 | First | 1 |
| 2 | 1 | Second | 2 |
| 3 | 2 | Third | 3 |
| 4 | 3 | Ranch | Owner |
| 5 | 4 | Fourth | 3 |
| None | 5 | Brick | Owner |

The fourth upgrade follows the third in offline practice. The provisional price matches the third. The fourth tab reuses the third management diagram. Brick is a selectable owner layout for testing. Use the complete selection to detect a layout change even when two buildings share a guard tier. Only persist doors of the purchased layout.

Use `Tests/neighbourhood.py` for the plot, doors and access routes, `Tests/residence_assets.py` for the middle three exports and the Unreal automation group `Pryors.Home` for profiles, purchases and asset loading. Run the separate Home Kit scenario with its own profile through RunTest. The in-game appearance of all six layouts awaits player review.
