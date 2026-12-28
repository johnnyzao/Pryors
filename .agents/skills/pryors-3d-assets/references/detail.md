# Detail lives in the texture

Learned on 25 December 2026 with the large container. Its wall had every wave of the sheet modelled and still looked plain: the relief of its textures was 0.5 degrees, the hollows had no shade and the paint was one tone. The same wall as **two triangles** with a worked sheet looks richer. Triangles were never what was missing.

## Decide where each detail goes

| Goes in the mesh | Goes in the texture |
|---|---|
| Outline against the sky, parts that move, anything a hand or a light goes behind | Waves, ribs, seams, welds, rivets, folds, weave, grain |
| Locks, hinges, bars, handles: where the eye rests | Large quiet surfaces: walls, roofs, sides, cloth |
| Relief deeper than about 5 cm, or seen almost edge on from close | Relief up to about 5 cm |

Take the triangles from the quiet surfaces and spend part of them where the player looks. Keep the level budget of the family.

## Choose the sheets

- **Large surface, over about 2 m:** its own tile at real scale, shared by every piece of that material. A 1024 tile over 2.8 m gives 366 texels per metre. One sheet stretched over a large piece gives under 100 and looks blurred.
- **Fittings, frames, doors, labels:** the family sheet, one island per part.
- **Small piece:** the family sheet alone is enough.
- A tile can be a full width strip of the family sheet, which repeats along X and costs no extra material. No large unique mark in a tile: it repeats and gives the trick away. Put that mark on the sheet or in a decal.
- Labels, plates and stencils bring a piece to life. Invent the text, in English, with no real brand.

## Make the surface

1. Model the panel in detail in Blender, laid flat and facing up, as heavy as needed. It never goes to the game. For a tile, both borders must match.
2. Record its height, then work the surface from it. Relief, shade, dirt, worn edges, chips, rust and gloss all come from the same height, so each mark sits where the shape puts it.

```powershell
blender -b detail.blend --python-exit-code 1 -P .agents/skills/pryors-3d-assets/scripts/height.py -- maps/panel 2.8 2.8 1024
python .agents/skills/pryors-3d-assets/scripts/surface.py maps/panel.png recipe.json maps/T_Family
```

   For a whole sheet, give each panel its own collection and `height.py` records them all. `scripts/relief.py` has the shapes to model them quickly (`panel`, `box`, `base`, `sweep`, `disc`, `weld`). `scripts/packsheet.py` works every panel with its recipe and finds its place on the sheet (`pack`, `plate`, `fit`); call it under `if __name__ == '__main__'`. Labels and wood go in as `paint`. The lift put 29 panels on one 1024 x 2048 sheet.

   On a repeated strip lower `grime` and hand-made marks until the third repeat stops showing: judge it on the whole wall, never on the sheet.

3. Adjust the recipe to the approved image, not to taste. A clean new piece keeps shade and relief and sets `chip`, `rust` and `run` to zero. Cloth: folds and weave in the height, `metal` and `chip` zero, high `rough`.
4. Place the marks of the [imperfection map](quality-control.md#mapa-de-imperfeições) by hand on top. The recipe only gives the general wear.

`surface.py` lists every value of the recipe at the top of the file. Two that are easy to forget:
- `apart: true` on every panel that does not repeat. Without it the left and right borders carry the same chips.
- `streak` near 0 on concrete, rubber, floors and ceilings. Marks of running water belong on upright painted sheet.

**Indoors and in daily use, wear is light:** few chips, almost no rust, dirt only in corners and at foot height. The rust of a container left in the rain looks wrong in a cabin.

## What makes it look worked

- **Relief** strong enough to answer the light. Follow the real depth and never soften it for safety.
- **Shade in the hollows**, in the occlusion channel, plus gathered dirt in the colour. No highlight and no shadow to one side: the game brings the light.
- **Edges** slightly lighter where paint wears, bare only where something hits.
- **Wear in groups**, with quiet areas between them. The same chip along every edge looks generated.
- **Three sizes of variation**: broad fading, marks, grain. One alone looks flat or noisy.
- **Gloss that changes** with dirt, wear and bare metal.

## Light

Look at a photograph of the place in Unreal before choosing colours. The game has no bounced light, so indoors:
- lit strips and signs light nothing around them;
- one strong lamp burns a patch on the nearest surface and leaves the rest flat;
- real metal turns black. Keep metal near .3 and put the colour of brass or steel in the paint;
- a yellow lamp turns pale paint green.

A closed place with its own fixed lamps (cabin, booth, corridor, container) carries its light worked out beforehand, with `scripts/roomlight.py`. One rectangle per wall, floor and ceiling in a picture of 256 or 512 is enough. The place on it follows position and direction, so the three levels share it.

1. `lightmap.py` of the piece: `SIZE`, `SPOTS` and `choose`. In `build.py` call `second(o, SIZE, SPOTS, choose)` on every object. `export_prop.py` keeps the channel.
2. `light.py`: a simple scene, a bake in Blender, a picture in Python.

```python
import sys; sys.path[:0] = [SKILL_SCRIPTS, HERE]
from roomlight import bake, box, join, mat, WARM
from lightmap import SIZE, SPOTS
try: import bpy
except ImportError: join('T_BoothLight.png', SIZE, SPOTS, [('maps/light.npz', .34)], {'full': 1, 'dim': .08})
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); wall, lamp = mat('wall', (.38, .37, .32)), mat('lamp', WARM, 12)      # linear colours
    box((-300, 150, 0), (300, 160, 260), wall)          # and the other walls, floor, ceiling, doors and what stands in the way
    box((-60, -5, 256), (60, 5, 256.4), lamp)
    bake('maps/light.npz', SPOTS, {'wall': (149, -1), 'floor': (1, 1), 'ceil': (255, -1)})
```

3. Material: emissive = base colour x light picture x `LampLevel`, 1.6 to start. `scripts/light-material.py` makes it in Unreal. No extra lamp, and it moves with the object. Keep one weak lamp, 2 to 3 cd at chest height, for people and weapons, which do not read the picture.

The level comes from the **median** of the walls. By the brightest point the room turns black. If a wide opening or a hidden zone pulls the median, pass `measure` with the part where people stand.

Do not use it where a lamp can be switched off or broken, or in daylight. Seen in the browser on 25 December 2026, in the lift and the container. The Unreal script has not been run and the light has not been seen in the game.

## Rooms, cabins and other insides

The player found the first cabin too plain although every number of `detail.py` passed. What was missing were **things that have a use**, not more scratches.

- Fill each empty panel with what a real place has there: service hatch with hinge and locks, vents, fluted sheet, switch, telephone, speaker holes, conduit, way out in the ceiling, rubber and screws round a window, steel edge round a floor, plates behind brackets. The second round of the lift added all this for 98 triangles and no memory.
- **Depth to be read from a step away:** about 6 mm for a hatch and 15 mm for its slats. At 1.5 mm the hatch vanished. Go beyond the real measure when needed: it costs nothing in a texture.
- **Chips on slats and flutes multiply**, because each one is an edge. On pale paint they look like black stains: `chip` .01 to .03 there.
- **Give the sheet to what is close to the eye.** Buttons, signs and telephone 500 to 700 texels a metre. Take it from rubber, from what stands behind bars and from plain edges, before asking for a larger sheet.
- Words of the same rank have the same height. The text says what the part really does in the game: ask when the function is unknown.
- One strong mark on a panel used on three walls is seen three times at once. Keep it small or put it on a piece of its own.
- What is seen **through glass or an open door** is part of the room: whole sheets behind, no cut or seam in sight.
- An inside seen only with the doors open is a separate mesh, spawned only then. The shell and the inside change together.
- When the sheet is packed again every place moves: rebuild, export and import together all pieces that use it.

Look from at least six places before showing: from the door, from the bottom of the room to the door, the back, the ceiling, close to what the hand uses, and half way if it moves. Thin parts turned the wrong way pass `check_prop.py`; only a close look finds them. Compare with the previous round, not only with the oldest version.

## Check

```powershell
python .agents/skills/pryors-3d-assets/scripts/detail.py piece.glb
```

It measures, on the surface the mesh really uses, texels per metre, relief, shade, gloss and colour. `LOW` asks for a look and a correction, or a written reason such as smooth glass or new plastic. Guide for relief: cloth about 3 degrees, corrugated sheet 12 or more. The numbers do not judge the art: also place the piece beside the previous version and the image, with the same light, from the front, along the surface and at game distance.

A piece is not shown to the player while a large surface is flat, without shade, or blurred up close.

## Limits

- A flat wall loses its waves on the outline, seen edge on. Keep a real frame around it, and keep the waves in the mesh if the end of the sheet is exposed.
- The decoration tools accept one material per mesh. Put repeated strips and islands on the same sheet, strips at full width: `"tile": "x"` and `"atlas": [1024, 2048]` in `prop.json`. One material, no change to the importer.
- The player approved the look of a container, its inside and a lift made this way on 25 December 2026, seen in the browser. The container went from 3162 to 1830 triangles. Frame cost, memory and look in Unreal are not measured. Pieces already approved are not redone without a request.
- Look at the three levels side by side: a face that repeats a panel must repeat it the same number of times at every level, or its lines jump in size.
