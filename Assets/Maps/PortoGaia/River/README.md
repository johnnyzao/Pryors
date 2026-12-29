# Porto — approved river layout

Coordinates in metres, north towards negative Y. Terrain vertex order is X, elevation, Y. Keep the PortoGaia package key for travel compatibility. Ribeira is north of the Douro and Gaia is south. Both decks of Ponte Luís I are through routes.

The six outer bridges each have three inbound positions and an outbound crossing 25 metres before the tip. Five additional arrival groups per bank are candidates pending collision tests. Preserve goods for later sale without granting money on departure.

Deferred artwork requested by the player: a wall mural in memory of Jorge Nuno Pinto da Costa. Location and artwork remain open.

## Exit paint

The six outer bridges share a masked matte paint layer above the deck. Three chevrons point outwards before the existing transverse line. Keep the 19.2 m crossing, all arrival slots and both central decks unchanged. No collision, shadows, text or light emission.

The shared 1024 px RGBA image uses the project's [Dock 07 white road paint](../../../Shared/Materials/Dock07/white/) at a one metre repeat. Its alpha carries the silhouette and tyre wear over an 18 by 13 m footprint. Roughness is 0.89. Rebuild with `python -B Tools/porto_exit_mask.py`, then run `python -B Tests/porto_exit_paint.py`.

Run `Tools/porto_exit_paint.py` through the queued Unreal Python commandlet with `-AllowCommandletRendering -RenderOffscreen` after creating a fresh level or changing the gates. It replaces only actors tagged `PortoExitPaint`. An ordinary ground rebuild preserves the paint. Check the saved level from the city side and run `Pryors.City.River` in Development.

## Ponte Luís I

The player approved the finishes on 28 December 2026. Preserve both road decks, 300 m at elevation 4 m and 700 m at elevation 45 m. The bridge has no departure trigger. Keep the six exit approaches separate.

Run `Tools/porto_bridge_materials.py` in Unreal before building the level. It reads the [shared Dock 07 library](../../../Shared/Materials/README.md) and writes five instanced-mesh materials under `/Game/Pryors/Environments/PortoBridge`. Colour is sRGB. Normals are already DirectX. Linear ORM stores occlusion, roughness and metallic. Face projection uses world centimetres and leaves the existing lighting unchanged.

| Use | Source | Repeat | Treatment |
|---|---|---|---|
| Both decks | road, Poly Haven asphalt_02, CC0 | 3 m | Secondary colour sample and paired wheel tracks |
| Pavements | sidewalk, Poly Haven cobblestone_floor_04, CC0 | 2 m | Stone paving |
| Piers and kerbs | stone, project procedural granite | 0.8 m | Runoff on vertical faces and damp waterline |
| Arch, lattice and parapets | lamp, project painted iron | 1 m | Neutral paint and wear at the 6 m panel joints |
| Markings | white, project road paint | 1 m | Edge lines and broken centre line |

`Tools/porto_bridge.py` groups by material and collision. The kerb faces and paint do not add collision. Run `python -B Tests/porto_bridge.py` to check the original 386 solid transforms and the scope of the generator. Check the saved level separately in Unreal.

On 28 December 2026 the saved Porto level reopened with 504 instances in six groups, including the 386 original solids. Development captures at player height on both decks are in `output/bridge-luis-01/play-{lower,upper}.cmd.png`. Both runs completed without material fallback warnings. These views do not verify a full vehicle crossing or close detail on the outside of the arch.

## Ground

The approved north-east coast runs from the eastern Ribeira approach to the north exit. The two paths continue Rua de Mouzinho da Silveira and Rua dos Clérigos. The city builder derives elevations from the source terrain and excludes all road and pavement vertices. Water stays at -0.05 m. The wet band uses world height. The granite shelves share the bank collision. Rosemary and Shrub use the existing Pipas V2 meshes in two non-blocking groups.

Generate the seven shelf templates with Blender 4.5 in background mode using Tools/porto_ledge.py. Run Tools/porto_sand.py in Unreal before building the city. To retrofit only this stretch, use Tools/build_porto_gaia.py with -PortoCoastOnly. It saves RiverGround0 and replaces only the PortoCoast planting groups in the current level. Run python -B Tests/porto_coast.py for source geometry checks.

The urban blocks and squares use stone, the hills low vegetation. Keep the existing street, stair and pavement boundaries. The three RiverGround meshes use the [shared street materials](../../../Environments/Street/Ground/README.md) at their original scale. Road projects asphalt at 4.37 by 4.385 m, Setts projects stone at 1.667 by 1.386 m on the unscaled terrain, and Pad mixes turf and dry grass. The mesh origin stays at world zero. Lighting, bridges and buildings are separate.

Run `python -B Tools/porto_cover.py` after regenerating surfaces.bin. It writes one material index per source triangle in cover.bin. On the first layer, protect squares, building aprons and the waterfront. Use grass outside blocks and on slopes above 14 degrees, filtering small islands on a one-metre grid. The other layers keep their single slot. The Unreal builder accepts `-PortoGroundOnly` to update the three mesh packages without saving the level.

## Street surfaces 06

The player selected study 06 on 29 December 2026 for both banks. The road and footway actors retain their identities. The bank, buildings, bridge decks and saved level are independent. The street bake uses the original metre coordinates and each terrain triangle's plane. The asphalt half-width is 32 percent of the corridor width. Granite lips rise up to 9 cm, taper at the bank and drop at level crossings. Secondary crossings retain a 3.2 m table and rise 9 cm over 5.4 m approaches. Five intervals sample a cubic smoothstep on each side so the collision and visible surface share the same eased transition. The garage apron uses the centre of the first frontage edge of the mapped Garage lot. It does not create a door.

Rebuild with Python, NumPy and Shapely 2.2 using `python -B Tools/porto_streets.py`. Run `python -B Tests/porto_streets.py` before the queued Development Python commandlet `-script=Tools/build_porto_gaia.py -PortoStreetsOnly`. Do not omit the flag for an isolated street update. A full ground rebuild also loads streets.bin. Each of six batches stores a little-endian uint32 triangle count followed by float32 XYZ triples in metres.

Reuse the ground Road and Setts surfaces and the existing Dock 07 bridge granite, iron, white paint and asphalt for kerbs, utility metalwork, markings and patches respectively. Paving meets the existing stone at the same projection scale. All details share the collision surface. Inspect wheel contact on slopes and in both directions over raised crossings before treating vehicle behaviour as verified.

The north exit at (31, -728) leaves 12 m clear for turning traffic. A 3 m
transition joins the apron to the deck. Keep the two street ground meshes
as shadow receivers only. The street geometry and collision remain intact.
Use Tools/porto_north.py in the editor to update an existing level in place.
