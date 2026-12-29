# Mercado do Bolhão · Porto 10

Original reduced building for lot 229. Rebuild with Blender 4.5.15 from the project root using
`blender -b --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Bolhao/build.py`.
The original market hall (36 by 30 m, single level) cannot fit the 33 by 20 m site or supply the walkable upper ring. The loft, mesh and coordinate helpers adapt the project’s Felgueiras script. All architecture, fixed stall fittings and static produce are new. No external geometry, paid operation, imported photos or new texture set.

## Reference and scope

The three photographs selected by the player inform the [street elevation](https://nunovalentim.com/wp-content/uploads/2020/11/NunoValentim_Bolhao_MMF_LFA_20230111_009-1-scaled.jpg), [upper circulation](https://nunovalentim.com/wp-content/uploads/2020/11/NunoValentim_Bolhao_MMF_LFA_20230111_082_ed-1-scaled.jpg) and [sales islands](https://nunovalentim.com/wp-content/uploads/2020/11/NunoValentim_Bolhao_MMF_LFA_20230111_044.jpg). Follow the PRYORS World rules for Porto façades and streets. The two portals, four pavilions and eight fixed islands are a game-scale interpretation, not a survey. The goods have no individual gameplay state.

## Fit and materials

- Unreal metres, street +Y, X from p0 to p1. Ground centre pivot. Bounds 32.38 × 19.39 m, Z −0.18 to 10.61. FBX uses −Y forward and Z up with reflected Blender Y and reversed winding. Enable scene conversion without force-front-X. Keep custom UCX, disable automatic collision.
- Both portals centre on X 0 with a 4.4 m opening. Main walk along X 0, transverse route Y 0 between stairs. Stair centre lines X ±12.01, twenty 0.30 × 0.18 m steps from Y −3 to +3. Sloping walk hulls lead to galleries at Z 3.60. The long-side gallery clear depth is approximately 2.4 m. Test camera clearance in both directions. collision.json stores the vertices of each convex hull in Unreal metres.
- UV0 is physical planar tiling by dominant face normal. The Blender study reuses the [Dock 07](../../../Shared/Materials/README.md) VTD sets at 1024 px, with 3 m plaster, 1.5 m mouldings, 0.8 m granite, 2 m floor, 1.6 m glass and 1 m fittings. Dock 07 combines project recipes with CC0 Poly Haven plaster. Relative paths refer to this repository. OpenGL normals and linear ORM drive the Blender study. The runtime binding by slot is in materials.json. Actual Unreal materials supersede the Blender study, including wood, steel, tile, glass and produce. No material import from FBX.
- Blender FBX reimport checked 91,724 triangles, zero degenerate triangles, 14 slots, one UV layer and 73 collision hulls. Native collision, lighting, screen size thresholds, and performance belong to the separate map validation.

## Central integration

1. Use the queued Development editor with -ExecutePythonScript. Import Tools/porto10.py as a module. Call import_model() once for SM_Bolhao.fbx if /Game/Pryors/Environments/Porto10/SM_Bolhao is missing. This saves only the mesh package with 14 existing materials, 73 UCX hulls and three LODs. A commandlet without StaticMeshEditorSubsystem cannot prepare the LODs.
2. On the existing PortoGaia level call trial(world) to install twice and verify in memory without saving the level. For production call place() with the original lot 229 shell still present. It removes the matched shell, both roofs and any existing V3 details. Exclude 229 from subsequent V3 generation. Expect exactly one Porto10_Market actor. Central alone saves the combined map. After reopening call verify(world).
3. The 12 routes include the original front and rear approach bays, both entrances, sales floor, stairs and gallery. Tests/porto10_geometry.py checks the authored hulls and material paths offline. Tests/porto10.py RUN review under Tools/RunTest.py -n 1 stages /Game/Pryors/Maps/Porto10/PortoGaia and runs native street, interior, detail and baseline measurements. Never copy the staged map over the shared level. Do not start a parallel import. Native checks remain pending until PORTO10 PASS and capture results are recorded.
