# Rack and crates of the large container

Ordered by the player on 25 December 2026 ("avança com a estante e as caixas do contentor"). **Look approved by the player on 25 December 2026 ("aprovo a estante e as caixas").** All shapes, textures, texts and numbers are our own. No paid generation.

One piece, `SM_ContainerGoods`, same axes and pivot as the container, so it goes to the same place with no offset.

| | Near | Mid | Far |
|---|---:|---:|---:|
| Triangles | 506 | 298 | 172 |

One material and one sheet, `ContainerGoods`, 1024 x 1024. One draw call. Calculated texture memory: about 2.8 MB, plus 0.1 MB for the light.

## What it is
- Rack against the left wall seen from the doors, x 117..379, y 181..235, 2.05 m high: perforated posts, beams, wooden decks, crossed braces. On it: cartons, tool boxes, a black case, fuel cans, a rolled tarp.
- Crates against the right wall, x 53..440, up to y -140: a big crate on a pallet, a smaller one on runners, two black cases, cartons, two fuel cans.
- The way from the doors to the lift stays free from y -140 to 178. The signs, the switch and the fire bottle stay in sight.
- It is only scenery. Nothing opens and nothing here is loot: that is for the player to decide.

## Import
1. `import_prop.py` for this folder. Four collision boxes are in `prop.json`: rack, big crate, small crate, cases with cans.
2. `light-material.py` of pryors-3d-assets with family `ContainerGoods` and picture `T_ContainerGoodsLight`. **Not run in Unreal.** Do not generate lightmap UVs over channel 1.
3. **Replace the picture `T_ContainerInsideLight` with the one in this folder.** It is the same light with the shadow of the goods on the walls and floor. Same size and places; the mesh of the inside does not change. Only if the goods are placed: without them, keep the one in `../interior`.
4. Place it together with `LargeContainerInside`, only when the inside is drawn.

The game already has a `WoodCrate` and a `ShopShelf`. They stay where they are; this piece does not replace them.

## Checked
`check_prop.py` ALL OK. `detail.py`: 339 texels a metre, relief 7.3 degrees, nothing LOW. Maps connected, second UV channel in the three levels. Page seen from the doors, from outside, from the lift, in front of the rack and of the crates, full and empty, and the three levels one by one. No console errors.

## Not checked
Unreal, the material script, walking against the collision boxes, frame time, real memory.

Build: `panels.py` in Blender, `height.py -- maps`, `sheet.py`, `build.py` in Blender, `light.py -- goods` and `-- room` in Blender, `light.py`, `check_prop.py`, `export_prop.py`.
