# Cedar Estate exterior

This is an original two-storey estate for the PRYORS TestZone. The visual starting point is the GPT Image concept in ../Concept.png, with the lived-in surfaces, modest materials, opaque interior glazing and domestic proportions checked against [the approved home](../../../../Docs/Identity/Reference/home.jpg). The player requested a larger house with its own architecture for this estate. The exterior uses residential stonework, weathered ochre limewash, a multi-pitch clay roof, timber blinds, restrained ironwork, two chimney stacks and an open three-arch portico.

## Rebuild

- Run `python -B Assets/Environments/CedarEstate/Exterior/check.py` from the project root for the three triangle sets, boundaries, required materials, wall and ceiling collision, and front-door clearance. The report goes to output/CedarEstate/Exterior/Geometry.json.
- Use Blender 4.5 in background with `--factory-startup --python-exit-code 1 --python Assets/Environments/CedarEstate/Exterior/blender_source.py` for the editable packed scene, LOD0 review GLB and the comparison renders. View names can follow a double dash. The compositor mirrors the proof renders horizontally to show the same handedness as Unreal from the street. The model stays in local project axes.
- The coordinator imports with Unreal's editor Python runner via `runpy.run_path(str(folder / "import_exterior.py"), run_name="__main__")`. This calls the town importer, installs SM_Exterior, M_ExteriorRender, M_ExteriorRoof and M_ExteriorStone under /Game/Pryors/Environments/CedarEstate, and restores the original town target and palette. The script validates dimensions, three levels, triangle retention and six material slots. The house, including its planters, is one static mesh. The GLB and Blender files are for inspection. Unreal uses cedar_shell.py directly.
- See output/CedarEstate/Exterior for the inspection views. Lighting, placement, movement, collision traces, entry-state changes, loot and the performance impact need the assembled Unreal test. The standalone proof has no finished floors, functional door, mailbox, playable items or light actors.

## Integration dimensions

The pivot is the plot centre at pavement height, with the main facade facing -Y. Walls measure 36 by 21 m, from X ±1800 and Y ±1050 cm, with 20 cm wall thickness. Outer courtyard limits are X ±2050 and Y -1530 to 1240 cm. The ground surface is at Z4, the next floor at 364 and the upper ceiling underside at 700. Interior owns the two floor surfaces, intervening slab, stairs, stairwell, room lighting and partitions. All windows use sealed glazing. The upper central French window is fixed. The carriage gate is fixed on the west end at X -1460, on the right seen from the street. Only the ground floor front door opens.

The doorway is centred at X0, Y -1040. Clearance is 136 by 240 cm from Z4. The central aisle has 360 cm collision clearance across the portico. The lamp bodies occupy the two sides at X ±124, Y -1075 and Z168 to 227. The nearest wall below them accepts the mailbox at X124. The arch intrados and roof have stepped box approximations. The courtyard rests on existing plot collision, with a low solid porch step. The terrace behind the railings is visible through the arches and has no separate entrance.

## Material provenance

The installed Shared/Town procedural set is reused in place. The Dock07 catalogue and existing project surfaces were checked first. SimReady searches found no shutters and no matching period olive topiary. The pots, foliage, stonework and all fittings are generated in context, with no imported model dependency. No Tripo operation, separate texture package, brand or signage is involved.

| Use | Installed source | Projection |
| --- | --- | --- |
| Ochre render | Town Plaster base and normal with a second scaled base sample for local streaks and splash wear | 218 cm, streaks 81 × 451 cm |
| Granite | Town Concrete base and normal with darkening near grade and boosted mineral contrast | 76 cm |
| Roof | Town RoofTile base and normal, fired clay tint, independent patch variation | 200 cm, variation 451 × 473 cm |
| Interior and ceiling | Town Trim_cloud | 300 cm |
| Court | Town Paving_biscuit | 200 cm |
| Wood, foliage, iron, glass, fittings and pots | M_Town_Paint, colour and roughness encoded in two UV channels | Shared material |

The Blender review uses packed albedo, OpenGL normal and ORM channels. The review approximates Unreal's weathering and omits the second world-position colour pass. The permanent source keeps the procedural asset generation separate from town materials and the other test houses.
