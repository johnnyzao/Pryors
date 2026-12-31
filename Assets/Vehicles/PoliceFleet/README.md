# Police fleet source archive

Body concepts approved 29 December 2026. Patrol and Lieutenant use sheet V2 from Nano Banana 3 (JPEG originals converted to PNG). Captain uses sheet V3 from GPT Image. The clean white surfaces have no intentional damage. These are source references only. Commercial redistribution terms have not been verified.

Tripo Studio H3.5 HD with geometry and texture. Three views per body, using the top 50.5 percent of each sheet as the left side and the two lower halves as front and rear. Right side inferred. Each generation cost 60 credits, total 180. No paid post-processing authorised.

- [Patrol](https://studio.tripo3d.ai/pt/workspace/generate/60b97749-3ce0-43ee-b4b4-395cb364a468)
- [Lieutenant](https://studio.tripo3d.ai/pt/workspace/generate/7272072c-2276-47d7-ad85-c02ceae219a6)
- [Captain](https://studio.tripo3d.ai/pt/workspace/generate/dc9d5815-89cf-4af2-b3cd-bec699243997)

HD originals in GLB 2.0, exported at native Tripo scale with current 2K textures. The originals are measurement sources. Unreal loads the fitted bodies under Content/Pryors/Fleet.

| Body | Bytes | Triangles | Embedded images | SHA-256 |
|---|---:|---:|---:|---|
| Patrol | 27734168 | 773204 | 3 | f89a30558f18cf5adcd2309f0841c08c3efd5a388954485018ea86475cc80a3f |
| Lieutenant | 34367040 | 1002984 | 3 | 0168007fb2d41ae2b26d79091ceddb909442adb5af51f9b6c9753a30cc850bc9 |
| Captain | 31436384 | 881024 | 3 | 3a324fa35fe512f9b2146ad31ac6bc622fcf8f2ca71c27e28dd171f5a2d3fbc9 |

## Game bodies

| Role | Model | ID | Source |
|---|---|---:|---|
| Patrol and Sergeant | Karsen Scout | 19 | [Patrol](Patrol/Concept.png) |
| Lieutenant | Adler Blitz | 20 | [Lieutenant](Lieutenant/Concept.png) |
| Captain | Stahl Vektor | 21 | [Captain](Captain/Concept.png) |

## White body rebuild

The player rejected the earlier conversions and service skins. Only the [livery](Livery.png) and [rear](Rear.png) references were kept. Keep physics, audio, garage IDs, police roles and wheel pivots unchanged.

Each body uses its own original GLB. The four measuring sheets, panel curves, windows and wheel positions come from that file. The wheel faces, lamps, grille and original white body details are transferred from its UVs. Cabin components and the steering wheel use the shared cabin tools. The game car mirrors the measured side. A fixed outer surface carries the opening panels, mirrored doors with mirrors, independent wheels, bonnet and rear lid. The Scout and Vektor open with the rear glass. The Blitz has a separate boot.

### Rebuild

From the project root, substitute one of `karsen`, `adler` and `stahl` for CAR.

1. Run `python -B Tools/Atelier/CarBody/build.py CAR --measure`. This checks the source hash, regenerates the projection charts and four depth sheets, fits the shell, assembles moving parts and produces the full bodies in `output/CAR-body/carfleet`. Subsequent builds can reuse the measurements.
2. Run `python -B Tools/Atelier/CarBody/police_game.py CAR`. The output is staged under `output/fleet-hd/CAR-body/carfleet` for the game and `output/fleet-hd/CAR` for the Plain and Atlas directories. The light levels share panel UVs and hinges, with separately generated wheels. The general installer does not perform this conversion.
3. Inspect the final game geometry with the vehicle skill’s hole detector using the staged fleet folder. Check every finding up close, the seams, arcs, glass surrounds and lamp positions. Run `python -B Tests/police_fleet.py output/fleet-hd` for all three stages.
4. After the checks, copy the eight game files per car into `Content/Pryors/Fleet` and the Plain files and atlas into their respective vehicle folders. Export with `blender -b --factory-startup -P Tools/Atelier/CarBody/police_export.py -- CAR Content/Pryors/Fleet`. Import each atlas with the queued `import_atlas.ps1` command.
5. Check the installed files with the same hole detector, `Tests/police_fleet.py` and `Tests/car_light.py CAR`. Review the complete white vehicles in Unreal before any service paint work.

### Karsen Scout, second build

On 30 December 2026 the player circled torn headlamps, a double grille frame, doubled door joints, ghost handles and a broken boot corner on the Scout. It was built again with the method of the accepted cars, and `police_game.py` is no longer used for it:

1. `python -B Tools/Atelier/CarBody/build.py karsen` draws the body from the same measurements. The seams, lamps, handles, mirrors, grille and wheels are now drawn in `cars/karsen`, and nothing of the source texture is transferred.
2. Copy `output/karsen-body/carfleet` to `Assets/Vehicles/Karsen/Plain` and run `far.py karsen --fleet Assets/Vehicles/Karsen/Plain`.
3. `python -B Tools/Atelier/CarBody/game_car.py karsen --install`, then `import_atlas.ps1 karsen`.

The Blitz (`adler`) and the Vektor (`stahl`) follow the same steps, so `police_game.py` is no longer used for any of the three. Their far levels also keep the door, bonnet and lid lines closed (`FAR_SHUT`) and the roof lining under the roof (`FAR_ROOF`), and their cabin floor reaches the sill (`Tests/car_floor.py`). The Scout was approved before these fixes and received them, with the shorter mirror casing, later the same day. Its painted body in the closest level is unchanged, the mirrors apart. Three small marks followed (`settle` in `cars/karsen/look.py`): the shadow beside the rear door line, the dented light on the cowl and three gaps in the rear lining that showed white paint through the rear glass.

### Service livery

On 30 December 2026 the player asked for the livery of the [side](Livery.png) and [rear](Rear.png) references. Each car has one drawn skin, `policekarsen`, `policeadler` and `policestahl`, in `Assets/Vehicles/<Car>/Skins`, installed as described in the [vehicle skins](../../../.agents/skills/pryors-vehicles/references/skins.md). Import them with `PRYORS_SKIN_FILTER` set to the three names: without it `import_atlas.ps1 skins` writes the skins of every car again.

- Bonnet: POLICE above four slanted blocks. Front bumper: low blocks at both ends.
- Front door: POLICE above four blocks. Rear door: two wide bands from the sill to the window line. The handles stay white.
- Rear: POLICE above the plate, the unit number under the right lamp (214, 327 and 481) and three blocks on each side leaning to the centre.
- The wheels, trim and cabin keep the look of the white car.

The livery belongs to the model: `APryorsCar::SkinAsset` gives it to every police car, whoever creates it. The plate characters of the references are not part of the skin and do not exist in the game.

### White geometry checks

The counts include the body, running gear, lamps and bay. Each variant keeps the same 16 pivots. The outer door skins, quarter panels and roof follow the individual source. The Vektor uses a single rear pane across the top and rear projection charts. The lower edges of the Scout and Blitz fold inward to the floor and wheelhouse liners.

| Car | Close | LOD1 | LOD2 | LOD3 |
|---|---:|---:|---:|---:|
| Karsen Scout | 41978 | 25537 | 12562 | 8960 |
| Adler Blitz | 41961 | 26621 | 12747 | 8823 |
| Stahl Vektor | 41901 | 27666 | 12528 | 8583 |

All three staged and installed bodies passed the four-level geometry, 2K atlas, hinge, wheel orientation, skirt clearance and glass checks. The 25-view detector reported zero holes and zero unexplained specks after inspection of the documented lamp and window candidates. The shared atlas also covers unpaintable cabin linings. Small groups in that slot were checked against the alpha mask. The two folded Blitz rear door edges touch their own panel to within 0.006 cm across the quantisation boundary.

### Validation

The original Tripo licence and the redistribution rights of the reference sheets have not been independently verified. The main project contains the three white bodies and their three 2K atlas channels per car. Unreal Development used the shared Content folder in reserved copy 2. Camera checks covered both sides, close and distant views, open and closed panels, intact and broken glass and steering in both directions. The diagnostic colour override replaces the entire atlas material. The separate workshop check uses the normal coat parameter to test the paint mask.

The Scout and Vektor centre pillars follow the measured profile. The fixed Vektor quarter glass clears the rear door cut. The Blitz retains its complete dark surround across the centre of the rear glass. A regression test checks the trim swatch on either side of the centre line.

The interiors are simplified. The steering captures completed, but the separate steering fit diagnostic failed for all three cars at centre and both steering limits. Hand vertices enter the rim by 1.50 to 1.89 cm (tolerance 1.2 cm). The angle error was zero. This exterior review does not certify the driving pose. No handling changes were applied.

## Roof light bar

[LightBar](LightBar/) holds one bar for the three cars: 88 × 25 × 9 cm, 416 / 176 / 72 triangles, one 1024 sheet. `sheet.py` draws the textures, `build.py` makes the levels, the `.blend` and the `.glb`, and `import_unreal.py` brings them to `/Game/Pryors/Art/Vehicles/PoliceFleet`. The reflectors, light sources, joints and screws are in the sheet.

The bar is a part of its own, placed by `PoliceLightBar` in `PryorsPlayableFleet.cpp`, so the approved bodies and drawings stay as they were. It has no collision.

The driver turns the lights and the siren on and off together with one press of **F** (Police siren in the settings, any key). The server keeps the state in `bSiren`, so every player sees and hears the same, and both stop when the driver leaves. The material of the bar flashes by itself: each half twice, in turn, with the middle between them. The sound is `TF_PoliceSiren`, a loop on the roof heard up to 200 m, started in `VehicleActionAudio.cpp`. `-InspectSiren` lights every bar for pictures and `Tests/lot_four_vehicles.py` checks key, network and sound with two players.

## Engines

Since 30 December 2026 each car has its own engine, asked for by the player: Karsen Scout a 2.0 turbo four, Adler Blitz a 3.0 turbo straight six and Stahl Vektor a 4.0 twin-turbo V8. Sources and settings are in `Assets/Vehicles/Audio/Engines/Sources/{karsen,adler,stahl}`. The ignition times are in [Vehicles.md](../../../Docs/Identity/Vehicles.md). `Tests/car_level.py --model 19`, `20` and `21` measure the level from the seat. Doors, boot, horn, tyres, skid and crashes are the shared, approved sounds.
