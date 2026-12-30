# Street relief

The [hillside approval](../../../../../Docs/Identity/README.md) covers continuous
paint, stone window surrounds, projecting sills, eaves, balconies and the
finish on the downhill side of lot 401. Keep its three balconies and the
entrance clear. Spread the detail across street fronts with different stone
pigments, spacing and ironwork. The nine texture inputs are existing Dock 07
stone and lamp maps and Town tiles. Projection uses world centimetres.

The Survey directory describes the visible sides of the current lots,
existing rain pipes, the river-facing subset and the elevation at both ends.
Run `python -B Assets/Maps/PortoGaia/Districts/Depth/bake_depth.py` from the
project root to regenerate the compressed placement data for this survey.
Refresh the survey when lots, entrances or the road alignment move.
The placement pass excludes interactive shells and dedicated landmarks.

Run through the shared Porto district installer. It must shorten the roofs
and fit the side windows before placing this layer. Reopen the level and run
`install_depth.verify(world)`. Check the 401 entrance and oblique approach
on foot. The near shadow volumes have no collision and are hidden from the
main view. Their limit is 60 m. Verify lighting and frame cost in a rendered
Development visit as well as actor counts in the editor.

The survey includes 471 road-facing elevations and 81 sides along the newer
court approaches. Keep the 81 survey records in Survey/courts.json separate
when repeating the street pass. Require at least three clear rays from a path,
free door approaches, no laundry and no contact with nearby structures. Use
only the shallow trim profile along the courts. The 552 sides across 369 lots
share the same 54 visible instance groups and preserve the original balconies.
