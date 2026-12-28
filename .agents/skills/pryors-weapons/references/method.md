# Method

Scripts are in `../scripts/`, below called `S`. The weapon folder is `O = output/weapon-base/<W>`. Run from the root of the repository, with full paths for Blender. Do not copy the scripts: fix them here when they fail for a new weapon, without changing what they give for the others, because several sessions use them at the same time.

## 1. Read the HD

`python S/weapon.py start <W> <+x|-x>`. The sign is where the barrel points in `HD/<W>.blend`:

| Barrel | Weapons |
|---|---|
| `-x` | MK4A, PX9S, DesertHawk |
| `+x` | AWX, GR12, MX7, R880, VX9 |

It leaves `O/src/` with one `.npz` per piece in weapon space: cm, muzzle +X, Z up, origin in the palm. `python S/weapon.py old <W>` reads the present assets and the mesh the game draws, for the comparison.

Pictures with a ruler: `views.py`, then `grid.py`. Measures: `depth.py`. `Probe` in `probe.py` reads sections from the HD for the organic shapes, such as grip and neck.

## 2. Describe the pieces

`O/<w>.py`, in cm, with `Kit` from `kit.py`: `plate`, `box`, `turn`, `rail`, `loft`. One description gives the four levels, the UV and the part numbers. It needs `build(k)`, `ANCHORS` (where each zone goes on the sheet) and, when there are other moving parts, `ASSETS`:

```python
from kit import *
from probe import Probe
ASSETS={'':['body','mag','bolt'],'_Fixed':['body'],'_Piece':['mag'],'_Bolt':['bolt']}   # AWX. Without it: body and magazine
```

The keys are the names of the assets in the game (`SM_<W>`, `SM_<W>_Fixed`…). `k.obj='bolt'` before a piece says to which part it belongs. Read `import_<W>.py` to see what each asset holds. The AWX has `_Bolt` and the GR12 has `_Handle`.

What moves must be closed where it was hidden: the well behind the magazine, the end of the bolt.

## 3. Build and check

- `NOPACK=1 blender -b --factory-startup -P S/make.py -- <O> <w>` takes seconds. Use it while modelling. Without `NOPACK` the search for the best sheet takes about a minute and a half. `LO`, `HI` and `STEPS` narrow it.
- `python S/check.py <O>`: overlap and normals. `python S/check_sides.py <O>`: pieces inside out, against the HD. `blender … -P S/check_backs.py -- <O>`: holes, seen from 14 sides.
- `check_sides.py` also names inner tubes near an outer wall, such as the back of the flash hider on the MK4-A. Look before changing.

## 4. Bake and paint

- `bake.py -- <O> <O>/src/<W>_HD.blend 4096` takes 3 to 5 minutes, so run it in the background. `bake_colour.py` at 2048 shows details Tripo only painted: channels, panels, heads of screws.
- `O/paint.py` has `paint(c)`, with the relief drawn by hand, and `SKIN` for the test. Start from the one of the MK4-A and keep only what fits.
- `python S/textures.py <O> paint` writes the sheets in 40 s.

| | Colour | Roughness | Metal |
|---|---|---|---|
| Painted aluminium | 0.031 | 0.50 | 0 |
| Steel | 0.15 | 0.36 | 1 |
| Polymer | 0.017 | 0.66 | 0 |
| Rubber | 0.011 | 0.86 | 0 |

A weapon with its own approved colour, such as a steel pistol or wood, keeps it. Read it from the HD and do not force the black of the MK4-A.

The relief of the HD is wavy and makes steel look melted. Use it only where it is good, draw the rest or make it in the mesh. The colour of the HD holds the chips and scratches: `c['hd']` says how much of its fine part to take, `c['hdr']` how much relief. Lower both where the HD is smeared. Corner shade goes only in its own channel, never in the colour.

## 5. Test skin and pictures

```python
SKIN=dict(part='well',left=(15.22,8.75,4.85),right=(20.32,8.6,3.85),   # x of the first letter, top, width in cm
          bands=[(33.,2.4,'rust'),(36.2,.9,'cream')])                  # where, width, colour
```

`python S/skin.py <O> Assets/Interface/Brand/LogoDark.png`. It proves the zones, the seams and that nothing is mirrored. At least 0.4 cm between the word and any edge or lever. It never goes into the game.

Then `blender -b <O>/base.blend -P S/export.py -- <O> <W>`, always after the last change of a sheet. `beauty.py` photographs in Blender (`old`, `new:0`, `new:0:skin`, `wire:0`), `python S/weapon.py photos <W>` in Unreal, and `board.py` joins them in `O/show/`. The cameras follow the box of the weapon.

## Pistols

Learnt on the PX9-S, for the next pistol. `output/weapon-base/PX9S/px9s.py` and `paint.py` are the closest model.

- **Budget:** about 7 300 triangles near, 3 000, 1 300 and 430 in the other levels. The slide, the grip and the round parts take most of it.
- **Slide:** two lofts that meet where the section changes, zone `handguard`. Finger grooves and the port are real holes of the loft. Keep the inner lip of the underside down to level 3, or it opens when seen from below.
- **Hammer:** the back of the slide is left open in the middle, with a dark slot behind the hammer.
- **Grip:** one loft of rings read with `Probe`, smoothed along the height. Check the ring by the magazine seam: the probe falls in the gap of the HD and dents the side.
- **Grip pattern and straps:** draw them in `paint.py` from an outline in cm (`field`, `cut`), not from the HD, which smears them. `src/ortho.py` of the PX9-S shows a bake flat, with a ruler, to read those outlines.
- **Own materials:** `MATS` in `paint.py` replaces a material or adds one. A blued slide, black controls and a brighter collar are told apart this way.
- **Grain:** a pistol has twice the pixels per cm of a rifle, so the fine grain looks like orange peel. Lower `c['grain']`: .10 on steel, .45 on polymer.
- **Cameras:** `shots.json` in the weapon folder gives its own cameras to `beauty.py` and `unreal_lab.py`. The ones of the rifle cut the grip.
- **Suppressor:** extra zone `suppressor`, white in the Zones sheet. Without one, leave it out.

## What failed on the MK4-A

- **An open skin turned inside out** agreed with its own normals and passed every check. `check_sides.py` exists because of this.
- **A strip thinner than a pixel** was packed over another island. The packer now marks the edges.
- **Mirrored islands** made words read backwards. `make.py` turns them.
- **A chamfer wider than a short edge** folded the face. `inset` closes the edge.
- **Finding the grip panel automatically** took the whole grip. Give its outline by hand.
- **The lightest level fell to pieces.** A small part that joins two others must exist down to level 3 (`last=3`).
- **Six Blender renders at once** fill the 8 GB card and take longer. Put `python S/gpu.py --` before every `blender` that bakes or renders: two run at a time on the whole computer and the rest wait. Run them in the background, because the wait can be long.
