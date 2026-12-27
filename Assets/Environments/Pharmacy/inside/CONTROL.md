# Pharmacy shop floor

The approved local reference for the white dispensary cases is `Assets/Environments/Interiors/PharmacyCabinet/final/concept.png`. Local fittings keep their existing separate mesh parts, hinge origins and physical scale. The project reference for this study is `../concepts/Street.png`. View from the street up +Y. Floor 0, inside faces ±4.30 m and ceiling 3.20 m. Nearest inspection 1 m, street 6–12 m. The floor plan behind the shopfront is inferred. No stock or fittings are imported by this script into the project.

| Location | Shape and use | Finish and condition | Check |
|---|---|---|---|
| Left bay | Three shelves against glazing above a delivery bench, partly unpacked cartons | Paper, two hinged layers on open box, quiet worn folds | Opening, reverse view |
| Right bay | Low bank of drawers, recessed label pulls, two shelves above | Old ivory lacquer and dark metal, clean faces | Sightline through glazing |
| Back wall | Three rows of stock above dispensary drawers and two glass door cases | Pale olive and warm enamel, no strong scratches | From entry |
| Counter | Existing shop counter between two timber ends, till on staff edge, monitor | Wood grain lengthwise on nosing, vertical on boards, plinth recessed | Both faces and real till height |
| Side walls | Shelving and extra shop fixture facing centre | Group boxes by type, preserve gaps, omit advertising | Both aisles |
| Ceiling | Six double tube fittings with end caps and mounts | Enamel, white diffusers, no baked lamp shadows in daylight | From each end |

## Surface controls

- The window cartons in Street have pale bends on their top flaps, a narrow strip of tape along the closed seam, and darker edges at ground contact. Use thin applied tape and separate flap geometry. Keep broad paper faces quiet.
- No chips can be distinguished at street scale on the ivory drawers. Use recessed finger pulls with dark metal and paper, no invented rust. Keep small scuffs already on the steel material. 
- The timber kick is darker at the floor and lighter at the end grain. Distinguish the recess from the raised boards and keep the existing worn lines on the approved counter.
- Local approved cabinet panes import with the packed steel material in the GLB. Use glass on the separate sheets, matching their intended game material. Local package carton pivot is 21 cm off centre in the combined GLB. Recenter from its bounds.
- Small packages use the approved ShelfGoods model and the corresponding SteelProps sheet at 1024. The separate wearable painkillers source at 88,236 triangles is inappropriate for the repeated stock. No external textures or simulation geometry.

## Runtime split

`fixtures.json` lists seven original game pieces in metres and Unreal yaw degrees. Unreal's corner shop uses the same 105 cm base height for the cash register set on model 36. The cash drawer extends towards staff. All their mesh parts and their displayed stock are tagged dynamic and omitted from the fixed scenery. `boxes.json` contains static collision bounds in Blender metres. No collision outside the modelled furnishings.

## Interior reference

The second source is `../concepts/Interior.png`, seen before modelling. Eight columns and five rows of cream drawer fronts fill the central backboard. Two open rows above carry short runs of boxes, bottles and a pair of delivery cases. Dark drawer pulls have pale insets. At both ends are the approved glazed cabinets. Fittings beyond the side opening are inferred, and the 9 m shell stays intact. The approved mobile cart and file cabinet replace their image equivalents. The till sits on the left. The mounted narrow customer display and a handled paper bag follow the concept.

The prominent timber wear is at the foot of the counter and along the leading edge. Use a darker plinth and worn nosing. At normal distance there are contrasting vertical joints on the boards. The cream shelves are intact. The image shows pale cartons with restrained blue, orange and green bands and unlettered amber bottles, in batches by size. Remaining visible surfaces are clean. The six warm-white twin-tube battens have steel end pieces and surface wiring. Tube material `Pharmacy_tube` needs a small emissive contribution in Unreal.
