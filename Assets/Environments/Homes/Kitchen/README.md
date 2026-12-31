# Residential kitchen

The player approved the three textured studies under approved/ for integration. The PNG captures and packed Blender files there are the visual source. The historical maps.py and build.py scripts ran in output/home-equipment/textured from the project root. Keep the approved originals intact.

## Rebuild

1. Run atlas.py with Python and Pillow. It packs the twenty existing study surfaces into one 2048 px BaseColor / Normal / ORM set. The shared Dock07 base alone does not include appliance controls, glass, dials, filter mesh or the wear around them.
2. Run export.py in background Blender 4.5. The three folders contain decoration manifests, separate hinged meshes, box collision data and three levels per part. Body origins are at the rear edge, centred across the width. Forward is local +X in Unreal.
3. Run bays.py in background Blender from the repository root to regenerate four alternate room groups. Recheck the cut bounds and material slots whenever First, Third, Fourth or Brick source groups change.
4. Use the project test queue and an offscreen Unreal editor with rendering enabled. Set PRYORS_PROP to the semicolon-separated absolute Cooker, Microwave and Extractor directories for the decoration skill's import_prop.py. Then execute import_bays.py in a separate editor process. The destination is /Game/Pryors/Environments/Homes/Kitchen.

## Runtime scope

Only furnished standalone residences get the equipment. The active plot temporarily substitutes the matching room group or removes the old hob instance. End restores original transforms. The extractor switches a warm local work light. Open doors remain traceable and let the pawn and camera pass. State is local to the visit.

The editor-only -KitchenTest probe needs -unattended and a disposable -UserDir. It uses diagnostic cameras, tests opening and closing through Use and writes paired screenshots to output/home-equipment/unreal. It does not test keyboard bindings or network replication.

## Second fitted kitchen

second.py and import_second.py adapt the wall skins, joinery, glazing, counter and fridge. repeat.py and import_repeat.py adapt Third and Brick. The Second opening spans -1670 to -1582 cm in plot space and the cooker and hood share X -1534 cm. The draining rim ends at -1565 cm. The separate microwave stays clear of the bowl. Supper/README.md covers the approved tabletop, floor fragments, meter, pot and replacement litter group. These static details are excluded from interaction focus. The kitchen test checks the wall and glass from both sides and records ten extra room views in Second. Run Tests/home_kitchen_clearance.py for the six footprints.
