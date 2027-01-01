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

## Ordinary stonework, 31 December 2026

Remade at the player's request. The revised appearance is not approved.
The survey found 2,972 Return surrounds, 1,103 Shutters surrounds and
374 Portal surrounds. Shutters is the shallow masonry trim. Its movable-looking
leaves belong to the shared V3 window meshes and are fixed scenery.
Return divides the jambs into courses. Portal uses separate granite blocks
and leaves the panel faces and lock to Door0. Preserve the existing
M_Portico01_Stone projection, placement, stops and non-interactive entrances.

Regenerate Return, Shutters, Fillet and Portal with the [shared importer](../../River/Facades/README.md)
before reusing existing packages. No placement bake or level save is needed
for this change. Return stays at 80 triangles. Portal drops from 530 to 470.
The door and portal together use 518 triangles up close and 512 at the second
door level, compared with 578 previously.

The second pass on 31 December 2026 reuses the Dock 07 granite at a finer
32 cm repeat. Four opening meshes carry face coordinates and pigment codes
in UV0 for joints, edge wear and local staining. Keep stone_uv in both the
installer and the asset importer. The shared material also serves Corner,
Corbels, Crown and Modillion with their original palette coordinates.
The third pass keeps the joints and replaces cell noise with the filtered
Dock 07 normal for small flecks. The revised appearance is awaiting review.
