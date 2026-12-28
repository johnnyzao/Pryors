# House Y

House Y is a standalone purple-key estate on the north side of the practice circuit. Its name is an internal model identifier. The TestZone lot is centred at (5000, 13200) cm relative to the block origin. A pedestrian stair crosses the parapet beyond the painted lanes. The existing circuit, other houses and player profiles are unchanged.

## Walkthrough

Start a Development visit with `Tools/Pryors.ps1 Live -TestZone -HouseY`, or enter `Pryors.HouseY` in a local TestZone console. The visit starts in the courtyard looking towards the entrance. The purple key hangs on the letterbox on the left of the door. Take the key and open the door through normal interaction. Use the main stairs or the secondary flight behind the garage to reach the rear landing. Walk around either side of the atrium to reach the balcony.

The building measures 40 by 21 m, with two forward wings around a recessed 20 m centre. The floor plates before the stair openings total 1,480 m². The main opening measures 10.24 by 10.42 m. Full-height rooms have 3.76 m of clearance. The ground floor includes a salon, billiard room, dining area, workshop and kitchen. Two sleeping suites, an office and archive flank the upper gallery. The study has a desk and a filing cabinet. A small safe is on the far side of the archive.

## Source

- `Concept.png` is the GPT Image brief for this version. The facade uses local quinta references. The layout is original.
- `HouseY.py` owns the lot, 32 furniture positions, local lighting and trees. Its `rows()` must match [HouseYPlan.inl](../../../Source/Pryors/Visuals/HouseYPlan.inl). Town furniture uses a separate refill sequence with the shared purple-key loot sets and the existing locker, filing and desk tables.
- `quinta.py` defines the stonework, shutters, pediment, arches, floors, stairs, railings and courtyard. `residence.py` places the fixed props. All four meshes share the existing project surfaces for granite, render, oak, paving, tile and household objects. Lighting uses the local town light components.
- Rebuild the packed source with `blender -b --factory-startup --python-exit-code 1 -P Assets/Environments/HouseY/build_source.py`. The source has three levels for each of the four static meshes. The door, letterbox, key and search targets are separate in Unreal.
- Run `import_house_y.py` in a queued Unreal editor with rendering enabled. This writes only the four meshes under `/Game/Pryors/Environments/HouseY/Estate`. The Blender source and the Unreal importer use identical geometry, normals and furniture UVs.
- Run `python -B Tests/house_y_layout.py` for fixture clearances, a 20 cm walk grid and both stair flights. Run `python Tools/RunTest.py -n 1 -- Tests/house_y.py --development` for the actual door, key, stock, stairs, balcony, use interaction and rendered captures under `output/HouseY`.

The player approved this TestZone house on 27 December 2026. Placement in the city and a production loot balance remain separate decisions.
