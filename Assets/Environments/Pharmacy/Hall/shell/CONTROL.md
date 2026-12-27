# Pharmacy, enlarged shell

The player accepted the first storefront and requested ten times the floor area, more accessible loot and generous interior spaces. Reference: ../../pharmacy-gaia-01/qa/play2/Street.png, with the original street concept and wear register in Assets/Environments/Pharmacy. Reuse the approved pharmacy surfaces with their physical scale and the original Blender mesh builder. No new texture source or paid service. This folder contains a construction test only. Furniture, loot, lamps, the translated sign, the assembled scene and the Unreal test belong to the coordinator.

| Component | Preserve from the first street image | Change and technical check |
|---|---|---|
| Footprint | 20 cm walls, light mineral floor | 30 × 27 m gross, clear ceiling at 4 m. Check the collision box union against a 29.4 × 26.4 m free zone, excluding the fixed leaves only. |
| Entrance | Open bottle-green leaves, vertical steel handles, sealed transom, threshold | Move hinges out to ±1.90 m. Keep at least 3.60 m between the handles, check the clear lintel and the edge of the footpath. |
| Granite | Darkening only at the ground, two asymmetrical chips beside the entrance | Use plinth V from 0 to 1, same two lower defects as in Street, continuous stone on the upper jambs and bed joints. |
| Displays | Transparent frames with dark green rails and fine gaskets | One near display and two panoramic bays per side. Test through-glass sight lines, corbels and front wall alignment. No permanently baked stock. |
| Centre fascia | One location for the pharmacy name, streaked enamel and folded edge | Single detachable offline text object. Night hatch on the right, one bolted green cross facing along the street. Preserve the rain mask and exposed lip. |
| Upper floor | Pale blue tiled frieze, shutters with individual louvres, wrought loops, drainpipes and cable | Three 10 m frontages over a single occupied ground floor. Preserve 15 cm tiles, stagger the eaves and vary the balcony runs. Keep clearances at the adjoining ends. |
| Roof and service walls | Clay tile slopes, caps, vents, rainwater fittings and chimney pots | The back, side elevations and roof are inferred. Inspect them from above and check the party wall seams. |

Review distances run from the exposed doorway fittings at 0.6–2 m to the complete facade from 20–35 m. Use technical renders of the isolated architecture only to check geometry and projection. The assembled shop in TestZone is the player-facing check.

## Result

The original street face remained recognisable in Street.png and Door.png, including the green frame, single legend, open entrance, iron balcony and blue ceramic upper wall. Reverse.png checked continuous upper and lower window rails from inside. Rear.png covered the service elevation. Profile.png exposed a plain party wall in the standalone lot. The second pass added collector boxes and downpipes at the two roof valleys on each side, upper windows, external high grilles and a service line. Profile-final.png and Side-final.png show the revision under the same daylight settings. All additions stay outside the interior wall planes.

Blender 4.5.15 LTS with two CPU threads verified 33,248 / 15,154 / 6,710 native triangles across three levels, 15 existing material slots, no collapsed UV triangles and 13 collision boxes. The opening measures 3.604 m between the handles and the underside of the transom sits at 2.76 m. The floor surface remains at +0.024 m to match the first shop. The ceiling underside is at +4.00 m. There are no interior supports, and only the fixed leaves intersect the reserved 29.4 × 26.4 m central rectangle. This test excludes furnishings and game actors.

Call `boxes = shell.build()` in an empty Blender scene. Pass the returned metre-space boxes to the same exporter as the first version. The shell does not clear a scene, write files or add lights. The raised reference lettering and test asphalt use the original offline flag. The exposed side collectors extend at most 0.291 m past the wall above head height, and the drainpipes have no dedicated collision. Keep the placement space clear outside the footprint.

Run the technical check from the project root.

```powershell
blender -b --factory-startup -t 2 --python-exit-code 1 -P output/pharmacy-gaia-02/shell/check.py
```
