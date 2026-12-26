# Installing

Only after the player approves. The pieces and the runtime rules are in [Skins](../../../.agents/skills/pryors-vehicles/references/skins.md) of the vehicles skill. Read it first. Chain every write to the project to `python Tools/Bulk.py edit "task" &&`. If it refuses, wait.

1. First skin of a car: `python -B Tools/Atelier/CarBody/skin.py mesh <car> --layout output/car-skins-<car>/<pasta>-skins/fontes/folha.npz`. The sheet then belongs to the car. Changing it means drawing all its skins again.
2. `skin.py texture <skin> <car> <folder>`, then `Tools/Atelier/CarBody/import_atlas.ps1 skins`.
3. A row at the end of `APryorsCar::Skins()`. The number is replicated: never reorder.
4. `python -B Tests/car_skin.py <car> --sheet output/<name>.png` and look at the picture, near and far. Then the car tests and the build through the project tool.

**Lids and wings.** Parts called `Bay.<part>` in the layout, such as the rear lid and the wing of the Lambo, get their own `<car>Bay.fvs`. `skin.py mesh` writes it by itself and the game reads it when it exists. In the game files the roof, the mirrors and the wing are already in the `paint` slot. The sheet count of the full car, with the bay, must equal the drawn faces printed at the end.

**Who wears it.** Breakout is on the first car of every player, through `StarterSkin`. With its row in `Skins()`, any other skin appears by itself at the TestZone car dealer. Each car keeps the one it wears (`UPryorsConnection::CarSkin`, saved by asset name on the machine). The dealer lists every installed skin, so do not add the row before the player approves the drawing. The menu STORE sells none: ask the player before selling one.

Do not touch collisions, damage, springs, sounds or saved coat numbers. A car without a skin must load nothing new.

Archive what drew the skin in `Assets/Vehicles/<Car>/Skins/` beside the texture only if the player asks for it: `output/` is not in the repository. Follow the current order about opening the game, and say what stayed unseen.
