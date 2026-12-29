# Porto facade laundry

The three original first-floor installations and their [detail sources](Models/HANDOFF.md) remain separate. The [six new variants](Variants/README.md) reuse their material and atlas. The clothes are fixed environmental geometry. The lightweight peg has a simplified hinge. No interaction, navigation, collision or cloth simulation.

## City distribution

The reviewed [street schedule](streets.json) lists lot, model, upper floor, approximate district and wall XY in metres. It adds 70 buildings, with 24 on the north riverfront or western streets, 22 in the rest of the centre and 24 in Gaia. Together with 270, 271 and 279 this gives 73. The floor totals are 44, 18 and 11. The two Arrábida approach candidates 89 and 273 were removed. The schedule excludes the garden, reserved sites, cellars and moving shutters. It uses only street side 0, fixed Window1 openings and existing balconies.

Run Tests/porto_laundry.py and Variants/verify.py before import. Running city_lines.py as a script explicitly regenerates the proposed schedule. Do not regenerate on game start or map load. At installation, match each reviewed opening and wall against the loaded V3 instances. Skip missing supports instead of moving a line to another building. Recheck new site reservations before adding lots.

## Coordinator

Add this directory to the editor Python search path. The original material and three meshes must already exist. For new source revisions run import_laundry.build(variants=True) once using the queued editor. This writes only the six variant meshes. With the current level loaded after V3 and replacements, use the following operations.

    import install_laundry
    import install_city_lines
    initial = install_laundry.place()
    additional = install_city_lines.place_city()

The expansion owns only the Porto29City tag. It batches by mesh and bank, with an 85 m draw limit. Both installers leave saving to the map coordinator. After reopening, run the following check. It includes the three original supports.

    additional = install_city_lines.supports()
    install_city_lines.verify(additional)

Expect 70 additional lines on the reviewed layout. Check skipped lots in the log after layout changes. Verification rejects fewer than 60 total, duplicate or unplanned placements, wrong material, collision or missing original anchors. Compare performance in the same scene with and without the groups.

## Combined trial on 29 December 2026

The 16:41 combined map lacked the matching V3 support on lot 236. Two passes and a reload retained 69 additional lines and three originals. Standalone Development verified 72 non-colliding instances in 21 batches, with 216 clear capsule sweeps. On lot 107 the outer vertical probe hit above the cloth bottom. The neighbouring lot 48 footprint lies more than 2 m beyond the assembly's conservative horizontal radius. Do not treat that probe as pavement clearance. Check again on the final map.

Evidence in output/porto29-city includes render.log, actual.json, game.log, checks.json and 12 game views. The 1600 × 900 street sample recorded median GPU time of 5.50 ms hidden and 5.84 ms visible, with 757 and 760 RHI draws respectively. This single pair under concurrent load is not an isolated cost measurement. Central owns the final shared save.
