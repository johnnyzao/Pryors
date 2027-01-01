# Planted court edges and pedestrian links

The installed StreetLinks walls determine which court details are present.
Measure the wall above the approach and the fall between the two ends of
the walking strip. Broaden the back of a low bed, return the stone cap on
intermediate walls, or finish the exposed downhill end on high walls.
Keep original trees, seats, paths and soil in place. The cap uses the
existing dressed granite and the piers use the V3 granite.

## Combined installation

In a disposable copy of the current level, call place(world) in this order.

1. HillLinks/install_hills.py
2. Forecourts/install_forecourts.py
3. Lanes/install_lanes.py
4. GardenEdges/install_edges.py

Keep each module on its own import path. Reopen the result and compare each
verify(world) report with the initial result. Check the original street
furniture, access, junction, boats, service yards, facades and commerce.
Preserve concurrent work by starting over if the source level changes.
Do not install a study level in place of the production map.

Revision f070e0075260 was based on 8e9002b22f2e. All 1,892 existing actors
were retained. The 74 added batches hold 23,563 instances across 387 sites.

| Treatment | Porto | Gaia | Instances |
| --- | ---: | ---: | ---: |
| Public stairs and guards | 7 | 6 | 3,380 |
| Forecourts | 97 | 79 | 14,111 |
| Lanes | 30 | 47 | 4,446 |
| Garden walls | 54 | 67 | 1,626 |

BicaRim conflicted with an existing obstacle. Nine flights of stairs and four
guards remained. Rua das Flores has three grates and no railing. Garden
finishes include 27 ledges, 52 returns, 38 paired corner sets and four
downhill buttress sets. The city audit still flags box 1 at site 4 and box 2
at site 25. The 20 centre and 15 river checkpoints passed. The 79 matched
camera pairs are visual samples, not a traversal test of every stair.

At 1600 × 900 on the same Development module, 720 frames per version over
three views gave 5.699 to 5.741 ms median, 6.840 to 6.900 ms p95 and 1,775
to 1,892 median draws. Repeat the comparison after material or geometry changes.
