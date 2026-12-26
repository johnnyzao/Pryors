# Large container, worked textures

Asked by the player on 25 December 2026: same level of detail as the reference compared that day. **Look approved by the player on 25 December 2026.** Everything here is our own: shapes, textures, text and numbers. The approved first version stays in `Assets/Environments/Interiors/LargeContainer/final` until the main session replaces it.

| | First version | This one |
|---|---:|---:|
| Triangles near / mid / far | 3162 / 1286 / 660 | 1830 / 358 / 160 |
| Sheet | `YardProps` 1024 x 1024, shared with the yard | `ContainerProps` 1024 x 2048, new |
| Texture memory, calculated (BC1 colour and masks, BC5 normal, all mips) | 2.8 MB | 5.6 MB |
| Materials, meshes | 1 material, `Body`, `Left`, `Right` | the same |

Kept exactly: size 490.8 x 1223.5 x 290.4 cm, pivot, leaf hinges (608.5, +-229) and 98 degrees, lift shaft x -595..-285, y -160..160, mesh names, collision boxes, three levels. `prop.json` changes only `family`, `sheet`, `atlas` and `tile`.

## Import
`fbx/` is ready. `import_prop.py` needs no change: the new family creates `M_ContainerProps` and its three textures beside the piece. Leave the textures on Wrap in X. The first version stops using `YardProps`, which other pieces still need.

## Recipe to reuse
| Part | How |
|---|---|
| Sheet | full width strips repeat along X: `wall`, `inner`, `rail`, `floor`. Islands beside them: door, castings, fork pocket, guide, lock box, hinge, plain steel, galvanised bar, seal, labels |
| Scale | strips 261 cm a repeat, 392 texels a metre along them; door and labels 297. Heights may be squeezed when the detail only runs upwards (`wall` 323, `inner` 60) |
| Relief | modelled in `panels.py`, never sent to the game; ten waves of 26.1 cm, 3.6 cm deep |
| Wear | recipes in `sheet.py`: chips on 7.5 to 10 % of the raised edges, `gather` .32 on strips so no patch repeats, .75 on the door, rust under chips, dirt in the hollows, more on doors than walls |
| Colour | teal .17 .33 .33 in sRGB, inside .68 .69 .65; other colours only change `TEAL` |
| Labels | thin plates .35 cm off the leaf, chips uncover the paint below |
| Mesh | flat walls inside the real frame; triangles on lock rods, guides, cams, handles, hinges and castings |

Can be borrowed as they are by steel pieces: `rail`, `steel`, `galv`, `hinge`, `bracket`, `lockbox`, `hazard`, `inner`, `floor`. Cloth needs its own tile made the same way.

Build: `panels.py` in Blender, `height.py -- maps`, `sheet.py`, `build.py` in Blender, `check_prop.py`, `export_prop.py`.

## Checked
`check_prop.py` ALL OK: size, floor, flicker, both leaves followed along their opening. `detail.py`: 298 texels a metre, relief 11.9 degrees, nothing LOW. All levels seen side by side in the study. Page seen with doors open and closed.

## Not checked
Unreal, frame time, light of the game, real texture memory, change between levels while moving.
