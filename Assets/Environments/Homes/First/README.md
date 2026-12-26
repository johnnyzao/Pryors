# First house of a player

Plan, plot, look and the 47 pieces approved by the player on 2026-12-25. Do not change any look, size or place without being asked.

- `plan/`: `planta.json` (house), `terreno.json` (plot) and `build.json` (triangles, boxes, hinges and safe).
- `build.py` joins the approved pieces of `output/bairro/primeira-casa/modelo` into one mesh per sheet: shell, rooms and litter, plus two door leaves. See the build manifest for the current triangle counts.
- `fbx/`, `tex/`: what the game takes. `import_first.py` brings them into `/Game/Pryors/Environments/Homes/First`. Normals are OpenGL and get their green flipped once.
- Origin of the house meshes: inner corner at the street, left seen from the street, +Y towards the gate. In the axes of the approved plot that point is (-9.7, -16.6).
- The small safe is the one of the game. The meshes have no collision: the game gives it simple boxes.

Imported and placed on 2026-12-25. The editor captures and Home Kit run cover the first plot. The in-game result still awaits player review.

## First plot repair, 26 December

The starting lot has a container and its lift. The workshop is a future purchase. No sale, save key or price is added here. The ground cover and collision come from the active C++ plot, not the archived design in terreno.json. The small wired cabinet is the security terminal. Keep its cables, network lamps and battery distinct from the wireless decoys.

The bathroom uses the existing DoorInner pivot and the Door_Open and Door_Close cues. It is local to the current visit. Only the exterior door is part of the raid and saved entrance mask.

Run build.py with Blender and append `-- --fixtures` to export just the repaired groups. Set FIRST_FIXTURES=1 for import_first.py to reuse the existing Room, Litter, House and Siding materials and import the four _Worn packages. The original packages stay available for the open session. The source pieces, atlas regions and placement data live in the approved first-house study referenced above. fixtures.py adds thickness to the carton flaps, cuts the kitchen top for the bowl, models the tap, drainer and waste, adds local edge wear and finishes the rear siding. The bed headboard uses four staggered cuts of the same OldRoom venstrip as the dresser and rails. Keep the desk and locker in painted steel and the boxes in cardboard. The work uses the original atlases, without new texture maps. For a room-only rebuild append --room-only after --fixtures and set FIRST_ROOM_ONLY=1 alongside FIRST_FIXTURES=1 during import. The study lawn sat 13 cm below the indoor floor. Place the garden slabs at the actual plot level in Unreal. Match all three pendant locations to FirstLamps and keep the shades above the camera.

Run Pryors.Home, Pryors.Plantation, Tests/neighbourhood.py, Home Kit and the phase 1 garage test in an isolated profile. Home Kit accepts -BathroomOnly alongside -HomeKitTest for the short two-sided door cycle. Use the full test for the exterior door, inventory and lift regression.
