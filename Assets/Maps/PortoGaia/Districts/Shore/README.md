# Porto outer shore

This is an isolated source module for the coordinator. No map save, general rebuild, C++ change, HUD change or overwrite of a production package is part of placement. Original root level SHA-256 `2f73291db570e6ae11826e1a11d1239aa56dffbed506068e5a9a0ac8b5540988`. Original ground package SHA-256 `0e056014891043a1e14bc15c79c6240fd6549cf0b79403332e7cfde1b3479b72`. The two independent actors for streets and footways stay untouched.

## Combined test

With the coordinator's map loaded in Development, disable asynchronous static mesh compilation and call the following in the editor.

```python
import importlib.util
spec = importlib.util.spec_from_file_location('coast_rim', str(ROOT/'Assets/Maps/PortoGaia/Districts/Shore/coast_rim.py'))
coast_rim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coast_rim)
expected = coast_rim.place(ue)
# The coordinator saves and reopens the rehearsal level here.
assert coast_rim.verify(world) == expected
```

The installer builds one immutable revision at `/Game/Pryors/Art/PortoGaia/CoastRim/R41e2ab8704999b/SM_RiverGround0`. It changes the mesh reference of the original RiverGround0 actor, giving it complex-as-simple collision and BlockAll, and refits the two existing PortoCoast planting groups in place. All three retain FozWorld and receive PortoCoastRim. Verification reads the three actors, four ground slots, streets, 146 plant transforms and 97 paired floor traces. Run porto25.verify(world), the four stadium approaches, both beach approaches and all six bridge departures in the combined game. Check street shadows, vegetation contacts, crossing into swimming, the underside of both tall bridges and any routes against the other sessions' content.

## Paper II

`banks.json` contains two closed world XY rings, north then south, in metres. `paper_ii.json` already projects the same 666 + 650 coordinates through (1020 + Y, 782 − X). The first vertex repeats at the end of each. Use the existing four identical bank paths on the plate and replace their common geometry in memory before rendering. Keep the four fills and strokes, the exit lines, roads, squares and lots. Do not modify the source plate. Straight chord simplification tolerance is 12 cm. `shorelines.json` contains raw water-plane segments including zero-length tangencies and stops at exposed edges. Use the closed rings for the map.

## Ocean

`T_ShoreRim.png` is a separate 4096² linear mask. Import as TC_MASKS with sRGB off. Red and blue contain this revision's 6 m proximity, green is the original Marina channel. Maintain the existing ocean level −5 cm, coordinates, shader and wake system. The geometry module does not replace the water material. The runtime currently replaces only an M_wave sheet with the hard-coded M_Water, and chooses the blue channel by looking up the original ground package. A separate mesh can leave this lookup empty. For a standard game rehearsal, the coordinator can set the Coast texture on the runtime water MID when the PortoCoastRim tag is present, leaving all other maps alone. A full update of shared water packages must be coordinated separately. Merely putting the new image next to the mesh will not switch the runtime material.

The coordinator can call `coast_water.prepare_mask(ue)` once from a rendering commandlet with `-AllowCommandletRendering -RenderOffscreen`. Verify with `coast_water.verify_mask(ue)` after reload. The mask is imported as `/Game/Pryors/Art/PortoGaia/CoastRim/T_ShoreRim.T_ShoreRim`. This alone does not affect the active water. The following is an integration note for the owner of the runtime, immediately after the current Beach scalar assignment. Only a tagged bank should opt in. Include Engine/Texture2D.h and Engine/StaticMeshActor.h. Check cooking of the isolated texture and log a missing asset. Never suppress the M_wave lookup by assigning a material instance directly to the sheet. That would disable the runtime wakes.

```cpp
if (PryorsMaps::IsTwin(&World))
{
    for (TActorIterator<AStaticMeshActor> Bank(&World); Bank; ++Bank)
    {
        if (!Bank->ActorHasTag(TEXT("PortoCoastRim"))) continue;
        if (UTexture2D* Mask = LoadObject<UTexture2D>(nullptr,
            TEXT("/Game/Pryors/Art/PortoGaia/CoastRim/T_ShoreRim.T_ShoreRim")))
        {
            Surface->SetTextureParameterValue(TEXT("Coast"), Mask);
        }
        break;
    }
}
```

In the game, verify `Pryors.TestWater`, one 5 km water sheet at −5 cm, no foam across the old dry shore, foam on new coastal contacts, and ripples from both players passing through shallow water. Neither the central run nor these checks are performed by this source module.

## Rebuild

Use desktop Python 3.13 with NumPy, SciPy, Shapely 2, Pillow and OpenCV, with the project checkout as the working directory. The generator creates an independent directory under `output/`, writes a new survey and comparison profiles there, and compares all five generated files with this revision byte for byte. It never writes to the editor or changes this directory. Use the same numerical libraries and production terrain inputs for a reproducibility check. The second command checks the promoted data independently.

```powershell
python -B Assets/Maps/PortoGaia/Districts/Shore/generate.py
python -B Assets/Maps/PortoGaia/Districts/Shore/check.py
```

Keep the survey, anchor checks and the source fingerprints together when choosing a revision. The recipe preserves vertex order at the seams and the parcel face numbers before replacement. Re-run the editor and game checks after changing the ground, coastal actors or the source survey.

## Evidence

Initial offline results in `output/porto-renew-29/coast/` include `profiles.png`, `survey.json`, `contacts.json`, `adapter.json` and the Blender control `Ground.blend`. The terrain drops on the first 20 m north, south, west and east average 2.89°, 2.69°, 1.62° and 1.43°. The fixed pier prevents a uniform shallow descent on the direct Mouzinho axis, whose maximum along the line is 28.59°. The near-pier slopes need an in-game check. The new coast adds about 0.71 km² of walkable projection within the existing chart. The replacement is 51,704 triangles with no overlap into any of the six street batches, and 15.12 cm minimum clearance from the Dragão apron in plan.

The current passes reuse the original River terrain and parcel cuts, street materials Setts and Pad, intertidal Sand and Reef, all 272 local granite shelves and both Pipas V2 planting groups. UV0 remains world XY divided by 4 m. No new surface maps or external assets. The evaluated scene uses the approved Porto coast, street study 06 and fixed Felgueiras pier as controls. Performance, rendering and actual Unreal collisions remain for the central test.
