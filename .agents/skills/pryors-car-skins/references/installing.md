# Installing

Only after the player approves. The pieces and the runtime rules are in [Skins](../../pryors-vehicles/references/skins.md) of the vehicles skill. Read it first. Chain every write to the project to `python Tools/Bulk.py edit "task" &&`. If it refuses, wait.

1. First skin of a car: `python -B Tools/Atelier/CarBody/skin.py mesh <car> --layout output/car-skins-<car>/<pasta>-skins/fontes/folha.npz`. The sheet then belongs to the car. Changing it means drawing all its skins again.
2. `skin.py texture <skin> <car> <folder>`, then `Tools/Atelier/CarBody/import_atlas.ps1 skins`.
3. A row at the end of `APryorsCar::Skins()`. The number is replicated: never reorder.
4. `python -B Tests/car_skin.py <car> --sheet output/<name>.png` and look at the picture, near and far. Then the car tests and the build through the project tool.

**Lids and wings.** Parts called `Bay.<part>` in the layout, such as the rear lid and the wing of the Lambo, get their own `<car>Bay.fvs`. `skin.py mesh` writes it by itself and the game reads it when it exists. In the game files the roof, the mirrors and the wing are already in the `paint` slot. The sheet count of the full car, with the bay, must equal the drawn faces printed at the end.

**Who wears it.** The starter wears ordinary paint. The PRYORS Bundle reserves the Mulligan finish (stable key `breakout`) and the Sturm adaptation (`pryorssturm`). Both the Collection and the TestZone dealer filter installed finishes through `PryorsSC::WearableSkin`. A saved asset name is only a preference. Preserve the entitlement checks and do not install a new drawing before the player approves it.

Do not touch collisions, damage, springs, sounds or saved coat numbers. A car without a skin must load nothing new.

Archive what drew the skin in `Assets/Vehicles/<Car>/Skins/` beside the texture only if the player asks for it: `output/` is not in the repository. Follow the current order about opening the game, and say what stayed unseen.
