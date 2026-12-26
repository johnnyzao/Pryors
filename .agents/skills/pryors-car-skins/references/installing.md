# Installing

Only after the player approves. The pieces and the runtime rules are in [Skins](../../pryors-vehicles/references/skins.md) of the vehicles skill. Read it first. Chain every write to the project to `python Tools/Bulk.py edit "task" &&`. If it refuses, wait.

1. First skin of a car: `python -B Tools/Atelier/CarBody/skin.py mesh <car> --layout output/car-skins-<car>/<pasta>-skins/fontes/folha.npz`. The sheet then belongs to the car. Changing it means drawing all its skins again.
2. `skin.py texture <skin> <car> <folder>`, then `Tools/Atelier/CarBody/import_atlas.ps1 skins`.
3. A row at the end of `APryorsCar::Skins()`. The number is replicated: never reorder.
4. `python -B Tests/car_skin.py <car> --sheet output/<name>.png` and look at the picture, near and far. Then the car tests and the build through the project tool.

**What the installer does not cover yet.** Solve both before a car that needs them, and do not install a skin with a missing piece:

- `skin.py` reads `<car>.fvc` and its far levels, never `<car>Bay.fvc`. The rear lid and the wing of the Lambo are there. `PryorsFleetMeshes::LoadSkin` has the same limit.
- `skin.py` only gives a place to faces of the `paint` slot. The roof and mirrors of the Lambo are not `paint`, so they would keep their plain colour although the preview draws them. Check also that `M_CarSkin` does not hide the drawing where the car had no paint.

**Who wears it.** Breakout is on the first car of every player, through `StarterSkin`. A skin for another car has no way to be obtained yet. Install it so that it can be chosen, and ask the player where it should appear instead of deciding.

Do not touch collisions, damage, springs, sounds or saved coat numbers. A car without a skin must load nothing new.

Archive what drew the skin in `Assets/Vehicles/<Car>/Skins/` beside the texture only if the player asks for it: `output/` is not in the repository. Follow the current order about opening the game, and say what stayed unseen.
