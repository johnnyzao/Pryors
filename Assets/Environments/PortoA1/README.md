# Porto A1 · Art gallery

River building 340, Rua do Cativo. This is a runtime replacement for PortoGaia only. UPryorsPortoGallery runs on each world, including the dedicated server. It loads the hall and ramp before removing the matching cube body, two roof sections and 36 windows from the old instanced scenery. No edits to the saved level or cut in RiverGround0 are required. The scope is the furnished space. The displayed art is static and has no loot or sale behaviour.

## Placement

World origin (30099.05, -42311.95, 4187) cm, yaw 2.621565627 degrees. Local Unreal +X faces the street. Export swaps and negates Blender X and Y, preserving the clockwise winding expected by Unreal. The approach follows the slope across the threshold, then rises to the flat gallery in 5.85 m. The 15 edge samples have a 2 mm positive offset. Local rise is 0.864 to 1.005 m. Keep the two meshes aligned at one origin. Hall collision uses the boxes in collision.json. Ramp collision uses the actual surface. The two upper storeys are scenery.

## Sources

A1.blend packs the V4 meshes and maps. StudyGround, cameras and lights are excluded from export. Paintings.png is one project-generated atlas of 16 unique works. The original prompt and control versions are in output/porto-A1-build/V4. The bronze horse derives from the project shelf statuette. The other fixed sculptures reuse forms from the wall relief. Benches and furniture come from Street/Bench and Homes/pieces. The cooked path uses the existing Interiors directory. The importer references the shared bridge granite and iron, market render, pharmacy glass and diffuser, StreetFurniture and HomeLiving. The coloured finishes and oil atlas material are local to A1.

## Reproduction and tests

Run Blender in background on A1.blend with export.py, then python -B Tests/porto_a1_fit.py to check the archive against the shaped terrain. Run Tools/import_porto_a1.py via the Development Unreal Python commandlet under Tools/RunTest.py. Run Tests/porto_a1.py through the same queue in a fresh process for a transient placement in the actual level. It does not save the level. Give each run its own folder under output.

After the coordinated build, use -PryorsA1Check on an isolated PortoGaia listen server. A1_CHECK reports the two lanes and both directions, with 740 capsule sweeps. A second player activates twelve legs of movement at 250 and 600 cm/s with both shoulder placements and aim states. Require A1_RESULT with zero failures. A transient editor check cannot validate the runtime subsystem or network movement.
