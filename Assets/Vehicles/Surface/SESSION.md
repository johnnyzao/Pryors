# Brief for one car session

The player approved the textured Lambo on 22 December 2026 and ordered the same for the other nine cars, one session per car, with the colours white, black, grey, midnight blue and red. Performance is a requirement and no bug already fixed may come back. Answer in pt-PT.

Read first: `CLAUDE.md`, `Assets/Vehicles/Surface/README.md`, `cars/lambo.json`, `dress.py`, and the README of your car in `Assets/Vehicles/<Car>`. The skill `pryors-vehicles` has the checks for bodies.

**22 December 2026, order of the player: do not open the game. Build only, the player opens it later.** Skip steps 6 and 7 until the player lifts this, and list what was not seen or measured.

## Do

1. Before changing anything, run the car's geometry test (`python -B Tests/<car>_uv.py`) and `.agents/skills/pryors-vehicles/scripts/look_for_holes.py <car>`. Keep the output.
2. Copy all levels of the car, main and `Bay`, from `Content/Pryors/Fleet` to `Assets/Vehicles/<Car>/Plain`. Compare them with `git show HEAD:` so the undressed source is the accepted car.
3. Write `cars/<car>.json`. Choose the finish of each slot by looking at where it is on this car (render or capture it), not by copying the Lambo: the same grey can be a seat here and a grille there. If one slot holds two different things, say so in the report instead of splitting geometry. There is no `atlas`: only the Lambo has it.
4. Dress first to `output/<car>-dressed` with `--out`, check the hole detector on it, then install with `dress.py <car>` and run `--check`.
5. Make `Tests/<car>_uv.py` (default `--fleet`) and `Tools/Atelier/CarBody/cars/<car>/fit.py` read the undressed folder, and have the test also run `dress.py <car> --check`, as `Tests/lambo_uv.py` does.
6. In the game, through the queue: `python Tools/RunTest.py -n 1 -- Tests/CarSurface.ps1 -Car <car> -Coat N` for the five colours, and `-Worn`. The doors of your car are covered by `Tests/Auroch.ps1 -Car <car>` in the modes Panels, Drive and Sides. `-Doors` only opens the Lambo. Look at every picture: paint must cover the body and nothing else, no part may change colour with the coat by mistake, and the interior, lights, wheels, tyres and glass must look right. Also run `Tests/Auroch.ps1` for your car if its modes apply, with the far view: all levels must match in colour.
7. Measure with `python Tools/RunTest.py -n 4 -- Tests/CarSurface.ps1 -Car <car> -Compare` (draw calls and GPU time, undressed and dressed, twice). These cars already merged their flat colours, so expect a tie. If the GPU time gets worse in both pairs, uninstall and report it.
8. Add a short section to the README of your car: finishes, checks and measurement. Finish with one picture of the car in the five colours and an honest list of what was not tested.

## Limits

- Touch only your car: its `Plain` folder, its `cars/<car>.json`, its `.fvc` files, its test, its `fit.py` and its README. Other sessions are working in this same folder.
- Do not change `dress.py`, `surface.py`, `material.py`, `Tests/CarSurface.ps1`, `Tests/auroch_uv.py` (unless your car is the Auroch), any C++ or the shared texture. If you need a change there, describe it in your report: the session that made the system applies it once for everyone.
- No build is needed. If something else makes you build, follow `Tools/Bulk.py` and `CLAUDE.md`.
- Do not change geometry, names, engine sounds or driving. No paid generation. No commits, the player has not asked for them.
- Never stop an Unreal you did not start. If the queue is long, wait in the background.
