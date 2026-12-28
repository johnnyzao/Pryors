# Porto — approved river layout

Coordinates in metres, north towards negative Y. Terrain vertex order is X, elevation, Y. Keep the PortoGaia package key for travel compatibility. Ribeira is north of the Douro and Gaia is south. Both decks of Ponte Luís I are through routes.

The six outer bridges each have three inbound positions and an outbound crossing 25 metres before the tip. Five additional arrival groups per bank are candidates pending collision tests. Preserve goods for later sale without granting money on departure.

Deferred artwork requested by the player: a wall mural in memory of Jorge Nuno Pinto da Costa. Location and artwork remain open.

## Exit paint

The six outer bridges share a masked matte paint layer above the deck. Three chevrons point outwards before the existing transverse line. Keep the 19.2 m crossing, all arrival slots and both central decks unchanged. No collision, shadows, text or light emission.

The shared 1024 px RGBA image uses the project's [Dock 07 white road paint](../../../Shared/Materials/Dock07/white/) at a one metre repeat. Its alpha carries the silhouette and tyre wear over an 18 by 13 m footprint. Roughness is 0.89. Rebuild with `python -B Tools/porto_exit_mask.py`, then run `python -B Tests/porto_exit_paint.py`.

Run `Tools/porto_exit_paint.py` through the queued Unreal Python commandlet with `-AllowCommandletRendering -RenderOffscreen` after creating a fresh level or changing the gates. It replaces only actors tagged `PortoExitPaint`. An ordinary ground rebuild preserves the paint. Check the saved level from the city side and run `Pryors.City.River` in Development.
