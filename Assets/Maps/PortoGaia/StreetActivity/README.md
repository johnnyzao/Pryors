# Porto service scenes

The plan adds cargo handling along the two quays and places workshop and
cleaning equipment against closed side walls. There are 41 candidate groups
on 21 road sections, with 19 groups in Ribeira and 22 in Gaia. Ten of them
sit on the river side of the quay promenades, away from the ferry, buyer
and bridge approaches. Existing buildings, shops and doors stay in place.

The project owns all 14 models. The [garage](../../../Environments/Garage/)
provides the workshop equipment, including the welding trolley, compressor,
engine hoist and tyre rack. The [basement](../../../Environments/Cave/README.md)
provides the crate with folded canvas, pallet stack, hose, boots and pail.
The [ranch](../../../Environments/Homes/Ranch/README.md) provides the wooden cart.
All retain their original sizes, materials and three levels of detail.
The street installation has no new textures, pickups, lights, sounds or signs.

## Refit

Use desktop Python with NumPy and Shapely 2.2. Run from this directory.

    python -B plan_activity.py
    python -B plan_activity.py --poses

The first command compares the fitted scenes to the compressed plan. The
second also writes one standing on-foot pose per candidate with the index in
output/porto-activity/order.txt. All source positions are east, south and
height in metres. Only the review poses and editor transforms use centimetres.
After a terrain, street or building change, check the candidate list and run
the planner with --write to replace the compressed plan.

The planner checks ground samples around each footprint, reservations in the
[street plan](../StreetLinks/README.md), gaps between props, pedestrian routes,
walls, planting surfaces and [service yards](../ServiceYards/README.md).
The game does not need the Python geometry packages.

## Install and verify

The map owner loads PortoGaia and installs shops and terraces first. Add
this folder to the Python search path and call install_activity.place(world).
The installer owns only actors tagged PortoStreetActivity and never saves
the level. A blocked path, uneven support or other obstacle excludes the
entire group. Compare the returned dictionary to install_activity.verify(world)
after a fresh load. Use only the poses named in the accepted list.

At full coverage the plan contains 109 visible instances in 28 HISM batches
and 79 hidden contact boxes in two additional batches. Workshop meshes
retain their authored collision. The crate, pallets, pail, hose and cart use
separate contact boxes because their original scenes supplied collision.
Boots have no blocking volume. Small props have shadows disabled. Source
triangle totals for the visible meshes are 111381, 47678 and 18134 before
culling. These counts describe the candidates. Record actual coverage and
frame cost on the combined level.

Check against [street study 06](../../../../Docs/Identity/Reference/PortoStreets06.jpg)
and the approved V3 [street](../River/Facades/Street.png) and
[cellar](../River/Facades/Cellar.png) references. Inspect the cart wheels,
pallet contact, clearance beside the workshops and both quay routes in daylight
at 94 degrees. Check unobstructed approaches from both shoulders, by car and
on foot. Inspect material fallback warnings, distant visibility, two-client
traversal and frame cost in Development. Offline checks cannot establish
native appearance, performance or player approval.
