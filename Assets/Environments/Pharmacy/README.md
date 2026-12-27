# PRYORS · Pharmacy hall

This is the playable TestZone pharmacy, closed by the player on 27 December 2026. Do not change its look, plan or stock without a new request. It occupies the north-east plot beyond the ring. The centre is (10000, 12800, 0) cm relative to the town origin. Cross the low perimeter wall at X = 9000 on the five metre wide steps. The regular entry stays unchanged. Use `Tools/Pryors.ps1 Live -TestZone -Pharmacy` in Development to start facing the front of the shop in a local session.

## Scope

The 30 m × 27 m footprint is ten times the original 9 m × 9 m footprint. The playable floor has a 4 m ceiling, a 3.60 m clear front door, a central aisle, six islands and two rear storage bays. The upper frontage, roof, wall finishes, mechanical services and night hatch are scenery. The glass entry leaves stay open. The sign reuses the PHARMACY translation.

| Location | Fixtures | Inventory entries at start | Displayed |
| --- | ---: | ---: | ---: |
| Window and island glass cases | 24 | 192 | 192 |
| Open shop shelves | 24 | 320 | 320 |
| Pharmacy cabinets | 20 | 200 | 200 |
| Countertops | 5 | 20 | 20 |
| Cash registers | 5 | 10 | 0 |
| Drawer chests | 4 | 24 | 0 |
| Filing cabinets | 4 | 12 | 0 |
| Nursing carts | 2 | 10 | 0 |
| Total | 88 | 788 | 732 |

The counts are inventory entries. Some entries are stacks. There are 12 item types. The dedicated stock tables in [PryorsDispensary.h](../../../Source/Pryors/Gameplay/Modes/Simulation/PryorsDispensary.h) use the existing inventory models and rules. Each fixture has separate server stock. Shelves and countertops use the sweep interaction. The register has a separate target on the staff side. Cases and cabinets display the inventory items before opening and keep the standard search and transfer interactions. Leaving the area does not restock the shop. A new TestZone world starts a fresh visit.

## Reference and source

The original [street](concepts/Street.png) and [interior](concepts/Interior.png) studies were made with GPT Image. See the [prompts](concepts/prompts.md) and [first study](CONTROL.md). Keep the sober natural light and wear of [home](../../../Docs/Identity/Reference/home.jpg) and the [pharmacy cabinet](../Interiors/PharmacyCabinet/final/concept.png). The reference for the narrow panes set into older stonework was [Farmácia Vitália](https://docomomoiberico.com/pt-pt/edificios/farmacia-vitalia/). The tiled upper storey draws on [Rua de Cândido dos Reis, Gaia](https://moraissoaresarquitectos.pt/projectos/candido-dos-reis-2-2/). The recipes, collision and surfaces of the first 81 m² trial stay in this directory because the hall reuses its materials. Its Blender and GLB files are not in the repository. `export_shop.py` writes them again. The game places the [expanded model](Hall/Pharmacy.blend) only.

[Shell control](Hall/shell/CONTROL.md) and [interior control](Hall/inside/CONTROL.md) document the changes. The [GLB](Hall/Pharmacy.glb) carries the fixed architecture and fittings. [Surface notes](surfaces/README.md) record the shared PBR sources and the surface recipes. The enlarged building reuses the first trial's native material instances. The engine adds all furniture, inventory, the sign and 25 lamps from the [plan](../../../Source/Pryors/Visuals/PharmacyHall.inl). Local Blender metres become Unreal centimetres with X mirrored. The [fixture check](Hall/inside/checks.json) includes the measured mesh bounds and door sweeps.

## Rebuild and validation

Run these commands from the project root. Retain the approved versions before promoting new output. The Blender build writes the exchange files under `output/pharmacy-gaia-02` and the collision and triangle streams under `Hall`.

```powershell
blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/Pharmacy/Hall/inside/check.py
blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/Pharmacy/Hall/build.py
python -B Assets/Environments/Pharmacy/Hall/plan.py
```

Use [Tools/import_pharmacy.py](../../../Tools/import_pharmacy.py) in a queued UnrealEditor-Cmd process with `-ExecutePythonScript` and `-RenderOffscreen`. The importer writes SM_PharmacyHall in the pharmacy content folder. Check the three mesh levels and 15 boxes. The shared Development build is required before the last command.

```powershell
python Tests/languages.py
python Tests/loot_reveal.py
python Tests/town_loot.py
python Tests/testzone_pharmacy_stock.py
python Tests/testzone_pharmacy_route.py
python Tests/testzone_town.py
python Tools/RunTest.py -n 1 -- Tests/testzone_pharmacy.py --development --capture output/pharmacy-gaia-02/qa/play
```

The expanded GLB passed Khronos validation with zero errors and warnings and three informational messages about unused attributes. The 17 mapped surfaces have colour, normal and packed channels. See the run under `output/pharmacy-gaia-02/qa` for the native checks. The game test covers walking in, the eight kinds of fixture and one transfer from a glass case. Two players looting at once and the frame cost of the full shop are not measured. There is no placement in the cities.
