# Porto street furniture

Approved group concept, GPT Image, 29 December 2026. Locations adapted to the existing squares, not the real locations of the photo references. Static scenery. The glass uses the opaque approach of Dock 07. The fountain is dry. The lamp has no dynamic light.

| Mesh | Placement in metres | Near / middle / far triangles |
| --- | --- | --- |
| PortoCorujeira | Batalha (295, -548), (325, -548) | 112 / 48 / 36 |
| PortoCathedral | Batalha (332.5, -548) | 492 / 250 / 158 |
| PortoPedro | Ribeira (-78, -190) | 1038 / 252 / 212 |
| PortoCarlos | São Domingos (-129, -504) | 1726 / 802 / 414 |

Run python sheet.py, then Blender 4.5 in background with build.py. The StreetLamp kit builds each packed source, GLB and three FBX files. Use the decoration importer with PRYORS_PROP set to the four absolute Porto* folders separated by semicolons. Use a rendered editor for first material compilation. The importer keeps a material that is already installed. No Nanite. The shared 1024 atlas reuses Dock07 VTD sources. OpenGL green flips on Unreal import only. The material tests flag low baked AO across all four surfaces. Keep low occlusion on open granite, glazing and painted panels. Check the real lighting at street level.

Run Tools/porto35.py through the queued editor Python runner after Tools/porto_squares.py. With no PORTO35_SAVE it rehearses in memory only. An exclusive save requires the reserved modification time in nanoseconds and lowercase SHA-256 separated by a colon. Never use a previous reservation. Only the three corresponding furniture instances and their hidden blockers are removed. A rerun refreshes only actors tagged Porto35. Confirm 5 placements and 5 clear standing capsule sweeps.

Original geometry. Photographic references only, no pixels or meshes imported from third parties. See CONTROL.md for inferred details and prompt.txt for the approved concept generation.
