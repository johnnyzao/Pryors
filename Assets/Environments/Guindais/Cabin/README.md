# Guindais funicular cabin

The two cars share seven original meshes. The proportions follow the approved Guindais study and the photographs of the [passing cars](https://commons.wikimedia.org/wiki/File:Oporto_(Portugal)_(23958192671).jpg) and [inclined underframe](https://commons.wikimedia.org/wiki/File:A_cable_car,_Porto,_Portugal.JPG). The model uses a level deck, dark mullions, tubular guards, a folding skirt and low lamps. The roof vent, rails, threshold, recessed door tracks and wheel flanges are modelled separately within their modules.

## Assembly

All pivots coincide with the centre of the finished floor. The FBX exports use the Porto G1 convention of forward −Y and up Z. Blender coordinates are X, −Y, Z relative to Unreal. Use the same rotation for each component. The grade is built into the underframe.

| Module after SM_Guindais | Placement in metres | Material slots in order |
|---|---|---|
| Cabin | 4.80 × 2.80 × 2.65 above the floor | Steel, Frame, Glass, Rubber, Light, Floor |
| DoorLeft | Travel from 0 to −0.83 on X | Steel, Frame, Glass, Rubber |
| DoorRight | Travel from 0 to +0.83 on X | Steel, Frame, Glass, Rubber |
| Bellows | Fixed under the deck | Rubber, Steel |
| Chassis | Fixed under the skirt | Steel, Frame, Light |
| AxleDown | Rail contact at X −1.60 | Steel, Frame |
| AxleUp | Rail contact at X +1.60 | Steel, Frame |

The door faces +Y. The threshold is at Y 1.40 and Z 0. The portal is 1.60 wide and 2.25 high. Both sliding leaves occupy Y 1.32 to 1.37. The inner jambs stop at Y 1.31. The leaf bottoms clear the floor by 20 mm. The runtime owns collision and door travel.

The default track has a 25% grade, 1.40 m gauge and a rail head 1.25 m below the floor at X 0. Each axle has two wheels of radius 0.23 m. The nominal contact points are at Y ±0.70 and Z −1.65 downhill or −0.85 uphill. The wheel centre is displaced from contact by 0.23 m along the track normal. Apply lateral offsets to each axle independently at the passing loop. Keep the tread on the rail head and check wheel flange clearance at the switch.

## Materials

The packed source uses existing [Dock 07 maps](../../../Shared/Materials/README.md) at their documented scale. UV0 tiles at 1 m for the metals, rubber and diffuser and 1.6 m for the glazing. UV1 is a separate packed lightmap. Steel uses the stainless fittings set with satin response. Frame uses the painted lamp set. Rubber and Floor share the rubber set with a lighter floor tint. Light uses the diffuser set. Glass uses the glass set with alpha 0.14 and reduced roughness. The runtime needs a translucent material for this slot. The source uses sRGB colour, linear ORM and OpenGL normals. Use the supplied DX normals in Unreal.

## Rebuild and validation

Run the following from this directory with Blender 4.5.15. The grade is rise divided by horizontal run. The drop and gauge are in metres.

```powershell
blender -b -t 3 --factory-startup --python-exit-code 1 --python build.py -- --grade 0.25 --drop 1.25 --gauge 1.4
blender -b -t 3 --factory-startup --python-exit-code 1 --python verify.py
```

The build checks both UV layers for finite coordinates and nonzero triangle area, verifies the lightmap bounds and checks the door travel and body envelope. The packed blend and seven FBX files reopened successfully in Blender. The round trip preserved material order, two UV layers, origin, bounds within 0.1 mm and 8,724 triangles per car. See [report.json](report.json) for each module. Native material, clearance, collision and performance checks belong to the Porto 15 integration.
