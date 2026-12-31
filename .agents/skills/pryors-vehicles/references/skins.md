# Skins

To design and draw one, start from [pryors-car-skins](../../pryors-car-skins/SKILL.md). This page is how it lives in the game.

A skin is one drawing over a finished light car. The first is PRYORS on the Tartan Mulligan (stable asset key `breakout`). A plain car loads nothing of it.

| Piece | Where |
| --- | --- |
| Place of every corner on the sheet, four levels | `Content/Pryors/Fleet/<car>.fvs`, beside the unchanged `.fvc`. `<car>Bay.fvs` too when the lid or the wing is drawn on |
| Layout of the sheet, shared by all skins of the car | `Assets/Vehicles/<Car>/Skins/layout.npz` |
| Colour with the finish in alpha, up to 2048 | `Assets/Vehicles/<Car>/Skins/T_Skin_<skin>.png` |
| Trim and cabin colours | `Assets/Vehicles/<Car>/Skins/<skin>.json` |
| Material | `M_CarSkin`, one `MI_Skin_<skin>` each |
| In the game | `APryorsCar::Skins()` and `SetSkin`. The number is replicated: add at the end, never reorder |

1. `python -B Tools/Atelier/CarBody/skin.py mesh <car>`, again after any change to the mesh of that car. `--layout` only for a car without one.
2. `python -B Tools/Atelier/CarBody/skin.py texture <skin> <car> <folder>`.
3. `Tools/Atelier/CarBody/import_atlas.ps1 skins`, with the environment variable `PRYORS_SKIN_FILTER` set to the names of the new skins. Without it every skin of every car is written again.
4. A row in `Skins()`, then build.
5. `python -B Tests/car_skin.py <car> --sheet output/<name>.png` and look at the picture, near and far.

- Finish in alpha: 0 steel, .3 wet, 1 matt. Between steel and wall the filter passes by wet paint, never by matt metal.
- A skin covers the coat but keeps its number, so nothing saved changes.
- Doors, dents and worn tyres carry the second UV with them. Any new code that copies a car mesh has to copy `SkinUVs` too.
- Each car wears the eligible finish picked in the Collection (`UPryorsConnection::CarSkin`). The starter has ordinary paint. Check `PryorsSC::WearableSkin` at selection and delivery. Keep the PRYORS finish exclusive to the bundle. Cars of the street stay plain. The police cars always wear their livery: `SkinAsset` gives it when no other skin fits.
- `SetSkin` refuses a skin of another model, and `SelectFleetCar` takes it off: always set the skin after choosing the model.
