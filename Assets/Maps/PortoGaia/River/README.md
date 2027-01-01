# Porto — approved river layout

Coordinates in metres, north towards negative Y. Terrain vertex order is X, elevation, Y. Keep the PortoGaia package key for travel compatibility. Ribeira is north of the Douro and Gaia is south. Both decks of Ponte Luís I are through routes.

The six outer bridges each have three inbound positions and an outbound crossing 25 metres before the tip. Five additional arrival groups per bank are candidates pending collision tests. Preserve goods for later sale without granting money on departure.

Deferred artwork requested by the player: a wall mural in memory of Jorge Nuno Pinto da Costa. Location and artwork remain open.

## Exit paint

The six outer bridges share a masked matte paint layer above the deck. Three chevrons point outwards before the existing transverse line. Keep the 19.2 m crossing, all arrival slots and both central decks unchanged. No collision, shadows, text or light emission.

The shared 1024 px RGBA image uses the project's [Dock 07 white road paint](../../../Shared/Materials/Dock07/white/) at a one metre repeat. Its alpha carries the silhouette and tyre wear over an 18 by 13 m footprint. Roughness is 0.89. Rebuild with `python -B Tools/porto_exit_mask.py`, then run `python -B Tests/porto_exit_paint.py`.

Run `Tools/porto_exit_paint.py` through the queued Unreal Python commandlet with `-AllowCommandletRendering -RenderOffscreen` after creating a fresh level or changing the gates. It replaces only actors tagged `PortoExitPaint`. An ordinary ground rebuild preserves the paint. Check the saved level from the city side and run `Pryors.City.River` in Development.

## Ponte Luís I

The player approved the finishes on 28 December 2026. Preserve both road decks, 256 m at elevation 4 m and 700 m at elevation 45 m. The bridge has no departure trigger. Keep the six exit approaches separate.

Run `Tools/porto_bridge_materials.py` in Unreal before building the level. It reads the [shared Dock 07 library](../../../Shared/Materials/README.md) and writes five instanced-mesh materials under `/Game/Pryors/Environments/PortoBridge`. Colour is sRGB. Normals are already DirectX. Linear ORM stores occlusion, roughness and metallic. Face projection uses world centimetres and leaves the existing lighting unchanged.

| Use | Source | Repeat | Treatment |
|---|---|---|---|
| Both decks | road, Poly Haven asphalt_02, CC0 | 3 m | Secondary colour sample and paired wheel tracks |
| Pavements | sidewalk, Poly Haven cobblestone_floor_04, CC0 | 2 m | Stone paving |
| Piers and kerbs | stone, project procedural granite | 0.8 m | Runoff on vertical faces and damp waterline |
| Arch, lattice and parapets | lamp, project painted iron | 1 m | Neutral paint and wear at the 6 m panel joints |
| Markings | white, project road paint | 1 m | Edge lines and broken centre line |

`Tools/porto_bridge.py` groups by material and collision. The kerb faces and paint do not add collision. Run `python -B Tests/porto_bridge.py` to check 406 solid transforms including the 20 bank return pieces and the scope of the generator. Check the saved level separately in Unreal.

On 28 December 2026 the saved Porto level reopened with 504 instances in six groups, including the 386 original solids. Development captures at player height on both decks are in `output/bridge-luis-01/play-{lower,upper}.cmd.png`. Both runs completed without material fallback warnings. These views do not verify a full vehicle crossing or close detail on the outside of the arch.

## Ground

The approved north-east coast runs from the eastern Ribeira approach to the north exit. The two paths continue Rua de Mouzinho da Silveira and Rua dos Clérigos. The city builder derives elevations from the source terrain and excludes all road and pavement vertices. Water stays at -0.05 m. The wet band uses world height. The granite shelves share the bank collision. Rosemary and Shrub use the existing Pipas V2 meshes in two non-blocking groups.

Generate the seven shelf templates with Blender 4.5 in background mode using Tools/porto_ledge.py. Run Tools/porto_sand.py in Unreal before building the city. Use Tools/build_porto_gaia.py with -PortoCoastOnly for the surveyed bank and planting. Full generation also runs coast_rim.place after the streets.

The three outer stretches requested on 31 December 2026 use Districts/Shore/Build/outer.py. It reads the packed survey after parcel cuts and keeps the approved quadrant, street packages, water crossing and bridge approaches. Its two signed distances in UV0 blend paving, dry ground and sand. Collision sections 4 to 6 select the dominant contact on each triangle. Two existing plant groups retain their original instances and culling. The paper chart and minimap use the same surveyed outline.

Run the generator with desktop Python to produce outer.gz and T_ShoreRim.png under output/praias-porto. Check the proposed files against the survey before promoting both to Districts/Shore. Import the rim mask as described in Docs/Water.md.

The published level uses `PortoEdge/joined08/SM_RiverGround0` and both street layers from `PortoGaia/River/Quays`. The outer survey is the input to the joined bank, not a replacement for it. Keep the published mesh and its UVs. The joined material uses the windward apron branch in `Tools/porto_outer.ush`. On this level `-PortoCoastOnly` verifies the installed bank without resaving it. Full generation builds the survey stage only. Run `python -B Tests/porto_coast.py` for the survey, map references, package digests and shader, then `python -B Tests/porto_bridge_joints.py` for the bridge approaches.

The urban blocks and squares use stone, the hills low vegetation. Keep the existing street, stair and pavement boundaries. The three RiverGround meshes use the [shared street materials](../../../Environments/Street/Ground/README.md) at their original scale. Road projects asphalt at 4.37 by 4.385 m, Setts projects stone at 1.667 by 1.386 m on the unscaled terrain, and Pad mixes turf and dry grass. The mesh origin stays at world zero. Lighting, bridges and buildings are separate.

Run `python -B Tools/porto_cover.py` after regenerating surfaces.bin. It writes one material index per source triangle in cover.bin. On the first layer, protect squares, building aprons and the waterfront. Use grass outside blocks and on slopes above 14 degrees, filtering small islands on a one-metre grid. The other layers keep their single slot. The Unreal builder accepts `-PortoGroundOnly` to update the three mesh packages without saving the level.

## Street surfaces 06

The player selected study 06 on 29 December 2026 for both banks. The road and footway actors retain their identities. The bank, buildings, bridge decks and saved level are independent. The street bake uses the original metre coordinates and each terrain triangle's plane. The asphalt half-width is 32 percent of the corridor width. Granite lips rise up to 9 cm, taper at the bank and drop at level crossings. Secondary crossings retain a 3.2 m table and rise 9 cm over 5.4 m approaches. Five intervals sample a cubic smoothstep on each side so the collision and visible surface share the same eased transition. The garage apron uses the centre of the first frontage edge of the mapped Garage lot. It does not create a door.

Rebuild with Python, NumPy and Shapely 2.2 using `python -B Tools/porto_streets.py`. Run `python -B Tests/porto_streets.py` before the queued Development Python commandlet `-script=Tools/build_porto_gaia.py -PortoStreetsOnly`. Do not omit the flag for an isolated street update. A full ground rebuild also loads streets.bin. Each of six batches stores a little-endian uint32 triangle count followed by float32 XYZ triples in metres.

Reuse the ground Road and Setts surfaces and the existing Dock 07 bridge granite, iron, white paint and asphalt for kerbs, utility metalwork, markings and patches respectively. Paving meets the existing stone at the same projection scale. All details share the collision surface. Inspect wheel contact on slopes and in both directions over raised crossings before treating vehicle behaviour as verified.

## Street and bridge joints

On 31 December 2026 the player requested continuous streets across the six exits. The new appearance is awaiting review. Tools/porto_river.py applies Tools/porto_joints.py to the street bake before building the two collidable ground meshes under Quays. Keep them as shadow receivers only. The north exit at (31, -728) leaves the first 12 m free of parapets and starts the new deck at 9 m.

The other five approaches taper over 16 m. All six decks keep 19.2 m of carriageway with the same ground road projection, granite kerbs and stone walks. The departure line stays 25 m from the end. Keep the separate exit paint pass for chevrons. Local ground adjustments also meet both decks of Ponte Luís I and ease the two Arrábida links. The Infante entries use the curved street mesh in place of the old raised slabs and rectangular footways. Keep the yield paint clear of that surface. For the second pass requested on 31 December 2026, Tools/porto_asphalt.py installs the transition on the two iron decks, Infante and the outer approaches to Arrabida. The first 3 m use the ground projection. A noise-modulated 68 m transition then restores the original deck colour, normal, wear and packed channels. The central Arrabida crossing already matches its links. No texture or global streaming settings change. Keep SM_PortoKerbJoints and SM_PortoPaintJoints with the river bake. The former follows the road collision and the latter is visual only. Appearance pending player review.

For a one-time migration from the original cube exits, run Tools/porto_joints.py through the queued editor on a copy first (default destination /Game/Developers/PortoJoints/PortoGaia). Only use -PortoJointsInstall on a verified, idle original. It backs up the level, verifies the old instances and checks the map again before saving. The older north installer describes the legacy geometry only. Run python -B Tests/porto_bridge_joints.py for the geometry and add --saved output/pontes-porto/after2 to check captured Unreal traces separately.


### Quay junctions requested on 31 December 2026

The 300 m route still runs between the centres of the two quay roads. Only the middle 256 m belong to the physical lower span. The last 22 m on each bank belong to the street, including the curved corners, lowered crossing and give-way line. This removes the old parapet and plinths from the traffic lanes. Retain the arch, the lattice, the upper deck and all pier transforms. Use the updated BridgeDetail layout for the shortened iron bays, ties and paving joints.

Tools/porto_quays.py clips the street bake in memory. The two western ramps and both Infante approaches also use this pass. The baked ground layers, the joint strips and the local approach material travel together in River/Quays. Keep the 40 m quay corridors, the 20 m lower bridge and the 28 m upper bridge on the common Paper II plate. The routes still meet at the street nodes. The western links and Infante now have their own 20 m corridors on this plate.

The QuayFinish rehearsal was applied to the shared level on 1 January 2027. Visual approval is pending. Run python -B Tests/porto_bridge_joints.py --saved output/pontes-porto/entrances-after for the reloaded map.
